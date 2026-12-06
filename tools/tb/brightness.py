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

So the vendor step reads the two arrays from the tablet's own Lenovo product image, builds a static overlay with only
these two arrays (target android, like Lenovo's) and adds it to /vendor/overlay. Nothing is tied to one panel id.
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

MANIFEST = f'''<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="{PACKAGE}">
    <application android:hasCode="false"/>
    <overlay android:isStatic="true" android:priority="2000" android:targetPackage="android"/>
</manifest>
'''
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

def list_files(img, top, depth=2):
    """Regular files under top (relative names, up to depth levels) in an ext4 or EROFS image."""
    with open(img, 'rb') as f:
        fs, _ = layout.fs_type(f.read(4096))
    out = []

    def walk(path, level):
        for name, is_dir in _ls(img, fs, path):
            sub = f'{path}/{name}'
            if is_dir:
                if level < depth:
                    walk(sub, level + 1)
            else:
                out.append(sub)
    walk(top, 1)
    return fs, out


def _ls(img, fs, path):
    from . import vendor
    if fs == 'ext4':
        text = vendor.debugfs(img, f'ls -p {path}', missing_ok=path)
        if text is None:
            return []
        items = []
        for line in text.splitlines():
            parts = line.split('/')
            if len(parts) >= 7 and parts[5] not in ('', '.', '..'):
                mode = int(parts[2], 8)
                if (mode & 0o170000) in (0o040000, 0o100000):
                    items.append((parts[5], mode & 0o170000 == 0o040000))
        return items
    if fs == 'erofs':
        p = subprocess.run([_erofs_tool('dump.erofs'), '--ls', f'--path={path}', img], capture_output=True, text=True,
                           errors='replace')
        if p.returncode:
            return []
        items, listing = [], False
        for line in p.stdout.splitlines():
            if line.strip().startswith('NID') or line.strip() == 'FILENAME':
                listing = True
                continue
            m = re.fullmatch(r'\s*\d+\s+(\d+)\s+(.+)', line)
            if listing and m and m.group(2) not in ('.', '..'):
                if m.group(1) in ('1', '2'):              # EROFS_FT_REG_FILE, EROFS_FT_DIR
                    items.append((m.group(2), m.group(1) == '2'))
        return items
    raise SourceError(f'{img}: 认不出文件系统')


def read_file(img, fs, path):
    from . import vendor
    if fs == 'ext4':
        return vendor.read_regular(img, path)
    p = subprocess.run([_erofs_tool('dump.erofs'), '--cat', f'--path={path}', img], capture_output=True)
    if p.returncode:
        raise SourceError(f'dump.erofs 读 {path} 失败：{p.stderr.decode(errors="replace")[-300:]}')
    return p.stdout


def _erofs_tool(name):
    p = shutil.which(name)
    if not p:
        raise SourceError(f'找不到 {name}：要 erofs-utils（macOS: brew install erofs-utils；Linux: apt install erofs-utils）')
    return p


# ---------------------------------------------------------------- the Lenovo arrays

def parse_arrays(decoded):
    """(nits, backlight) as literal strings from an apktool-decoded overlay; None when it does not set both in res/values
    or targets another package. Raises when it sets them in a way this tool does not copy (qualified folders)."""
    man = ET.parse(os.path.join(decoded, 'AndroidManifest.xml')).getroot()
    overlay = man.find('overlay')
    if overlay is None or overlay.get(ANDROID_NS + 'targetPackage') != 'android':
        return None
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
                    raise SourceError(f'{name} 也在 res/{folder} 里（按条件生效），这里只会照抄默认值')
                found[name] = [(i.text or '').strip() for i in el.findall('item')]
    if set(found) != {NITS, BACKLIGHT}:
        return None
    return found[NITS], found[BACKLIGHT]


def check_arrays(nits, backlight):
    """None when the map is safe for DisplayDeviceConfig, else the reason. constrainNitsAndBacklightArrays() throws
    in system_server when the first point is above the minimum brightness or the last below the maximum."""
    if len(nits) != len(backlight) or len(nits) < 2:
        return f'两个数组长度不对（{len(nits)} / {len(backlight)}）'
    if not all(NUMBER.fullmatch(v) for v in nits) or not all(re.fullmatch(r'\d+', v) for v in backlight):
        return '数组里有不是数字的项'
    n, b = [float(v) for v in nits], [int(v) for v in backlight]
    if any(y < x for x, y in zip(n, n[1:])) or any(y < x for x, y in zip(b, b[1:])):
        return '数组不是递增的'
    if b[0] > 1 or b[-1] != 255:
        return f'背光范围是 {b[0]}–{b[-1]}，要从 0 或 1 开始、到 255 结束'
    return None


def lenovo_arrays(product_img, work):
    """(nits, backlight, source) from the Lenovo product image's overlays, or (None, None, reason)."""
    if not os.path.exists(product_img):
        return None, None, f'联想原厂组件里没有 {os.path.basename(product_img)}'
    t = miuicamera.tools()
    fs, files = list_files(product_img, '/overlay')
    hits = []
    for path in sorted(f for f in files if f.endswith('.apk')):
        data = read_file(product_img, fs, path)
        if not defines_arrays(data):
            continue
        apk = os.path.join(work, 'lenovo.apk')
        dec = os.path.join(work, 'lenovo')
        with open(apk, 'wb') as f:
            f.write(data)
        miuicamera.run([t['apktool'], 'd', '-f', '-s', '-o', dec, apk], f'apktool 解包联想 {path}')
        try:
            got = parse_arrays(dec)
        except SourceError as e:
            return None, None, f'{path}：{e}'
        finally:
            shutil.rmtree(dec, ignore_errors=True)
        if got:
            hits.append((path, got))
    if not hits:
        return None, None, f'联想 product 的 overlay 里没有 {NITS} / {BACKLIGHT}'
    if len({(tuple(h[1][0]), tuple(h[1][1])) for h in hits}) != 1:
        return None, None, '联想 product 有多个 overlay 给了不同的值：' + '、'.join(h[0] for h in hits)
    nits, backlight = hits[0][1]
    bad = check_arrays(nits, backlight)
    if bad:
        return None, None, f'联想 {hits[0][0]} 的值不能用：{bad}'
    return nits, backlight, hits[0][0]


# ---------------------------------------------------------------- the overlay

def build_overlay(nits, backlight, work):
    """Signed overlay APK (bytes) with only the two arrays. The zip is written with fixed timestamps and stored
    entries before zipalign / apksigner, so the result depends only on apktool's aapt2 and the inputs."""
    t = miuicamera.tools()
    for n in ('testkey.pk8', 'testkey.x509.pem'):
        if not os.path.isfile(os.path.join(miuicamera.KEY_DIR, n)):
            raise SourceError(f'缺 tools/apksign/{n}（仓库自带，重新检出）')
    src = os.path.join(work, 'overlay')
    os.makedirs(os.path.join(src, 'res', 'values'))
    with open(os.path.join(src, 'AndroidManifest.xml'), 'w') as f:
        f.write(MANIFEST)
    with open(os.path.join(src, 'apktool.yml'), 'w') as f:
        f.write(APKTOOL_YML)
    items = lambda vs: ''.join(f'<item>{v}</item>' for v in vs)
    with open(os.path.join(src, 'res', 'values', 'arrays.xml'), 'w') as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
                f'    <array name="{NITS}">{items(nits)}</array>\n'
                f'    <integer-array name="{BACKLIGHT}">{items(backlight)}</integer-array>\n</resources>\n')
    built = os.path.join(work, 'built.apk')
    miuicamera.run([t['apktool'], 'b', '-o', built, src], 'apktool 打包亮度 overlay')
    unsigned = os.path.join(work, 'unsigned.apk')
    with zipfile.ZipFile(built) as b, zipfile.ZipFile(unsigned, 'w') as u:
        names = sorted(b.namelist())
        if names != ['AndroidManifest.xml', 'resources.arsc']:
            raise SourceError(f'亮度 overlay：apktool 打出的条目是 {names}')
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
    # read the result back: the arrays must come out exactly as given
    dec = os.path.join(work, 'check')
    miuicamera.run([t['apktool'], 'd', '-f', '-s', '-o', dec, signed], 'apktool 核对亮度 overlay')
    if parse_arrays(dec) != (list(nits), list(backlight)):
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
    fs, files = list_files(img, '/overlay')
    for path in files:
        if path.endswith('.apk') and defines_arrays(read_file(img, fs, path)):
            return f'跳过：vendor 的 {path} 已经给了亮度映射'
    apks = sorted(f for f in files if f.endswith('.apk') and f.count('/') == 2)
    if not apks:
        return '跳过：vendor 没有 /overlay'
    with tempfile.TemporaryDirectory() as work:
        nits, backlight, source = lenovo_arrays(product_img, work)
        if nits is None:
            return f'跳过：{source}'
        data = build_overlay(nits, backlight, work)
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
    return (f'已应用：{VENDOR_APK}（{len(nits)} 个点，背光 {backlight[0]}–{backlight[-1]} → {nits[0]}–{nits[-1]} nits，'
            f'取自联想 product {source}）')
