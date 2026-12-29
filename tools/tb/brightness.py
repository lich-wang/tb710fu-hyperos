"""Backlight-to-nits map for the Xiaomi brightness ramp (#134).

Xiaomi's RampRateController (miui-services.jar) computes the automatic brightness ramp on a nits curve: it converts
between brightness and nits with DisplayDeviceConfig.getNitsFromBacklight() / getBrightnessFromNit() and returns
MathUtils.max(rate, 1 / 4095). Without a backlight-to-nits map both conversions return -1, the rate becomes NaN,
and MathUtils.max (a > b ? a : b) falls back to 1 / 4095: one backlight level per second. Manual brightness does not
use the nits curve and is fast.

The map comes either from a per-panel display configuration (etc/displayconfig/display_id_<id>.xml with
<screenBrightnessMap>) or from framework-res config_screenBrightnessNits / config_screenBrightnessBacklight. Neither
the Xiaomi images nor the Lenovo vendor have one for this tablet's panel: Lenovo sets the two arrays in a static
product overlay (LgsiFrameworksOverlay on ZUXOS 495), and the new super has the Xiaomi product instead.

So the vendor step reads the two arrays from the tablet's own Lenovo product image (picking the highest
android:priority overlay when Lenovo ships more than one, as on ZUXOS 2.5.02.089), scales 8-bit 0..255 backlight
values linearly to MIUI's 12-bit 1..4095 domain (BrightnessSynchronizer maps 0 to -1.0 and 1..4095 to 0..1; leaving
255 gives raw max 0.062 < 1.0 and throws in constrainNitsAndBacklightArrays()), builds a static overlay with only these
two arrays (target android, like Lenovo's) and adds it to /vendor/overlay. Nothing is tied to one panel id.
Needs Java, apktool, zipalign and apksigner (the same tools as the Xiaomi Camera patch).
"""
import io, os, re, shutil, subprocess, tempfile, zipfile
import xml.etree.ElementTree as ET

from . import layout, miuicamera
from .sources import SourceError

NITS, BACKLIGHT = 'config_screenBrightnessNits', 'config_screenBrightnessBacklight'
NAME = 'TB710FUBrightnessOverlay'
VENDOR_APK = f'/overlay/{NAME}.apk'
PACKAGE = 'org.tb710fu.overlay.brightness'
ANDROID_NS = '{http://schemas.android.com/apk/res/android}'
NUMBER = re.compile(r'\d+(\.\d+)?')
ZIP_TIME = (2009, 1, 1, 0, 0, 0)
MIUI_BACKLIGHT_MIN = 1
MIUI_BACKLIGHT_MAX = 4095


DEFAULT_PRIORITY = 2000
MAX_OVERLAY_PRIORITY = 9999


class QualifiedArraysError(SourceError):
    """Raised when an overlay defines the brightness arrays inside a qualified res/ folder (e.g. values-night)."""


def _manifest(priority=DEFAULT_PRIORITY, package=PACKAGE, target='android'):
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        f'<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="{package}">\n'
        '    <application android:hasCode="false"/>\n'
        f'    <overlay android:isStatic="true" android:priority="{priority}" android:targetPackage="{target}"/>\n'
        '</manifest>\n'
    )
APKTOOL_YML = f'''version: 3.0.3
apkFileName: {NAME}.apk
usesFramework:
  ids:
  - 1
sdkInfo:
  minSdkVersion: 34
  targetSdkVersion: 34
versionInfo:
  versionCode: 1
  versionName: 1.0
resourcesInfo:
  packageId: 127
doNotCompress:
- arsc
'''


def defines_arrays(apk_bytes):
    """True when the APK's resource table names both arrays (UTF-8 or UTF-16 key pool); a cheap filter before apktool."""
    try:
        with zipfile.ZipFile(io.BytesIO(apk_bytes)) as z:
            arsc = z.read('resources.arsc')
    except (zipfile.BadZipFile, KeyError):
        return False
    return all(k.encode() in arsc or k.encode('utf-16-le') in arsc for k in (NITS, BACKLIGHT))


# ---------------------------------------------------------------- reading a partition image

