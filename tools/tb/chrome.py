"""Validate user-supplied Chrome APKs without modifying or resigning them (#287).

MIUI PreinstallApp recognizes a split cluster only in a directory named split-*.
Only flat APK collections are supported, not bundletool archives containing variants.
"""
from contextlib import contextmanager
import os
import re
import shutil
import stat
import subprocess
import tempfile
import zipfile

from . import chromepreload, miuicamera
from .backup import file_sha256
from .sources import SourceError

PACKAGE = 'com.android.chrome'
# Read from the user's Chrome 159.0.8154.112 sample; apksigner verifies every component.
# This pins the accepted certificate, rather than trusting an archive's claimed identity.
SIGNERS = ('f0fd6c5b410f25cb25c3b53346c8972fae30f8ee7411df910480ad6b2d60db83',)
SPLIT_DIR = 'data-app/split-Chrome'
SINGLE_DIR = 'data-app/Chrome'
MAX_APKS = 64
MAX_BYTES = 2 << 30


def fail(message):
    raise SourceError('--chrome-apk：' + message)


@contextmanager
def inputs(path):
    """Yield private copies so checks and staging always refer to the same bytes."""
    if not os.path.isfile(path):
        fail(f'没有这个文件 {path}')
    with tempfile.TemporaryDirectory(prefix='tb-chrome-') as tmp:
        if str(path).lower().endswith('.apk'):
            dst = os.path.join(tmp, 'Chrome.apk')
            if os.path.getsize(path) > MAX_BYTES:
                fail('APK 超过 2 GiB')
            shutil.copyfile(path, dst)
            yield [dst]
            return
        if not str(path).lower().endswith('.apks'):
            fail('需要完整 .apk 或平铺 APK 集合 .apks（不支持含多种设备变体的 bundletool 包）')
        try:
            with zipfile.ZipFile(path) as archive:
                entries = archive.infolist()
                if not 1 <= len(entries) <= MAX_APKS:
                    fail(f'APKS 必须包含 1 至 {MAX_APKS} 个 APK')
                names, total, paths = set(), 0, []
                for entry in entries:
                    name = entry.filename
                    if (not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]*\.apk', name)
                            or name.casefold() in names
                            or entry.flag_bits & 1
                            or stat.S_IFMT(entry.external_attr >> 16) not in (0, stat.S_IFREG)):
                        fail('APKS 只接受平铺、名称唯一的普通 APK 文件（不能含目录、链接、加密项或其他变体）')
                    names.add(name.casefold())
                    total += entry.file_size
                    if entry.file_size <= 0 or total > MAX_BYTES:
                        fail('APKS 为空或解压总量超过 2 GiB')
                for entry in entries:
                    dst = os.path.join(tmp, entry.filename)
                    with archive.open(entry) as src, open(dst, 'wb') as out:
                        shutil.copyfileobj(src, out, 1 << 20)
                    paths.append(dst)
        except (OSError, RuntimeError, zipfile.BadZipFile, NotImplementedError) as exc:
            fail(f'读取 APKS 失败：{exc}')
        yield paths


def manifest_nodes(text):
    """Read aapt2 xmltree's element/attribute indentation, including namespace-prefixed dumps."""
    nodes, stack = [], []
    for line in text.splitlines():
        element = re.match(r'^(\s*)E: ([\w-]+)\b', line)
        if element:
            indent = len(element.group(1))
            while stack and stack[-1][0] >= indent:
                stack.pop()
            node = {'tag': element.group(2), 'attrs': {}, 'parent': stack[-1][1] if stack else None}
            nodes.append(node)
            stack.append((indent, node))
            continue
        attr = re.match(r'^\s*A: ([^\s=(]+)(?:\([^)]*\))?=(.*)$', line)
        if attr and stack:
            key, value = attr.groups()
            key = key.rsplit(':', 1)[-1]
            if value.startswith('"'):
                value = value.split('"', 2)[1]
            else:
                value = re.sub(r'^\(type 0x[0-9a-fA-F]+\)', '', value)
                value = value.split(' ', 1)[0]
            if key in stack[-1][1]['attrs']:
                fail(f'清单属性重复：{key}')
            stack[-1][1]['attrs'][key] = value
    roots = [n for n in nodes if n['parent'] is None]
    if len(roots) != 1 or roots[0]['tag'] != 'manifest':
        fail('读取 APK 清单失败：没有唯一的 manifest')
    return nodes


