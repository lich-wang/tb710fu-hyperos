"""Offline checks: no device access or image generation."""
from copy import deepcopy
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from tb import chrome, chromepreload, debloat
from tb.framework import Stage, build
from tb.sources import SourceError


class BrowserTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.parts = {}
        self.signer, self.package = chrome.SIGNERS[0], chrome.PACKAGE
        self.verify_rc = self.badging_rc = 0
        self.make_part('base.apk', libs=True)
        self.make_part('split_chrome.apk', split='chrome', types='chrome__module', libs=True)
        self.make_part('split_on_demand.apk', split='on_demand', types='on_demand__module', uses='chrome')
        self.make_part('split_config.zh.apk', split='config.zh', version_name='')
        self.parts['base.apk']['required'] = 'chrome__module,on_demand__module'
        for mock in (patch.object(chrome.miuicamera, 'find', side_effect=lambda n: n),
                     patch.object(chrome.miuicamera, 'tool_env', return_value={}),
                     patch.object(chrome.subprocess, 'run', side_effect=self.fake_run)):
            mock.start()
            self.addCleanup(mock.stop)

    def make_part(self, name, split='', types='', required='', uses='', libs=False, abi='arm64-v8a',
                  version='1', version_name='1.0', extra=''):
        path = self.root / name
        with zipfile.ZipFile(path, 'w') as archive:
            archive.writestr('AndroidManifest.xml', b'test manifest')
            if libs:
                archive.writestr(f'lib/{abi}/libchrome.so', b'test native library')
        self.parts[name] = dict(split=split, types=types, required=required, uses=uses,
                                version=version, version_name=version_name, extra=extra)
        return path

    def fake_run(self, cmd, **kwargs):
        part = self.parts.get(Path(cmd[-1]).name) or self.parts['base.apk']
        if cmd[0] == 'apksigner':
            return subprocess.CompletedProcess(cmd, self.verify_rc,
                f'Signer #1 certificate SHA-256 digest: {part.get("signer", self.signer)}\n', '')
        if cmd[1:3] == ['dump', 'xmltree']:
            manifest = (f'E: manifest\n  A: package="{self.package}"\n'
                        f'  A: android:versionCode(0x1)={part["version"]}\n'
                        f'  A: split="{part["split"]}"\n'
                        f'  A: android:requiredSplitTypes(0x2)="{part["required"]}"\n'
                        f'  A: android:splitTypes(0x3)="{part["types"]}"\n' + part['extra'])
            if part['uses']:
                manifest += f'    E: uses-split\n      A: android:name(0x4)="{part["uses"]}"\n'
            return subprocess.CompletedProcess(cmd, 0, manifest, '')
        badging = (f"package: name='{self.package}' versionCode='{part['version']}' "
                   f"versionName='{part['version_name']}'")
        if part['split']:
            badging += f" split='{part['split']}'"
        return subprocess.CompletedProcess(cmd, self.badging_rc, badging, 'bad manifest' if self.badging_rc else '')

    def apks(self, names=None):
        path = self.root / 'chrome.apks'
        with zipfile.ZipFile(path, 'w') as archive:
            for name in names or self.parts:
                archive.write(self.root / name, name)
        return str(path)

    def test_complete_cluster(self):
        result = chrome.check(self.apks())
        self.assertEqual(result['directory'], 'data-app/split-Chrome')
        self.assertEqual({p['name'] for p in result['files']}, set(self.parts))
        self.assertEqual(result['version_code'], '1')

    def test_standalone(self):
        self.parts['base.apk']['required'] = ''
        result = chrome.check(str(self.root / 'base.apk'))
        self.assertEqual(result['directory'], chrome.SINGLE_DIR)
        self.assertEqual(result['files'][0]['name'], 'Chrome.apk')

    def test_only_base_rejected(self):
        with self.assertRaisesRegex(SourceError, 'requiredSplitTypes'):
            chrome.check(str(self.root / 'base.apk'))

    def test_missing_required_module(self):
        with self.assertRaisesRegex(SourceError, 'on_demand__module'):
            chrome.check(self.apks(['base.apk', 'split_chrome.apk']))

    def test_wrong_package(self):
        self.package = 'example.browser'
        with self.assertRaisesRegex(SourceError, '包名'):
            chrome.check(self.apks())

    def test_mixed_version(self):
        self.parts['split_chrome.apk']['version'] = '2'
        with self.assertRaisesRegex(SourceError, 'versionCode'):
            chrome.check(self.apks())

    def test_mixed_version_name(self):
        self.parts['split_chrome.apk']['version_name'] = '2.0'
        with self.assertRaisesRegex(SourceError, 'versionName'):
            chrome.check(self.apks())

    def test_foreign_certificate(self):
        self.parts['split_config.zh.apk']['signer'] = '0' * 64
        with self.assertRaisesRegex(SourceError, '签名证书'):
            chrome.check(self.apks())

    def test_invalid_signature(self):
        self.verify_rc = 1
        with self.assertRaisesRegex(SourceError, '签名校验'):
            chrome.check(self.apks())

    def test_bad_manifest(self):
        self.badging_rc = 1
        with self.assertRaisesRegex(SourceError, '读取 APK 清单'):
            chrome.check(self.apks())

    def test_duplicate_split(self):
        self.parts['split_config.zh.apk']['split'] = 'chrome'
        with self.assertRaisesRegex(SourceError, 'split 名称重复'):
            chrome.check(self.apks())

    def test_missing_base(self):
        with self.assertRaisesRegex(SourceError, '一个 base'):
            chrome.check(self.apks(['split_chrome.apk']))

    def test_missing_dependency(self):
        self.parts['split_on_demand.apk']['uses'] = 'absent'
        with self.assertRaisesRegex(SourceError, '依赖缺失'):
            chrome.check(self.apks())

    def test_dependency_cycle(self):
        self.parts['split_chrome.apk']['uses'] = 'on_demand'
        with self.assertRaisesRegex(SourceError, '成环'):
            chrome.check(self.apks())

    def test_external_library(self):
        for tag in ('uses-static-library', 'uses-sdk-library'):
            with self.subTest(tag=tag):
                self.parts['base.apk']['extra'] = f'    E: {tag}\n'
                with self.assertRaisesRegex(SourceError, '共享库'):
                    chrome.check(self.apks())

    def test_wrong_or_mixed_abi(self):
        for abi in ('x86_64', 'armeabi-v7a'):
            with self.subTest(abi=abi):
                self.make_part('split_chrome.apk', split='chrome', types='chrome__module', libs=True, abi=abi)
                with self.assertRaisesRegex(SourceError, '只支持 arm64'):
                    chrome.check(self.apks())

    def test_typed_split_required(self):
        self.parts['base.apk']['required'] = ''
        self.parts['base.apk']['extra'] = ('    E: application\n'
            '      A: android:isSplitRequired(0x1)=(type 0x12)0xffffffff\n')
        with self.assertRaisesRegex(SourceError, '额外的拆分包'):
            chrome.check(str(self.root / 'base.apk'))
        self.parts['base.apk']['extra'] = self.parts['base.apk']['extra'].replace('0xffffffff', '0x0')
        self.assertEqual(chrome.check(str(self.root / 'base.apk'))['version'], '1.0')

    def test_archive_paths_duplicates_and_links(self):
        for name in ('../base.apk', '/base.apk', 'dir/base.apk', 'base\\evil.apk', 'toc.pb'):
            with self.subTest(name=name):
                path = self.root / 'unsafe.apks'
                with zipfile.ZipFile(path, 'w') as archive:
                    archive.writestr(name, b'invalid')
                with self.assertRaisesRegex(SourceError, '平铺'):
                    chrome.check(str(path))
        path = self.root / 'duplicate.apks'
        with zipfile.ZipFile(path, 'w') as archive:
            archive.writestr('base.apk', b'a')
            archive.writestr('BASE.apk', b'b')
        with self.assertRaisesRegex(SourceError, '名称唯一'):
            chrome.check(str(path))
        path = self.root / 'link.apks'
        info = zipfile.ZipInfo('base.apk')
        info.create_system = 3
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        with zipfile.ZipFile(path, 'w') as archive:
            archive.writestr(info, b'/etc/passwd')
        with self.assertRaisesRegex(SourceError, '链接'):
            chrome.check(str(path))

    def test_archive_limits(self):
        with patch.object(chrome, 'MAX_BYTES', 1):
            with self.assertRaisesRegex(SourceError, '2 GiB'):
                chrome.check(self.apks())
        with patch.object(chrome, 'MAX_APKS', 2):
            with self.assertRaisesRegex(SourceError, '1 至 2'):
                chrome.check(self.apks())

    def stage(self):
        root = self.root / 'product'
        browser = root / debloat.BROWSER_DIR
        browser.mkdir(parents=True)
        (browser / 'MIUIBrowserPad.apk').write_bytes(b'original')
        parent = {'uid': 1000, 'gid': 1000, 'mode': 0o040755, 'xattrs': {'security.selinux': 'data_app'}}
        self.apk_meta = dict(parent, mode=0o100644)
        meta = {'product': {debloat.EDGE_META_FROM: parent,
                           debloat.EDGE_META_FROM + '/MIUICalculator.apk': self.apk_meta}}
        return Stage('product', str(root), meta['product']), meta

    def test_staging_preserves_every_apk_and_metadata(self):
        stage, meta = self.stage()
        result = debloat.add_chrome(stage, meta, self.apks(), shutil.rmtree)
        self.assertFalse((Path(stage.root) / debloat.BROWSER_DIR).exists())
        for name in self.parts:
            target = Path(stage.root) / chrome.SPLIT_DIR / name
            self.assertEqual(target.read_bytes(), (self.root / name).read_bytes())
            self.assertEqual(stage.extra[chrome.SPLIT_DIR + '/' + name], self.apk_meta)
            record = next(f for f in result['files'] if f['name'] == name)
            self.assertEqual(record['sha256'], chrome.file_sha256(str(target)))

    def test_invalid_cluster_preserves_original_browser(self):
        stage, meta = self.stage()
        self.signer = '0' * 64
        with self.assertRaises(SourceError):
            debloat.add_chrome(stage, meta, self.apks(), shutil.rmtree)
        self.assertEqual((Path(stage.root) / debloat.BROWSER_DIR / 'MIUIBrowserPad.apk').read_bytes(), b'original')
        self.assertFalse((Path(stage.root) / chrome.SPLIT_DIR).exists())

    def test_find_nofind_comparison_covers_every_component(self):
        record = chrome.check(self.apks())
        record['preinstall'] = {'strategy': chromepreload.STRATEGY,
                                'source': '/product/' + record['directory'], 'target': '/data/app/'}
        reordered = deepcopy(record)
        reordered['files'].reverse()
        self.assertEqual(chrome.identity(record), chrome.identity(reordered))
        for index in range(len(record['files'])):
            changed = deepcopy(record)
            changed['files'][index]['sha256'] = '0' * 64
            self.assertNotEqual(chrome.identity(record), chrome.identity(changed))
        removed = deepcopy(record)
        removed['files'].pop()
        self.assertNotEqual(chrome.identity(record), chrome.identity(removed))
        self.assertNotEqual(chrome.identity(record), chrome.identity(None))

    def test_old_direct_product_preinstall_record_rejected(self):
        record = chrome.check(self.apks())
        with self.assertRaisesRegex(SourceError, '预装补丁'):
            chrome.identity(record)
        record['preinstall'] = {'strategy': chromepreload.STRATEGY,
                                'source': '/product/data-app/Wrong', 'target': '/data/app/'}
        with self.assertRaisesRegex(SourceError, '预装补丁'):
            chrome.identity(record)

    def test_framework_mutual_exclusion_before_extraction(self):
        with self.assertRaisesRegex(SourceError, '只能选一个'):
            build(edge_apk='edge.apk', chrome_apk='chrome.apks')

    def test_edge_still_accepted(self):
        self.package, self.signer = debloat.EDGE_PACKAGE, debloat.EDGE_SIGNERS[0]
        self.assertEqual(debloat.check_edge(str(self.root / 'base.apk')), ('1.0', self.signer))


if __name__ == '__main__':
    unittest.main()