def overlay_apks(img, work, top='/overlay', depth=2):
    """[(path, bytes)] of the APKs under top (up to depth folder levels) in an ext4 or EROFS image. EROFS is read with
    fsck.erofs --extract (whole image, like framework does): dump.erofs --cat needs erofs-utils 1.8.5, doctor asks 1.7."""
    with open(img, 'rb') as f:
        fs, _ = layout.fs_type(f.read(4096))
    if fs == 'ext4':
        return [(p, _read_ext4(img, p)) for p in _walk_ext4(img, top, depth)]
    if fs != 'erofs':
        raise SourceError(f'{img}: 认不出文件系统')
    tool = shutil.which('fsck.erofs')
    if not tool:
        raise SourceError('找不到 fsck.erofs：要 erofs-utils（macOS: brew install erofs-utils；Linux: apt install erofs-utils）')
    dest = os.path.join(work, 'extract')
    shutil.rmtree(dest, ignore_errors=True)
    try:
        p = subprocess.run([tool, f'--extract={dest}', img], capture_output=True, text=True,
                           encoding='utf-8', errors='replace')
        if p.returncode:
            raise SourceError(f'fsck.erofs 解包 {img} 失败：{(p.stdout + p.stderr)[-400:]}')
        out, root = [], os.path.join(dest, top.strip('/'))
        for r, dirs, files in os.walk(root):
            rel = os.path.relpath(r, root)
            level = 1 if rel == '.' else rel.count(os.sep) + 2
            if level >= depth:
                dirs[:] = []
            for n in sorted(files):
                full = os.path.join(r, n)
                if n.endswith('.apk') and os.path.isfile(full) and not os.path.islink(full):
                    with open(full, 'rb') as f:
                        out.append(('/' + os.path.relpath(full, dest).replace(os.sep, '/'), f.read()))
        return sorted(out)
    finally:
        shutil.rmtree(dest, ignore_errors=True)


def _walk_ext4(img, path, depth, level=1):
    from . import vendor
    text = vendor.debugfs(img, f'ls -p {path}', missing_ok=path)
    out = []
    for line in (text or '').splitlines():
        parts = line.split('/')
        if len(parts) < 7 or parts[5] in ('', '.', '..'):
            continue
        kind, sub = int(parts[2], 8) & 0o170000, f'{path}/{parts[5]}'
        if kind == 0o040000 and level < depth:
            out += _walk_ext4(img, sub, depth, level + 1)
        elif kind == 0o100000 and sub.endswith('.apk'):
            out.append(sub)
    return sorted(out)


def _read_ext4(img, path):
    from . import vendor
    return vendor.read_regular(img, path)


def decode_arrays(path, data, work):
    """parse_arrays() of one APK (decoded with apktool when the cheap filter matches), None when it does not set both."""
    if not defines_arrays(data):
        return None
    t = miuicamera.tools()
    apk, dec = os.path.join(work, 'probe.apk'), os.path.join(work, 'probe')
    with open(apk, 'wb') as f:
        f.write(data)
    try:
        miuicamera.run([t['apktool'], 'd', '-f', '-s', '-o', dec, apk], f'apktool 解包 {path}')
        return parse_arrays(dec)
    finally:
        shutil.rmtree(dec, ignore_errors=True)
        os.remove(apk)


# ---------------------------------------------------------------- the Lenovo arrays

def parse_arrays(decoded):
    """(nits, backlight, priority) from an apktool-decoded overlay; None when it does not set both in res/values or
    targets another package. Raises QualifiedArraysError when it sets them in qualified folders."""
    man = ET.parse(os.path.join(decoded, 'AndroidManifest.xml')).getroot()
    overlay = man.find('overlay')
    if overlay is None or overlay.get(ANDROID_NS + 'targetPackage') != 'android':
        return None
    raw_pri = overlay.get(ANDROID_NS + 'priority')
    if raw_pri is None:
        priority = 0
    else:
        try:
            priority = int(raw_pri, 0)
        except ValueError:
            priority = None
    found = {}
    res = os.path.join(decoded, 'res')
    for folder in sorted(os.listdir(res)) if os.path.isdir(res) else []:
        path = os.path.join(res, folder, 'arrays.xml')
        if not os.path.isfile(path):
            continue
        for el in ET.parse(path).getroot():
            name = el.get('name')
            if name in (NITS, BACKLIGHT) and el.tag in ('array', 'integer-array'):
                if folder != 'values':
                    raise QualifiedArraysError(f'{name} 也在 res/{folder} 里（按条件生效），这里只会照抄默认值')
                found[name] = [(i.text or '').strip() for i in el.findall('item')]
    if set(found) != {NITS, BACKLIGHT}:
        return None
    return found[NITS], found[BACKLIGHT], priority