def _command(cmd, env, label):
    result = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if result.returncode:
        fail(f'{label}失败：{(result.stderr or result.stdout).strip()[:300]}')
    return result.stdout


def _inspect(apk, aapt2, apksigner, env):
    try:
        with zipfile.ZipFile(apk) as archive:
            names = archive.namelist()
            if len(names) != len(set(names)) or names.count('AndroidManifest.xml') != 1:
                fail('APK 清单缺失或 ZIP 项重复')
            abis = {n.split('/')[1] for n in names if n.startswith('lib/') and n.count('/') >= 2
                    and not n.endswith('/')}
    except zipfile.BadZipFile:
        fail('不是有效 APK')
    badging = _command([aapt2, 'dump', 'badging', apk], env, '读取 APK 清单')
    package_line = re.search(r'^package: (.*)$', badging, re.M)
    identity = dict(re.findall(r"(\w+)='([^']*)'", package_line.group(1))) if package_line else {}
    if identity.get('name') != PACKAGE:
        fail(f'包名是 {identity.get("name", "?")}，不是 Google Chrome（{PACKAGE}）')
    if not re.fullmatch(r'\d+', identity.get('versionCode', '')):
        fail('清单没有有效 versionCode')
    nodes = manifest_nodes(_command([aapt2, 'dump', 'xmltree', '--file', 'AndroidManifest.xml', apk],
                                   env, '读取 APK 依赖'))
    attrs = nodes[0]['attrs']
    if attrs.get('package') != PACKAGE or attrs.get('split', '') != identity.get('split', ''):
        fail('APK 清单与 badging 的包名或 split 不一致')
    if attrs.get('versionCode') != identity['versionCode']:
        fail('APK 清单与 badging 的 versionCode 不一致')
    if any(n['tag'] in ('uses-static-library', 'uses-sdk-library') for n in nodes):
        fail('这个 Chrome 要额外的共享库（例如 TrichromeLibrary），不支持')
    signature = _command([apksigner, 'verify', '--print-certs', apk], env, '签名校验')
    signers = re.findall(r'Signer #\d+ certificate SHA-256 digest: ([0-9a-fA-F]{64})', signature)
    if len(signers) != 1 or signers[0].lower() not in SIGNERS:
        fail('签名证书不在已核对的 Chrome 证书列表中')
    split = attrs.get('split', '')
    if split and not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]*', split):
        fail('split 名称无效')
    uses = []
    for node in nodes:
        if node['tag'] == 'uses-split':
            name = node['attrs'].get('name')
            if not name:
                fail('uses-split 没有名称')
            uses.append(name)
    return {'path': apk, 'split': split, 'version_code': identity['versionCode'],
            'version': identity.get('versionName', ''), 'version_major': attrs.get('versionCodeMajor', '0'),
            'signer_sha256': signers[0].lower(), 'abis': abis,
            'required': set(filter(None, attrs.get('requiredSplitTypes', '').split(','))),
            'types': set(filter(None, attrs.get('splitTypes', '').split(','))),
            'uses': uses, 'config_for': attrs.get('configForSplit', ''),
            'split_required': any(n['attrs'].get('isSplitRequired') in
                                  ('true', '0xffffffff', '0x1') for n in nodes),
            'sha256': file_sha256(apk), 'size': os.path.getsize(apk)}