def _check_common(nits, backlight):
    """Validate structure and strict monotonic order; returns (float nits, int backlight) or error string."""
    if len(nits) != len(backlight) or len(nits) < 2:
        return f'两个数组长度不对（{len(nits)} / {len(backlight)}）'
    if not all(NUMBER.fullmatch(v) for v in nits) or not all(re.fullmatch(r'\d+', v) for v in backlight):
        return '数组里有不是数字的项'
    n, b = [float(v) for v in nits], [int(v) for v in backlight]
    if any(y <= x for x, y in zip(n, n[1:])) or any(y <= x for x, y in zip(b, b[1:])):
        return '数组不是严格递增的（样条要求横坐标不重复）'
    return n, b


def check_arrays(nits, backlight):
    """None when the source map can be scaled and used by DisplayDeviceConfig, else the reason."""
    res = _check_common(nits, backlight)
    if isinstance(res, str):
        return res
    _, b = res
    if b[0] > 1 or b[-1] not in (255, MIUI_BACKLIGHT_MAX):
        return f'背光范围是 {b[0]}–{b[-1]}，要从 0 或 1 开始、到 255 或 {MIUI_BACKLIGHT_MAX} 结束'
    if b[-1] == MIUI_BACKLIGHT_MAX and b[0] == 0 and b[1] <= 1:
        return '12-bit 背光前两点 0 和 1 夹紧到 1 后会重复'
    return None


def check_miui_arrays(nits, backlight):
    """None when an existing vendor overlay already meets MIUI's 1..4095 backlight domain directly."""
    res = _check_common(nits, backlight)
    if isinstance(res, str):
        return res
    _, b = res
    if b[0] != MIUI_BACKLIGHT_MIN or b[-1] != MIUI_BACKLIGHT_MAX:
        return f'vendor 背光范围是 {b[0]}–{b[-1]}，MIUI 需要 {MIUI_BACKLIGHT_MIN}–{MIUI_BACKLIGHT_MAX}'
    return None


def scale_to_miui_12bit(backlight):
    """Scale Lenovo's 0..255 backlight levels to MIUI's 1..4095 integer domain (MIUI_BRIGHTNESS_ON=4095)."""
    b = [int(v) for v in backlight]
    if b[-1] == 255:
        lo = b[0]
        span = 255 - lo
        scaled = [MIUI_BACKLIGHT_MIN + round((x - lo) * (MIUI_BACKLIGHT_MAX - MIUI_BACKLIGHT_MIN) / span) for x in b]
    else:
        scaled = [max(MIUI_BACKLIGHT_MIN, x) for x in b]
    if scaled[0] != MIUI_BACKLIGHT_MIN or scaled[-1] != MIUI_BACKLIGHT_MAX or any(y <= x for x, y in zip(scaled, scaled[1:])):
        raise SourceError(f'背光缩放到 1–{MIUI_BACKLIGHT_MAX} 后不合法：{scaled}')
    return [str(x) for x in scaled]


def lenovo_arrays(product_img, work):
    """(nits, scaled_backlight, raw_backlight, source, priority) from the Lenovo product image's overlays, or
    (None, None, None, reason, None)."""
    if not os.path.exists(product_img):
        return None, None, None, f'联想原厂组件里没有 {os.path.basename(product_img)}', None
    hits = []
    for path, data in overlay_apks(product_img, work):
        try:
            got = decode_arrays(path, data, work)
        except QualifiedArraysError as e:
            return None, None, None, f'{path}：{e}', None
        if got:
            nits, backlight, priority = got
            hits.append((path, nits, backlight, priority))
    if not hits:
        return None, None, None, f'联想 product 的 overlay 里没有 {NITS} / {BACKLIGHT}', None
    if len({(tuple(h[1]), tuple(h[2])) for h in hits}) == 1:
        best = [hits[0]]
    else:
        if any(h[3] is None for h in hits):
            return (None, None, None,
                    '联想 product 有多个 overlay 给了不同的值且 priority 无法比较：' + '、'.join(h[0] for h in hits), None)
        top = max(h[3] for h in hits)
        best = [h for h in hits if h[3] == top]
        if len({(tuple(h[1]), tuple(h[2])) for h in best}) != 1:
            return (None, None, None,
                    f'联想 product 有多个同优先级（{top}）overlay 给了不同的值：' + '、'.join(h[0] for h in best), None)
    source, nits, raw_backlight, priority = best[0]
    bad = check_arrays(nits, raw_backlight)
    if bad:
        return None, None, None, f'联想 {source} 的值不能用：{bad}', None
    return nits, scale_to_miui_12bit(raw_backlight), raw_backlight, source, priority