def inspect(paths):
    aapt2, apksigner = miuicamera.find('aapt2'), miuicamera.find('apksigner')
    if not aapt2 or not apksigner:
        fail('核对 APK 要 aapt2 和 apksigner（Android SDK build-tools），先按 doctor 的提示装好')
    env = miuicamera.tool_env()
    parts = [_inspect(path, aapt2, apksigner, env) for path in paths]
    bases = [p for p in parts if not p['split']]
    if len(bases) != 1:
        fail('拆分包必须有且仅有一个 base APK')
    base = bases[0]
    names = {p['split'] for p in parts}
    if len(names) != len(parts):
        fail('split 名称重复')
    abis = set().union(*(p['abis'] for p in parts))
    if abis != {'arm64-v8a'}:
        fail('需要且只支持 arm64-v8a 原生库（读到：' + ('、'.join(sorted(abis)) or '无') + '）')
    types = set().union(*(p['types'] for p in parts if p['split']))
    by_name = {p['split']: p for p in parts}
    for part in parts:
        if (part['version_code'], part['version_major'], part['signer_sha256']) != (
                base['version_code'], base['version_major'], base['signer_sha256']):
            fail('各 APK 的 versionCode 或签名证书不同')
        if part['version'] and part['version'] != base['version']:
            fail('各 APK 的 versionName 不同')
        missing = part['required'] - types
        if missing:
            fail('缺少 requiredSplitTypes：' + '、'.join(sorted(missing)))
        deps = part['uses'] + ([part['config_for']] if part['config_for'] else [])
        if any(name not in names or name == part['split'] for name in deps):
            fail('uses-split / configForSplit 依赖缺失或引用自身')
    # Dependencies must not form a cycle (Android rejects isolated split cycles).
    done, visiting = set(), set()
    def visit(name):
        if name in visiting:
            fail('拆分包依赖成环')
        if name in done:
            return
        visiting.add(name)
        part = by_name[name]
        for dep in part['uses'] + ([part['config_for']] if part['config_for'] else []):
            visit(dep)
        visiting.remove(name)
        done.add(name)
    for name in names:
        visit(name)
    if len(parts) == 1 and base['split_required']:
        fail('Chrome 要额外的拆分包，请提供完整 APKS')
    directory = SPLIT_DIR if len(parts) > 1 else SINGLE_DIR
    files = []
    for part in sorted(parts, key=lambda p: p['split']):
        name = ('split_' + part['split'] + '.apk' if part['split'] else 'base.apk') if len(parts) > 1 else 'Chrome.apk'
        files.append({'name': name, 'split': part['split'], 'size': part['size'], 'sha256': part['sha256']})
        part['name'] = name
    return parts, {'version': base['version'], 'version_code': base['version_code'],
                   'signer_sha256': base['signer_sha256'], 'directory': directory,
                   'size': sum(p['size'] for p in parts), 'files': files}


def check(path):
    with inputs(path) as paths:
        return inspect(paths)[1]


def identity(record):
    """Compare the actual installed components, independent of the APKS ZIP's compression/order."""
    if not record:
        return None
    if not record.get('files'):
        fail('框架记录缺少 Chrome 组件哈希，请用同一版本工具重建两份 framework 和 bootchain')
    expected = {'strategy': chromepreload.STRATEGY, 'source': '/product/' + record['directory'],
                'target': '/data/app/'}
    if record.get('preinstall') != expected:
        fail('框架记录缺少 Chrome 复制到 /data/app/ 的预装补丁，请重建两份 framework 和 bootchain')
    return (record['directory'], record['version_code'], record['signer_sha256'],
            sorted((p['name'], p['split'], p['size'], p['sha256']) for p in record['files']))


def add(stage, meta, path, rmtree):
    from .debloat import BROWSER_DIR, EDGE_META_FROM
    if EDGE_META_FROM not in meta['product'] or EDGE_META_FROM + '/MIUICalculator.apk' not in meta['product']:
        fail(f'product 里没有 {EDGE_META_FROM}：借不到 data-app 的元数据，这个小米版本没核对过')
    with inputs(path) as paths:
        parts, result = inspect(paths)
        directory = result['directory']
        dest = os.path.join(stage.root, directory)
        if os.path.lexists(dest):
            fail(f'product 已有 {directory}，不能覆盖未经核对的预装目录')
        os.makedirs(dest)
        stage.add(directory, meta['product'][EDGE_META_FROM], 0o040755)
        for part in parts:
            target = os.path.join(dest, part['name'])
            shutil.copyfile(part['path'], target)
            if file_sha256(target) != part['sha256']:
                fail('复制 Chrome 组件后 SHA256 不一致')
            stage.add(directory + '/' + part['name'], meta['product'][EDGE_META_FROM + '/MIUICalculator.apk'], 0o100644)
        gone = os.path.isdir(os.path.join(stage.root, BROWSER_DIR))
        if gone:
            rmtree(os.path.join(stage.root, BROWSER_DIR))
        result['browser_removed'] = gone
        return result