# ---------------------------------------------------------------- the overlay

def package_overlay(name, package, values, work, priority=DEFAULT_PRIORITY, what='overlay', target='android'):
    """Signed static overlay APK (path) targeting `target` (default android) with the given res/values/<file>
    contents. The zip is written with fixed timestamps and stored entries before zipalign / apksigner, so the
    result depends only on apktool's aapt2 and the inputs. Also used by tb/micmute.py (#171),
    tb/aikeyzh.py (#188) and tb/stylusids.py (#215)."""
    t = miuicamera.tools()
    for n in ('testkey.pk8', 'testkey.x509.pem'):
        if not os.path.isfile(os.path.join(miuicamera.KEY_DIR, n)):
            raise SourceError(f'缺 tools/apksign/{n}（仓库自带，重新检出）')
    src = os.path.join(work, 'overlay')
    os.makedirs(os.path.join(src, 'res', 'values'))
    with open(os.path.join(src, 'AndroidManifest.xml'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(_manifest(priority, package, target))
    with open(os.path.join(src, 'apktool.yml'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(APKTOOL_YML.replace(f'apkFileName: {NAME}.apk', f'apkFileName: {name}.apk'))
    for fn, xml in values.items():
        # a bare file name goes to res/values; "values-<qualifiers>/<file>" to that folder (tb/stylusids.py)
        path = os.path.join(src, 'res', *fn.split('/')) if '/' in fn else os.path.join(src, 'res', 'values', fn)
        if '/' in fn and (fn.count('/') != 1 or not fn.startswith('values-')):
            raise SourceError(f'{what}：资源文件名 {fn} 不对')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(xml)
    built = os.path.join(work, 'built.apk')
    miuicamera.run([t['apktool'], 'b', '-o', built, src], f'apktool 打包{what}')
    unsigned = os.path.join(work, 'unsigned.apk')
    with zipfile.ZipFile(built) as b, zipfile.ZipFile(unsigned, 'w') as u:
        names = sorted(b.namelist())
        if names != ['AndroidManifest.xml', 'resources.arsc']:
            raise SourceError(f'{what}：apktool 打出的条目是 {names}')
        for n in ('AndroidManifest.xml', 'resources.arsc'):
            info = zipfile.ZipInfo(n, ZIP_TIME)
            info.compress_type = zipfile.ZIP_STORED
            u.writestr(info, b.read(n))
    aligned = os.path.join(work, 'aligned.apk')
    miuicamera.run([t['zipalign'], '-f', '-p', '4', unsigned, aligned], 'zipalign')
    signed = os.path.join(work, 'signed.apk')
    # APK Signature Scheme v2/v3 only: the v1 (JAR) files would be deflated by this host's zlib
    miuicamera.run([t['apksigner'], 'sign', '--v1-signing-enabled', 'false', '--v4-signing-enabled', 'false',
                    '--key', os.path.join(miuicamera.KEY_DIR, 'testkey.pk8'),
                    '--cert', os.path.join(miuicamera.KEY_DIR, 'testkey.x509.pem'), '--out', signed, aligned],
                   'apksigner 签名')
    miuicamera.run([t['apksigner'], 'verify', signed], 'apksigner 核对签名')
    return signed


def build_overlay(nits, backlight, work, priority=DEFAULT_PRIORITY):
    """Signed overlay APK (bytes) with only the two arrays."""
    items = lambda vs: ''.join(f'<item>{v}</item>' for v in vs)
    signed = package_overlay(NAME, PACKAGE, {'arrays.xml': (
        '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
        f'    <array name="{NITS}">{items(nits)}</array>\n'
        f'    <integer-array name="{BACKLIGHT}">{items(backlight)}</integer-array>\n</resources>\n')},
        work, priority, '亮度 overlay')
    # read the result back: the arrays must come out exactly as given
    t = miuicamera.tools()
    dec = os.path.join(work, 'check')
    miuicamera.run([t['apktool'], 'd', '-f', '-s', '-o', dec, signed], 'apktool 核对亮度 overlay')
    got = parse_arrays(dec)
    if not got or got[:2] != (list(nits), list(backlight)):
        raise SourceError('亮度 overlay：读回的数组和输入不一致')
    with open(signed, 'rb') as f:
        return f.read()


def apply(img, product_img):
    """Add the overlay to the vendor image (ext4, being edited by vendor.edit_vendor); returns the status line."""
    from . import vendor
    prop = vendor.read_regular(img, '/build.prop') or b''
    devices = [v.strip() for k, _, v in (l.partition(b'=') for l in prop.splitlines())
               if k.strip() == b'ro.product.vendor.device']
    if devices != [b'TB710FU']:
        return '跳过：vendor 机型不匹配或不唯一'
    if vendor.debugfs(img, f'stat {VENDOR_APK}', missing_ok=VENDOR_APK) is not None:
        return f'跳过：已有 {VENDOR_APK}'
    apks = sorted(p for p in _walk_ext4(img, '/overlay', 1))
    if not apks:
        return '跳过：vendor 没有 /overlay'
    with tempfile.TemporaryDirectory() as work:
        # check the highest-priority vendor overlay(s) that target android with both arrays: only skip when all
        # top-priority overlays already give a valid MIUI 1..4095 map (a higher-priority 0..255 overlay wins at
        # runtime over a lower-priority 1..4095 one, so we must override it with a higher priority instead of skipping)
        vendor_hits = []
        for path in _walk_ext4(img, '/overlay', 2):
            try:
                got = decode_arrays(path, _read_ext4(img, path), work)
            except QualifiedArraysError as e:
                return f'跳过：vendor 的 {path} 按条件设了亮度映射（{e}）'
            if got:
                vendor_hits.append((path, got[0], got[1], got[2]))
        out_pri = DEFAULT_PRIORITY
        if vendor_hits:
            if any(h[3] is None for h in vendor_hits):
                if all(check_miui_arrays(h[1], h[2]) is None for h in vendor_hits):
                    return f'跳过：vendor 的 {"、".join(h[0] for h in vendor_hits)} 已经给了亮度映射'
                return '跳过：vendor 已有亮度映射且 priority 无法比较：' + '、'.join(h[0] for h in vendor_hits)
            max_pri = max(h[3] for h in vendor_hits)
            top = [h for h in vendor_hits if h[3] == max_pri]
            if all(check_miui_arrays(h[1], h[2]) is None for h in top):
                return f'跳过：vendor 的 {"、".join(h[0] for h in top)} 已经给了亮度映射'
            if max_pri >= MAX_OVERLAY_PRIORITY:
                return (f'跳过：vendor 的 {"、".join(h[0] for h in top)} priority 已达 {max_pri}，'
                        f'无法分配更高的合法优先级（上限 {MAX_OVERLAY_PRIORITY}）')
            out_pri = max(DEFAULT_PRIORITY, max_pri + 1)
        nits, backlight, raw_bl, source, priority = lenovo_arrays(product_img, work)
        if nits is None:
            return f'跳过：{source}'
        data = build_overlay(nits, backlight, work, priority=out_pri)
    # mode, owner and SELinux label of the overlays already in /vendor/overlay
    st = vendor.debugfs(img, f'stat {apks[0]}')
    with tempfile.TemporaryDirectory() as t:
        ea = os.path.join(t, 'ea')
        vendor.debugfs(img, f'ea_get -f {ea} {apks[0]} security.selinux')
        with open(ea, 'rb') as f:
            label = f.read().rstrip(b'\0').decode()
    mode = int(re.search(r'Mode:\s+0?([0-7]+)', st).group(1), 8)
    uid = int(re.search(r'User:\s+(\d+)', st).group(1))
    gid = int(re.search(r'Group:\s+(\d+)', st).group(1))
    vendor.add_file(img, VENDOR_APK, data, mode, uid, gid, label)
    bl_desc = (f'{raw_bl[0]}–{raw_bl[-1]} → {backlight[0]}–{backlight[-1]}'
               if list(raw_bl) != list(backlight) else f'{backlight[0]}–{backlight[-1]}')
    pri_desc = '未知' if priority is None else str(priority)
    return (f'已应用：{VENDOR_APK}（{len(nits)} 个点，背光 {bl_desc} → {nits[0]}–{nits[-1]} nits，'
            f'priority={out_pri}，取自联想 product {source}，来源 priority={pri_desc}）')
