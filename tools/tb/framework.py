"""framework: system, system_ext and product of the new super, from the official Xiaomi Pad 8 (yupei) images.

Every change and its reason is listed in docs/porting.md ("框架侧"). In short:
  system      media.settings.xml commented out (the Lenovo vendor has no media_profiles_vendor.xml: zygote aborts);
              product/pangu/system and mi_ext's system permission file moved in (Xiaomi's vendor overlays them at
              boot, the Lenovo vendor does not); Lenovo Tab Pen Plus and magnetic cover (hall_irq) key layouts
              (double tap to wake goes through the vendor touchstub, #119); services.jar patched: the refresh rate is
              capped to a rate the Lenovo panel can sense the pen at while the pen is in use (tb/penrate.py, #160);
              the Lenovo audio HAL is told the screen orientation (ro.audio.monitorRotation + Lenovo's
              "screen_rotation="), so it swaps left and right in upside-down landscape (tb/audiorotation.py); the Lenovo Tab Pen Plus shows as a
              connected stylus in Settings "Stylus and keyboard" (tb/stylusids.py, #215); the Lenovo Tab Pen Pro / Pro 2
              motor gets the stock writing haptics over Bluetooth LE GATT (tb/penhaptic.py, #247);
              microphone privacy and volume mute state drive the Lenovo keyboard's microphone and volume mute
              indicators through the vendor HAL (tb/keyboardled.py, #195);
              priv-app/HTMLViewer patched and re-signed: Settings' "My device" shows the Lenovo specifications
              instead of the ones Xiaomi's server has for Xiaomi Pad 8 (tb/devicespecs.py, #192)
  system_ext  miui-services.jar patched: Xiaomi eye-care settings also drive the AOSP night display; the Lenovo
              keyboard's split-screen and maximize-window keys trigger the native split-screen and full-window
              actions (#188);
              lib64/libmiinputflinger.so: vertical test of the edge back gesture gets a 20 px minimum (#141)
  product     mi_ext/product merged in (same reason as pangu); build.prop: 4 KiB pages, no lcd_density,
              Xiaomi Pad 8 identity taken from the yupei odm (the Lenovo odm would otherwise make the device
              "TB710FU" to the Xiaomi framework) except the market name, which is Lenovo's (#192), stylus on, skiagl;
              the two USB NCM overlays from work/overlay/ when present; Xiaomi Camera patched for the Lenovo camera
              HAL (front camera role, persist check; tb/miuicamera.py, #48), its stale prebuilt oat/ dropped; the system
              updater (app/Updater) removed: it would fetch Xiaomi Pad 8's own OTA, whose firmware is for another SoC (#49);
              overlay/TB710FUMicToggleOverlay.apk: config_supportsMicToggle on, so the Lenovo keyboard's microphone-mute
              key toggles the microphone privacy state like on Lenovo's firmware (tb/micmute.py, #171)
Files keep the uid/gid/mode/SELinux label of the official images; added files take them from a named source.

Output: work/build/framework/<version>[-nofind][-debug]/{system,system_ext,product}.img + framework.json.
Needs erofs-utils (fsck.erofs, mkfs.erofs), and for the camera fix Java, apktool, zipalign and apksigner.
"""
import errno, glob, json, os, re, shutil, stat, subprocess, sys, tarfile, time, uuid

from pathlib import Path
from xml.dom import minidom

from . import aikeyzh, audiorotation, debloat, devicespecs, face, keyboardled, layout, micmute, miuicamera, miuiinput, miuiservices, penhaptic, penrate, stylusids
from .vendor import DISPLAYFEATURE_VERSIONS, PEN_FEATURES
from .backup import file_sha256
from .sources import WORK, SourceError

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from erofs_meta import Erofs  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KEYLAYOUTS = ('Vendor_17ef_Product_617f.kl',   # Lenovo Tab Pen Plus
              'hall_irq.kl')                   # magnetic cover: hall sensor keys -> sleep / wake (#54)
# Lenovo keyboard: a device layout replaces Generic.kl whole, so these two are generated from this Xiaomi version's
# own Generic.kl plus the extra keys below, not shipped as copies (#135, #188).
KEYBOARD_KL = ('Vendor_17ef_Product_6271.kl',  # Lenovo Keyboard Pack, IIC 17ef:6271
               'Vendor_17ef_Product_187f.kl')  # the same keyboard over USB 17ef:187f
# Extra key usages appended to Generic.kl: (HID usage, KeyLayoutMap label). A label unknown to this framework's
# KeyEvent table makes KeyLayoutMap reject the whole file, so only use names it accepts.
#   MUTE   - microphone mute; stock ZUXOS 6271.kl maps it the same way (#135)
#   FULLSCREEN - maximize-window key; bare KEYCODE_FULLSCREEN (325) normally does nothing. miuiservices patches
#            KeyboardCombinationManagerStubImpl to call native launch_app_full_window (Meta+Up) (#188)
#   WINDOW - split-screen key; bare KEYCODE_WINDOW (171) normally does nothing. miuiservices patches
#            KeyboardCombinationManagerStubImpl to consume it and call native launch_split_screen_to_left (#188)
#   MI_AI  - AI key; Xiaomi's label for KEYCODE_MI_AI (690). MiuiKeyShortcutRuleManager only registers the
#            690 single-key rule when AI_KEY_FEATURE is true; MiAiKeyRule then runs the native XiaoAi action (#188)
EXTRA_KEYS = (('0x0c0391', 'MUTE'),
              ('0x0c0394', 'FULLSCREEN'),
              ('0x0c0395', 'WINDOW'),
              ('0x0c0398', 'MI_AI'))
# MiuiKeyShortcutRuleManager only registers the KEYCODE_MI_AI single-key rule when this custom feature is true.
# The imported tablet image leaves it unset (default false) while its shortcut config already has the 690 rule.
AI_KEY_FEATURE = 'input_shortcut_support_ai_key'
OVERLAYS = ('TB710FUTetheringOverlay.apk', 'TB710FUConnectivityOverlay.apk')
MTIME = 1230768000

# Xiaomi Pad 8 identity as the yupei odm reports it (odm/etc/build.prop of OS4.0.5.0.XPZCNXM)
YUPEI_ID = {'brand': 'Xiaomi', 'device': 'yupei', 'manufacturer': 'Xiaomi', 'model': '25097RP43C',
            'name': 'yupei', 'marketname': 'Xiaomi Pad 8', 'cert': '25097RP43C'}

DEBUG_RC = """# TB710FU debug build: keep adb in the USB configuration
on property:sys.boot_completed=1 && property:sys.usb.config=mtp
    setprop sys.usb.config mtp,adb

on property:sys.boot_completed=1 && property:sys.usb.config=none
    setprop sys.usb.config adb
"""


def tool(name):
    p = shutil.which(name)
    if not p:
        raise SourceError(f'找不到 {name}：要 erofs-utils（macOS: brew install erofs-utils；Linux: apt install erofs-utils）')
    return p


def finder_file(name):
    """macOS Finder / Spotlight metadata (.DS_Store, AppleDouble ._*) that can appear in an extracted tree on a Mac."""
    return name == '.DS_Store' or name.startswith('._')


def leftovers(stage, directory, keep):
    """Files in an app directory other than `keep`, after a patch replaced its APK and removed oat/.
    Host Finder metadata the image never had is ignored (Stage.mkfs leaves it out anyway)."""
    rel_dir = os.path.relpath(directory, stage.root)
    return sorted(x for x in os.listdir(directory) if x != keep and not
                  (finder_file(x) and os.path.join(rel_dir, x) not in stage.meta and os.path.join(rel_dir, x) not in stage.extra))


def rmtree(path):
    """shutil.rmtree that survives Finder dropping a .DS_Store into a directory while it is being removed."""
    for attempt in range(5):
        try:
            shutil.rmtree(path)
            return
        except FileNotFoundError:
            return
        except OSError as e:
            if e.errno != errno.ENOTEMPTY or attempt == 4:
                raise
            time.sleep(0.2)


def extract(img, dest):
    if os.path.exists(dest):
        rmtree(dest)
    os.makedirs(dest)
    p = subprocess.run([tool('fsck.erofs'), f'--extract={dest}', img], capture_output=True, text=True)
    if p.returncode:
        raise SourceError(f'fsck.erofs 解包 {img} 失败：{(p.stdout + p.stderr)[-400:]}')


def meta_of(img, cache):
    if os.path.exists(cache) and os.path.getmtime(cache) > os.path.getmtime(img):
        return json.load(open(cache))
    m = Erofs(img).walk()
    json.dump(m, open(cache, 'w'))
    return m


def move(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.lexists(dst) and not os.path.isdir(dst):
        os.remove(dst)
    shutil.move(src, dst)


class Stage:
    """An extracted partition plus the metadata of every path that did not come from its own image."""

    def __init__(self, name, root, meta, version=''):
        self.name, self.root, self.meta, self.extra, self.defaulted = name, root, meta, {}, []
        self.skipped = []                              # macOS metadata files left out of the image
        # fixed filesystem UUID: mkfs.erofs picks a random one, which makes every build of the same tree differ
        self.uuid = str(uuid.uuid5(uuid.NAMESPACE_URL, f'tb710fu:{version}:{name}'))

    def add(self, rel, meta, mode=None):
        m = dict(meta)
        if mode is not None:
            m['mode'] = mode
        self.extra[rel] = m

    def lookup(self, rel, is_dir):
        m = self.extra.get(rel) or self.meta.get(rel)
        if m:
            return m
        parent = self.extra.get(os.path.dirname(rel) or '.') or self.meta.get(os.path.dirname(rel) or '.') or {}
        self.defaulted.append(rel)
        return {'uid': parent.get('uid', 0), 'gid': parent.get('gid', 0),
                'mode': 0o040755 if is_dir else 0o100644,
                'xattrs': {k: v for k, v in parent.get('xattrs', {}).items() if k == 'security.selinux'}}

    def mkfs(self, img):
        """Write the staged tree as a PAX tar (with xattrs), drop the tree, then mkfs.erofs --tar=f.

        (mkfs.erofs 1.9 reads large members of a tar more than once, so the tar cannot come from a pipe.)
        """
        tpath = img + '.tar'
        t = tarfile.open(tpath, 'w', format=tarfile.PAX_FORMAT, encoding='utf-8', errors='surrogateescape')
        entries = ['.']
        for r, dirs, files in os.walk(self.root):
            dirs.sort()
            for x in dirs + sorted(files):
                rel = os.path.relpath(os.path.join(r, x), self.root)
                if finder_file(x) and rel not in self.meta and rel not in self.extra:
                    self.skipped.append(rel)           # never part of an Android image; would get defaulted metadata
                    if x in dirs:
                        dirs.remove(x)
                    continue
                entries.append(rel)
        for rel in entries:
            full = os.path.join(self.root, rel)
            st = os.lstat(full)
            m = self.lookup(rel, stat.S_ISDIR(st.st_mode))
            ti = tarfile.TarInfo('.' if rel == '.' else './' + rel)
            ti.uid, ti.gid, ti.mode, ti.mtime = m['uid'], m['gid'], m['mode'] & 0o7777, MTIME
            ti.pax_headers = {f'SCHILY.xattr.{k}': bytes.fromhex(v).decode('utf-8', 'surrogateescape')
                              for k, v in m.get('xattrs', {}).items()}
            if stat.S_ISLNK(st.st_mode):
                ti.type, ti.linkname = tarfile.SYMTYPE, os.readlink(full)
                t.addfile(ti)
            elif stat.S_ISDIR(st.st_mode):
                ti.type = tarfile.DIRTYPE
                t.addfile(ti)
            else:
                ti.size = st.st_size
                with open(full, 'rb') as fh:
                    t.addfile(ti, fh)
        t.close()
        rmtree(self.root)                              # the tar has everything now; keeps the peak disk use down
        if os.path.exists(img):
            os.remove(img)
        p = subprocess.run([tool('mkfs.erofs'), '-b4096', '-zlz4hc,9', f'-T{MTIME}', f'-U{self.uuid}', '--tar=f', img, tpath],
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        os.remove(tpath)
        if p.returncode:
            raise SourceError(f'mkfs.erofs {self.name} 失败：{p.stderr.decode(errors="replace")[-400:]}')
        return len(entries)


# ---------------------------------------------------------------- edits

def edit_lines(path, fn):
    lines = open(path, encoding='utf-8', errors='surrogateescape').read().splitlines()
    out = fn(lines)
    open(path, 'w', encoding='utf-8', errors='surrogateescape').write('\n'.join(out) + '\n')


def apply_product_feature_overrides(system, product):
    """Apply the framework-side custom feature overrides.

    The four pen MIPP flags and the AI-key feature are validated separately: an invalid AI entry only skips the
    AI key (the pen flags are still written), and an invalid pen entry only skips the pen flags. Returns
    (pen_skip, ai_skip): None when that feature was applied, otherwise the reason it was skipped.
    """
    path = Path(product.root).resolve() / 'etc/cust_features/device_features.xml'
    if path.resolve() != path:
        reason = 'product 配置路径含符号链接'
        return reason, reason
    try:
        features = path.read_bytes()
    except FileNotFoundError:
        reason = '没有 product/etc/cust_features/device_features.xml'
        return reason, reason

    # Match real XML elements (comments and whitespace can vary between releases).
    with minidom.parseString(features) as doc:
        if doc.documentElement.tagName != 'cust_features':
            reason = 'product 配置的 XML 根元素不匹配'
            return reason, reason

        def valid_bool(name):
            entries = [e for e in doc.getElementsByTagName('bool') if e.getAttribute('name') == name]
            if len(entries) != 1:
                return None, None, f'{name} 匹配到 {len(entries)} 项'
            entry = entries[0]
            if entry.parentNode.nodeName != 'cust_feature' or entry.parentNode.parentNode is not doc.documentElement:
                return None, None, f'{name} 的 XML 层级不匹配'
            node = entry.firstChild
            if (node is None or node.nextSibling is not None or node.nodeType != node.TEXT_NODE
                    or node.data.strip() not in ('true', 'false')):
                return None, None, f'{name} 不是预期的布尔值'
            return entry, node, None

        # Validate all four pen MIPP flags before changing any of them. A later validation failure must not leave
        # earlier in-memory edits behind.
        pen_nodes, pen_error = [], None
        for name in PEN_FEATURES:
            entry, node, reason = valid_bool(name)
            if reason:
                pen_error = reason
                break
            pen_nodes.append(node)
        if pen_error is None:
            for node in pen_nodes:
                node.data = 'false'

        # The AI-key flag may be absent from the donor image; if present it must be valid before it is changed.
        ai_error = None
        matches = [e for e in doc.getElementsByTagName('bool') if e.getAttribute('name') == AI_KEY_FEATURE]
        if len(matches) > 1:
            ai_error = f'{AI_KEY_FEATURE} 匹配到 {len(matches)} 项'
        elif matches:
            entry, node, reason = valid_bool(AI_KEY_FEATURE)
            if reason:
                ai_error = reason
            else:
                node.data = 'true'
        else:
            parents = [n for n in doc.documentElement.childNodes
                       if n.nodeType == n.ELEMENT_NODE and n.nodeName == 'cust_feature']
            if not parents:
                ai_error = 'product 配置的 cust_features 下没有 cust_feature'
            else:
                entry = doc.createElement('bool')
                entry.setAttribute('name', AI_KEY_FEATURE)
                entry.appendChild(doc.createTextNode('true'))
                parents[0].appendChild(entry)
        product_xml = doc.toxml(encoding='UTF-8')

    # The native SKU reader and CustFeatureResolveHelper open this literal path. Preserve any donor-owned native
    # config until its layout has been checked; never follow image symlinks. A shared-path problem skips both
    # features; otherwise each feature keeps its own result.
    root = Path(system.root).resolve()
    native = root / 'mi_ext/product/etc/cust_features/device_features.xml'
    shared_error = None
    if native.resolve() != native or not (root / 'mi_ext').is_dir():
        shared_error = '原生 SKU 配置目录布局不匹配'
    else:
        dirs = [root / 'mi_ext/product', native.parent.parent, native.parent]
        for directory in dirs:
            if directory.exists() and not directory.is_dir():
                shared_error = '原生 SKU 配置路径含非目录条目'
                break
        if shared_error is None and native.exists():
            shared_error = '底包已有原生 SKU 配置，保留原文件'
    if shared_error is not None:
        return pen_error or shared_error, ai_error or shared_error
    if pen_error is not None and ai_error is not None:
        return pen_error, ai_error

    for directory in dirs:
        if not directory.exists():
            directory.mkdir()
            system.add(directory.relative_to(root).as_posix(), system.meta['mi_ext'])
    overrides = ''
    if pen_error is None:
        overrides += ''.join(f'        <bool name="{name}">false</bool>\n' for name in PEN_FEATURES)
    if ai_error is None:
        overrides += f'        <bool name="{AI_KEY_FEATURE}">true</bool>\n'
    native.write_text(f'<cust_features>\n    <cust_feature>\n{overrides}    </cust_feature>\n</cust_features>\n',
                      encoding='utf-8')
    system.add(native.relative_to(root).as_posix(), system.meta['system/etc/init/apexd.rc'], 0o100644)
    path.write_bytes(product_xml)
    return pen_error, ai_error


FACE_ARRAYS = ('support_face_unlock_region_global', 'support_face_unlock_region_dom')
FACE_BOOLS = ('support_multi_face_input', 'support_multi_face_input_global', 'support_tee_face_unlock')


def disable_face_unlock(path):
    """Xiaomi Settings shows face unlock when the current region is in support_face_unlock_region_* (MiuiFaceManager.
    isHardwareDetected -> isFaceFeatureSupport). The Lenovo vendor has no Xiaomi face service, so the entry crashes
    (#118). Empty both region lists and turn the face flags off; returns what changed, or the reason for skipping."""
    s = open(path, encoding='utf-8', errors='surrogateescape').read()
    done = []
    for name in FACE_ARRAYS:
        pat = re.compile(r'(<string-array name="%s">)(.*?)(</string-array>)' % re.escape(name), re.S)
        found = pat.findall(s)
        if len(found) != 1:
            return f'跳过：{name} 不是唯一一处'
        if found[0][1].strip():
            s = pat.sub(lambda m: m.group(1) + '\n    ' + m.group(3), s)
            done.append(name)
    for name in FACE_BOOLS:
        pat = re.compile(r'<bool name="%s">(true|false)</bool>' % re.escape(name))
        found = pat.findall(s)
        if len(found) > 1:
            return f'跳过：{name} 有多处'
        if found == ['true']:
            s = pat.sub(f'<bool name="{name}">false</bool>', s)
            done.append(name)
    open(path, 'w', encoding='utf-8', errors='surrogateescape').write(s)
    return '已关闭：' + '、'.join(done) if done else '已经是关闭的'


FACE_APP = 'com.miui.face'
FACE_DIR = 'app/Biometric'
FACE_META_FROM = 'app/MIUIXiaomiAccount'          # an ordinary product app: system_file label, root 0755 / 0644


def apk_certs(apk):
    """SHA-256 digests of the signer certificates of an APK (apksigner verify --print-certs)."""
    t = miuicamera.find('apksigner')
    if not t:
        raise SourceError('没有 apksigner：在 Android SDK build-tools 里（见 docs/testing.md）')
    r = subprocess.run([t, 'verify', '--print-certs', apk], capture_output=True, text=True,
                       encoding='utf-8', errors='replace', env=miuicamera.tool_env())
    if r.returncode:
        raise SourceError(f'apksigner 核对 {apk} 的签名失败：{(r.stderr or r.stdout).strip()[-400:]}')
    return sorted(set(re.findall(r'certificate SHA-256 digest: ([0-9a-f]{64})', r.stdout)))


def apk_badging(apk):
    t = miuicamera.find('aapt2')
    if not t:
        raise SourceError('没有 aapt2：在 Android SDK build-tools 里（见 docs/testing.md）')
    r = subprocess.run([t, 'dump', 'badging', apk], capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    if r.returncode:
        raise SourceError(f'aapt2 读不了 {apk}：{(r.stderr or r.stdout).strip()[-400:]}')
    pkg = re.search(r"^package: name='([^']+)' versionCode='([^']*)' versionName='([^']*)'", r.stdout, re.M)
    native = re.search(r"^native-code: (.*)$", r.stdout, re.M)
    return {'package': pkg and pkg.group(1), 'version': pkg and f'{pkg.group(3)} ({pkg.group(2)})',
            'abis': re.findall(r"'([^']+)'", native.group(1)) if native else []}


def add_software_face(P, meta, sysroot, apk, df):
    """Xiaomi's software (non-TEE) face unlock (com.miui.face) as a product app, and
    support_tee_face_unlock=false so MiuiFaceManager takes the non-TEE path (#126). The APK runs as the system uid,
    so it must be signed with the same platform certificate as this framework; everything is checked before the tree
    is touched. Returns a short description."""
    if not os.path.isfile(apk):
        raise SourceError(f'人脸 APK 不存在：{apk}')
    b = apk_badging(apk)
    if b['package'] != FACE_APP:
        raise SourceError(f'{apk} 不是小米人脸（包名 {b["package"]}，应为 {FACE_APP}）')
    if 'arm64-v8a' not in b['abis']:
        raise SourceError(f'{apk} 没有 arm64-v8a 的库（{b["abis"]}）')
    fres = os.path.join(sysroot, 'framework', 'framework-res.apk')
    platform, mine = apk_certs(fres), apk_certs(apk)
    if not platform or mine != platform:
        raise SourceError(f'{apk} 的签名证书和这个小米版本的平台证书不同（{mine} ≠ {platform}）：'
                          '它以 system 身份运行，签名必须一致')
    if os.path.exists(os.path.join(P.root, FACE_DIR)):
        raise SourceError(f'product 里已经有 {FACE_DIR}：这个小米版本没核对过')
    if FACE_META_FROM not in meta['product'] or FACE_META_FROM + '/MIUIXiaomiAccount.apk' not in meta['product']:
        raise SourceError(f'product 里没有 {FACE_META_FROM}：借不到元数据，这个小米版本没核对过')
    s = open(df, encoding='utf-8', errors='surrogateescape').read()
    tee = re.findall(r'<bool name="support_tee_face_unlock">(true|false)</bool>', s)
    if len(tee) != 1:
        raise SourceError(f'device_features 里 support_tee_face_unlock 有 {len(tee)} 处，应为 1 处')
    for name in FACE_ARRAYS:
        if not re.search(r'<string-array name="%s">\s*<item>' % re.escape(name), s):
            raise SourceError(f'device_features 的 {name} 是空的：设置里不会显示人脸入口')
    d = os.path.join(P.root, FACE_DIR)
    os.makedirs(d)
    shutil.copyfile(apk, os.path.join(d, 'Biometric.apk'))
    P.add(FACE_DIR, meta['product'][FACE_META_FROM], 0o040755)
    P.add(FACE_DIR + '/Biometric.apk', meta['product'][FACE_META_FROM + '/MIUIXiaomiAccount.apk'], 0o100644)
    open(df, 'w', encoding='utf-8', errors='surrogateescape').write(
        s.replace('<bool name="support_tee_face_unlock">true</bool>', '<bool name="support_tee_face_unlock">false</bool>'))
    return f'{FACE_APP} {b["version"]}，sha256 {file_sha256(apk)[:16]}…'


def patch_device_features(path, add144):
    """The yupei fpsList has 120/90/60 (the refresh rates offered in Settings).
    - add 144 (add144) when the panel, the UI and the display HAL also do it, so the MIUI refresh-rate policy
      accepts the selection instead of falling back to 60 (#97);
    - drop 90: the panel cannot sense the pen at all at 90 Hz (not even the pen-near key penrate.py reacts to), and
      the Lenovo stock settings offer 60 / 120 / 144 only (performanceconfig.xml AvailableRefreshRateListForSettings,
      90 commented out), #160.
    Returns (before, after); the file is only written when they differ."""
    s = open(path, encoding='utf-8', errors='surrogateescape').read()
    m = re.search(r'<integer-array name="fpsList">.*?</integer-array>', s, re.S)
    if not m:
        raise SourceError('device_features/yupei.xml 里找不到 fpsList')
    nums = [int(x) for x in re.findall(r'<item>(\d+)</item>', m.group(0))]
    after = sorted((set(nums) - {90}) | ({144} if add144 else set()), reverse=True)
    if after == nums:
        return nums, after
    body = ''.join(f'        <item>{n}</item>\n' for n in after)
    block = '<integer-array name="fpsList">\n' + body + '    </integer-array>'
    open(path, 'w', encoding='utf-8', errors='surrogateescape').write(s[:m.start()] + block + s[m.end():])
    return nums, after


def system_prop(lines, debug, rotation=False):
    out = []
    key = audiorotation.PROP.split('=', 1)[0]
    for l in lines:
        if rotation and l.split('=', 1)[0].strip() == key:
            l = '# TB710FU: set below (tb/audiorotation.py)\n#' + l
        if l.startswith('media.settings.xml=/vendor/etc/media_profiles_vendor.xml'):
            l = '# TB710FU: the Lenovo vendor has no media_profiles_vendor.xml\n#' + l
        if debug and l in ('ro.adb.secure=1', 'ro.debuggable=0'):
            l = l[:-1] + ('0' if 'secure' in l else '1')
        out.append(l)
    if rotation:
        out += ['', '# TB710FU: tell the Lenovo audio HAL the screen orientation (tb/audiorotation.py)', audiorotation.PROP]
    if debug:
        out += ['', '# TB710FU debug build', 'persist.sys.usb.config=adb', 'persist.service.adb.enable=1']
    return out


def product_prop(lines, miext, keep_finddevice, debug):
    drop = {'ro.product.build.no_bionic_page_size_macro', 'ro.sf.lcd_density'}

    def edit(l):
        """The TB710FU form of one build.prop line, or None to leave it out. Applied to product's own lines and to
        the merged mi_ext lines alike: a later line with the same key wins, so a key fixed only in product would
        be overridden by mi_ext (#116)."""
        k = l.split('=', 1)[0] if '=' in l and not l.startswith('#') else None
        if k in drop:
            return '# removed for TB710FU (4 KiB-page kernel, native density): ' + l
        if k == 'ro.product.cpu.pagesize.max':
            return 'ro.product.cpu.pagesize.max=4096'
        if k and k.startswith('ro.product.product.'):
            return None                                    # replaced by the identity below
        return l

    out = [e for e in map(edit, lines) if e is not None]
    out += ['', '# ---- merged from mi_ext/etc/build.prop (mi_ext is merged into product) ----']
    for l in miext:
        if l and not l.startswith('#') and not l.startswith('ro.vendor.build.ab_ota_partitions='):
            e = edit(l)
            if e is not None:
                out.append(e)
    out += ['', '# ---- TB710FU ----',
            '# Xiaomi Pad 8 identity (from the yupei odm); product first, so the Lenovo odm does not win',
            'ro.product.property_source_order=product,odm,vendor,system_ext,system']
    out += [f'ro.product.product.{k}={v}' for k, v in YUPEI_ID.items() if k != 'marketname']
    # the name Settings and the device name show: Lenovo's (its vendor's ro.vendor.config.lgsi.market_name); the
    # identity above (brand, device, model, ...) stays Xiaomi Pad 8's, which the Xiaomi services key on (#192)
    out += [f'ro.product.product.marketname={devicespecs.MARKETNAME}']
    out += ['persist.sys.stylus.enable=1',
            '# wireless display colours: Skia/Vulkan TextureView YUV->RGB is wrong here, GL is right',
            'debug.hwui.renderer=skiagl']
    if debug:
        out += ['', '# TB710FU debug build', 'ro.adb.secure=0', 'ro.debuggable=1']
    # the value that takes effect is the last one
    last = {}
    for l in out:
        if '=' in l and not l.startswith('#'):
            k, v = l.split('=', 1)
            last[k] = v
    for k in drop:
        if k in last:
            raise SourceError(f'product build.prop：{k} 仍然生效')
    if last.get('ro.product.cpu.pagesize.max', '4096') != '4096':
        raise SourceError('product build.prop：ro.product.cpu.pagesize.max 不是 4096')
    return out


def build(xiaomi_dir=None, keep_finddevice=True, debug=False, face_apk=None, with_face=True, trim=(), edge_apk=None,
          chrome_apk=None):
    if edge_apk and chrome_apk:
        raise SourceError('--edge-apk 和 --chrome-apk 只能选一个')
    chrome_input = None
    if chrome_apk:
        chrome_input = debloat.check_chrome(chrome_apk)  # fail before extracting or rebuilding any images
    if not xiaomi_dir:
        # finished imports only: glob skips the hidden temporary folders of an import in progress
        c = sorted(glob.glob(os.path.join(WORK, 'xiaomi', '*', 'xiaomi.json')), key=os.path.getmtime)
        xiaomi_dir = os.path.dirname(c[-1]) if c else None
    if not xiaomi_dir or not os.path.exists(os.path.join(xiaomi_dir, 'xiaomi.json')):
        raise SourceError('没有小米官方组件：先跑 tb710fu.py import')
    info = json.load(open(os.path.join(xiaomi_dir, 'xiaomi.json')))
    tag = info['version'] + ('' if keep_finddevice else '-nofind') + ('-debug' if debug else '')
    out = os.path.join(WORK, 'build', 'framework', tag)
    stage = os.path.join(out, 'stage')
    os.makedirs(stage, exist_ok=True)
    img = {n: os.path.join(xiaomi_dir, f'{n}.img') for n in ('system', 'system_ext', 'product', 'mi_ext')}
    print(f'框架侧：{xiaomi_dir} → {out}')
    print('  读元数据、解包 system / system_ext / product / mi_ext …', flush=True)
    meta = {n: meta_of(img[n], os.path.join(out, f'meta_{n}.json'))
            for n in ('system', 'system_ext', 'product', 'mi_ext')}
    for n in ('system', 'system_ext', 'product', 'mi_ext'):
        extract(img[n], os.path.join(stage, n))
    S = Stage('system', os.path.join(stage, 'system'), meta['system'], info['version'])
    E = Stage('system_ext', os.path.join(stage, 'system_ext'), meta['system_ext'], info['version'])
    P = Stage('product', os.path.join(stage, 'product'), meta['product'], info['version'])
    M = os.path.join(stage, 'mi_ext')
    changes = {'system': [], 'system_ext': [], 'product': []}
    sysroot = os.path.join(S.root, 'system')

    # system_ext: the Xiaomi displayfeature eye care / color temperature need kernel/panel nodes the
    # Lenovo vendor does not have. Mirror them into the AOSP color pipeline so the Settings entries do something (#122, #139).
    print('  system_ext：护眼、色温同步到 AOSP 显示色彩（apktool 解包 miui-services.jar 的 dex → 补丁 → 重新打包）…', flush=True)
    fw = os.path.join(E.root, 'framework')
    jar = os.path.join(fw, 'miui-services.jar')
    if not os.path.isfile(jar):
        raise SourceError('system_ext 里没有 framework/miui-services.jar：这个小米版本没核对过')
    ms = miuiservices.build(jar, jar + '.tb710fu', os.path.join(out, 'miuiservices'),
                            chrome_directory=chrome_input['directory'] if chrome_input else None)
    if ms['patched']:
        os.replace(jar + '.tb710fu', jar)         # same path: keeps the official uid/gid/mode/SELinux label
        # compiled against the old dex (ART would refuse them and fall back to JIT), and the fs-verity metadata
        # generated for the old files; files without .fsv_meta are ordinary (no product file has one)
        stale = [jar + '.fsv_meta', jar + '.prof', jar + '.prof.fsv_meta']
        for arch in glob.glob(os.path.join(fw, 'oat', '*')):
            stale += [os.path.join(arch, f'miui-services.{x}{m}') for x in ('odex', 'vdex', 'art') for m in ('', '.fsv_meta')]
        gone = sorted(os.path.relpath(f, E.root) for f in stale if os.path.isfile(f))
        for f in stale:
            if os.path.isfile(f):
                os.remove(f)
        ms['removed'] = gone
        what = {'eyecare': '护眼模式 → AOSP 夜间显示（#122）', 'color': '色温 → AOSP 白点矩阵（#139）',
                'expert': '色彩高级模式 R / G / B → AOSP 矩阵（#226，入口 miui.intent.action.SCREEN_EXPERT）',
                'chrome-preinstall': 'Chrome 使用平台 legacy 预装流程复制到 /data/app/（#287）',
                'keyboardkeys': '原装键盘分屏/放大窗口键：KEYCODE_WINDOW → 原生向左分屏、'
                                'KEYCODE_FULLSCREEN → 原生放大窗口（#188）'}
        changes['system_ext'].append('framework/miui-services.jar：' + '；'.join(what[n] for n in ms['applied'])
                                     + f'（{ms["dex"]}），去掉旧的 ' + '、'.join(gone))
    for name, why in ms['skipped'].items():
        label = {'eyecare': '护眼模式（#122）', 'color': '色温（#139）', 'expert': '色彩高级模式（#226）',
                 'keyboardkeys': '原装键盘分屏/放大窗口键（#188）'}[name]
        print(f'  ⚠ {label}补丁跳过（{why}）：这一项不起作用', flush=True)
        changes['system_ext'].append(f'{label}补丁跳过：{why}')

    # system_ext: the Lenovo panel reports the right edge clamped for the first samples, which the Xiaomi input
    # dispatcher takes for a vertical swipe and hands to the app: give its vertical test a 20 px minimum (#141).
    print('  system_ext：右侧边缘返回手势（libmiinputflinger 竖直判定加 20 px 下限）…', flush=True)
    lib = os.path.join(E.root, miuiinput.REL)
    if not os.path.isfile(lib):
        raise SourceError(f'system_ext 里没有 {miuiinput.REL}：这个小米版本没核对过')
    try:
        mi = miuiinput.patch(lib)
        for f in (lib + '.fsv_meta',):
            if os.path.isfile(f):
                os.remove(f)
                mi['removed'] = os.path.relpath(f, E.root)
        changes['system_ext'].append(f'{miuiinput.REL}：侧滑返回的竖直判定加 20 px 下限（#141）')
    except miuiinput.Skip as e:
        mi = {'skipped': str(e)}
        print(f'  ⚠ 右侧边缘返回手势补丁跳过（{e}）：这一项不起作用', flush=True)
        changes['system_ext'].append(f'右侧边缘返回手势补丁跳过：{e}')
    e_changed = ms['patched'] or 'sha256' in mi

    # system
    # The Lenovo panel cannot sense the pen at 90 / 144 Hz: cap the rate while the pen is in use, as the Lenovo
    # stock system does (#160)
    print('  system：用笔时把刷新率降到 120 / 60 Hz（apktool 解包 services.jar 的 dex → 补丁 → 重新打包）…', flush=True)
    sjar = os.path.join(sysroot, 'framework', 'services.jar')
    if not os.path.isfile(sjar):
        raise SourceError('system 里没有 framework/services.jar：这个小米版本没核对过')
    pr = penrate.build(sjar, sjar + '.tb710fu', os.path.join(out, 'penrate'))
    if pr['patched']:
        os.replace(sjar + '.tb710fu', sjar)       # same path: keeps the official uid/gid/mode/SELinux label
        sfw = os.path.dirname(sjar)
        stale = [sjar + '.fsv_meta', sjar + '.prof', sjar + '.prof.fsv_meta']
        for arch in glob.glob(os.path.join(sfw, 'oat', '*')):
            stale += [os.path.join(arch, f'services.{x}{m}') for x in ('odex', 'vdex', 'art') for m in ('', '.fsv_meta')]
        pr['removed'] = sorted(os.path.relpath(f, S.root) for f in stale if os.path.isfile(f))
        for f in stale:
            if os.path.isfile(f):
                os.remove(f)
        changes['system'].append(f'framework/services.jar：用笔时刷新率上限 120 Hz（选 90 Hz 时 60 Hz），停笔 10 秒恢复，笔靠近的 249 键也算（#160，'
                                 f'{pr["dex"]}），去掉旧的 ' + '、'.join(pr['removed']))
    else:
        print(f'  ⚠ 用笔降刷新率补丁跳过（{pr["reason"]}）：90 / 144 Hz 下笔仍不能用', flush=True)
        changes['system'].append(f'用笔降刷新率补丁跳过：{pr["reason"]}')
    # The Lenovo audio HAL swaps left and right in upside-down landscape when told the screen orientation: send it
    # as the Lenovo stock AudioService does (AOSP rotation monitoring + Lenovo's "screen_rotation=")
    print('  system：把屏幕方向告诉联想音频 HAL，倒着横拿时对调左右声道（apktool 解包 services.jar 的 dex → 补丁 → 重新打包）…', flush=True)
    ar = audiorotation.build(sjar, sjar + '.tb710fu', os.path.join(out, 'audiorotation'))
    if ar['patched']:
        os.replace(sjar + '.tb710fu', sjar)
        sfw = os.path.dirname(sjar)
        stale = [sjar + '.fsv_meta', sjar + '.prof', sjar + '.prof.fsv_meta']
        for arch in glob.glob(os.path.join(sfw, 'oat', '*')):
            stale += [os.path.join(arch, f'services.{x}{m}') for x in ('odex', 'vdex', 'art') for m in ('', '.fsv_meta')]
        ar['removed'] = sorted(os.path.relpath(f, S.root) for f in stale if os.path.isfile(f))
        for f in stale:
            if os.path.isfile(f):
                os.remove(f)
        changes['system'].append(f'framework/services.jar：屏幕旋转时照联想原厂发 screen_rotation 给音频 HAL（{ar["dex"]}）；'
                                 f'build.prop 加 {audiorotation.PROP}' + ('，去掉旧的 ' + '、'.join(ar['removed']) if ar['removed'] else ''))
    else:
        print(f'  ⚠ 屏幕方向通知补丁跳过（{ar["reason"]}）：倒着横拿时左右声道是反的', flush=True)
        changes['system'].append(f'屏幕方向通知补丁跳过：{ar["reason"]}')
    # Xiaomi Settings knows a stylus only by its Xiaomi vendor / product IDs: give the Lenovo Tab Pen Plus the IDs of
    # the first Xiaomi Smart Pen in system_server's device list, so "Stylus and keyboard" shows it connected (#215)
    print('  system：设置「手写笔与键盘」里显示联想手写笔（apktool 解包 services.jar 的 dex → 补丁 → 重新打包）…', flush=True)
    si = stylusids.build(sjar, sjar + '.tb710fu', os.path.join(out, 'stylusids'))
    if si['patched']:
        os.replace(sjar + '.tb710fu', sjar)
        sfw = os.path.dirname(sjar)
        stale = [sjar + '.fsv_meta', sjar + '.prof', sjar + '.prof.fsv_meta']
        for arch in glob.glob(os.path.join(sfw, 'oat', '*')):
            stale += [os.path.join(arch, f'services.{x}{m}') for x in ('odex', 'vdex', 'art') for m in ('', '.fsv_meta')]
        si['removed'] = sorted(os.path.relpath(f, S.root) for f in stale if os.path.isfile(f))
        for f in stale:
            if os.path.isfile(f):
                os.remove(f)
        changes['system'].append(f'framework/services.jar：联想 Tab Pen Plus（17ef:617f）在 system_server 的输入设备列表里用 Redmi 手写笔的 ID，'
                                 f'「手写笔与键盘」显示已连接（#215，{si["dex"]}）' + ('，去掉旧的 ' + '、'.join(si['removed']) if si['removed'] else ''))
    else:
        print(f'  ⚠ 联想手写笔显示补丁跳过（{si["reason"]}）：「手写笔与键盘」里仍显示没有连接手写笔', flush=True)
        changes['system'].append(f'联想手写笔显示补丁跳过：{si["reason"]}')
    # The Lenovo Tab Pen Pro / Pro 2 have a motor the Lenovo stock system drives over Bluetooth LE GATT while the pen
    # writes; the Xiaomi system does not know it (#247)
    print('  system：联想 Tab Pen Pro 书写震感（apktool 解包 services.jar 的 dex → 补丁 → 重新打包）…', flush=True)
    ph = penhaptic.build(sjar, sjar + '.tb710fu', os.path.join(out, 'penhaptic'))
    if ph['patched']:
        os.replace(sjar + '.tb710fu', sjar)
        sfw = os.path.dirname(sjar)
        stale = [sjar + '.fsv_meta', sjar + '.prof', sjar + '.prof.fsv_meta']
        for arch in glob.glob(os.path.join(sfw, 'oat', '*')):
            stale += [os.path.join(arch, f'services.{x}{m}') for x in ('odex', 'vdex', 'art') for m in ('', '.fsv_meta')]
        ph['removed'] = sorted(os.path.relpath(f, S.root) for f in stale if os.path.isfile(f))
        for f in stale:
            if os.path.isfile(f):
                os.remove(f)
        changes['system'].append(f'framework/services.jar：联想 Tab Pen Pro / Pro 2 连上后照原厂经蓝牙 GATT 打开书写震感，笔靠近屏幕时'
                                 f'发摩擦波形、离开 10 秒停（#247，{ph["dex"]}）' + ('，去掉旧的 ' + '、'.join(ph['removed']) if ph['removed'] else ''))
    else:
        print(f'  ⚠ 联想 Tab Pen Pro 书写震感补丁跳过（{ph["reason"]}）', flush=True)
        changes['system'].append(f'联想 Tab Pen Pro 书写震感补丁跳过：{ph["reason"]}')
    # The Lenovo keyboard exposes neither mute indicator as a Linux LED, but Lenovo's original vendor HAL can set
    # both through /sys/.../soc:lenovo_kb/keyboard_status (type 2 is volume mute, type 3 is microphone mute).
    # AOSP's KeyboardLedController reacts to microphone privacy and stream mute changes; pass both states to the
    # HAL and make the volume-mute receiver / query use the real music stream (#195).
    print('  system：联想键盘麦克风/音量静音指示灯（音频状态 → Lenovo HAL → keyboard_status）…', flush=True)
    led = keyboardled.build(sjar, sjar + '.tb710fu')
    if led['patched']:
        os.replace(sjar + '.tb710fu', sjar)
        sfw = os.path.dirname(sjar)
        stale = [sjar + '.fsv_meta', sjar + '.prof', sjar + '.prof.fsv_meta']
        for arch in glob.glob(os.path.join(sfw, 'oat', '*')):
            stale += [os.path.join(arch, f'services.{x}{m}') for x in ('odex', 'vdex', 'art') for m in ('', '.fsv_meta')]
        led['removed'] = sorted(os.path.relpath(f, S.root) for f in stale if os.path.isfile(f))
        for f in stale:
            if os.path.isfile(f):
                os.remove(f)
        changes['system'].append('framework/services.jar：KeyboardLedController 把麦克风隐私状态和媒体音量静音状态同步到 '
                                 '联想原厂 HAL 的 setKeyboardStatus(3/2, 1/0)，由 keyboard_status 控制麦克风/音量静音灯'
                                 f'（{led["dex"]}，tools/tb/keyboardled.py）#195'
                                 + ('，去掉旧的 ' + '、'.join(led['removed']) if led['removed'] else ''))
    else:
        print(f'  ⚠ 联想键盘麦克风/音量静音灯补丁跳过（{led["reason"]}）：指示灯不会跟随音频状态', flush=True)
        changes['system'].append('联想键盘麦克风/音量静音灯补丁跳过：' + led.get('reason', '未知原因'))
    # "My device" in Settings: the Lenovo specifications instead of the ones Xiaomi's server has for Xiaomi Pad 8 (#192)
    print('  system：设置“我的设备”显示联想的规格（apktool 解包 HTMLViewer 的 dex → 补丁 → 重新打包签名）…', flush=True)
    hv = os.path.join(S.root, devicespecs.REL)
    if not os.path.isfile(hv):
        raise SourceError(f'system 里没有 {devicespecs.REL}：这个小米版本没核对过')
    ds = devicespecs.build(hv, hv + '.tb710fu', os.path.join(out, 'devicespecs'))
    if ds['patched']:
        os.replace(hv + '.tb710fu', hv)           # same path: keeps the official uid/gid/mode/SELinux label
        hv_dir = os.path.dirname(hv)
        rmtree(os.path.join(hv_dir, 'oat'))
        left = leftovers(S, hv_dir, 'HTMLViewer.apk')
        if left:
            raise SourceError(f'{os.path.dirname(devicespecs.REL)} 里多出 {left}：打补丁不该留下别的文件')
        changes['system'].append(f'{devicespecs.REL}：设置“我的设备”的处理器、电池、摄像头、屏幕规格换成联想的（#192，'
                                 f'{", ".join(ds["dex"])}），测试密钥重签，去掉旧的 oat/')
    else:
        print(f'  ⚠ 联想规格补丁跳过（{ds["reason"]}）：设置“我的设备”仍显示小米平板 8 的规格', flush=True)
        changes['system'].append(f'联想规格补丁跳过：{ds["reason"]}')
    edit_lines(os.path.join(sysroot, 'build.prop'), lambda ls: system_prop(ls, debug, ar['patched']))
    changes['system'].append('build.prop: media.settings.xml 注释掉' + ('；调试版 adb' if debug else ''))
    for name in KEYLAYOUTS:
        kl = 'system/usr/keylayout/' + name
        shutil.copyfile(os.path.join(REPO, 'hyperos', 'keylayout', name), os.path.join(S.root, kl))
        S.add(kl, meta['system']['system/usr/keylayout/Generic.kl'], 0o100644)
        changes['system'].append(kl)
    # Lenovo's own keylayout names (KEYBOARD_RESTORE, LENOVO_VOLUME_MUTE, ...) are unknown to this framework and a
    # single bad line makes KeyLayoutMap fall back to Generic.kl silently, so the stock file cannot be copied as is.
    # Take this Xiaomi version's Generic.kl and add the extra keys at the end (#135, #188).
    generic_kl = 'system/usr/keylayout/Generic.kl'
    with open(os.path.join(S.root, generic_kl), 'rb') as f:
        generic = f.read()
    if not generic.endswith(b'\n'):
        generic += b'\n'
    # A second entry for the same usage is a parse error too (KeyLayoutMap: duplicate entry), so add each line only
    # when this version's Generic.kl does not map that usage already.
    extra, added, already = b'', [], []
    for usage, label in EXTRA_KEYS:
        line = f'key usage {usage} {label}'
        if re.search(rb'^\s*key\s+usage\s+0x0*' + usage[3:].encode() + rb'\b', generic, re.M | re.I):
            already.append(usage)
        else:
            extra += line.encode() + b'\n'
            added.append(line)
    for name in KEYBOARD_KL:
        kl = 'system/usr/keylayout/' + name
        if kl in meta['system']:
            raise SystemExit(f'小米 system 里已经有 {kl}，不覆盖；请核对后再改 KEYBOARD_KL（#135）')
        with open(os.path.join(S.root, kl), 'wb') as f:
            f.write(generic + extra)
        S.add(kl, meta['system'][generic_kl], 0o100644)
        detail = ('Generic.kl + ' + '；'.join(added)) if added else 'Generic.kl 原样'
        if already:
            detail += '（已有 usage ' + '、'.join(already) + '）'
        changes['system'].append(kl + '（' + detail + '）')
    if debug:
        rc2 = 'system/etc/init/tb710fu_adb.rc'
        open(os.path.join(S.root, rc2), 'w').write(DEBUG_RC)
        S.add(rc2, meta['system']['system/etc/init/apexd.rc'], 0o100644)
    px = 'system/etc/permissions/privapp-permissions-system-miext.xml'
    move(os.path.join(M, px), os.path.join(S.root, px))
    S.add(px, meta['mi_ext'][px])
    changes['system'].append(px + '（来自 mi_ext）')
    pg = os.path.join(P.root, 'pangu', 'system')
    moved = 0
    for r, dirs, files in os.walk(pg, topdown=True):
        for x in sorted(dirs) + sorted(files):
            src = os.path.join(r, x)
            rel = os.path.relpath(src, pg)
            if finder_file(x) and 'pangu/system/' + rel not in meta['product']:
                continue
            if '/com.tms.' in '/' + rel or rel.startswith('framework/oat') and 'com.tms.' in rel:
                continue                       # Xiaomi NFC payment jars (no NFC here)
            dst_rel = 'system/' + rel
            if os.path.isdir(src) and not os.path.islink(src):
                os.makedirs(os.path.join(S.root, dst_rel), exist_ok=True)
                if dst_rel not in meta['system']:
                    S.add(dst_rel, meta['product']['pangu/system/' + rel])
            else:
                shutil.copy2(src, os.path.join(S.root, dst_rel), follow_symlinks=False)
                S.add(dst_rel, meta['product']['pangu/system/' + rel])
                moved += 1
    rmtree(os.path.join(P.root, 'pangu'))
    changes['system'].append(f'product/pangu/system → system（{moved} 个文件，不含 com.tms.* NFC jar）')

    # product
    mp = os.path.join(M, 'product')
    merged = 0
    for r, dirs, files in os.walk(mp):
        for x in sorted(dirs) + sorted(files):
            src = os.path.join(r, x)
            rel = os.path.relpath(src, mp)
            if finder_file(x) and 'product/' + rel not in meta['mi_ext']:
                continue
            dst = os.path.join(P.root, rel)
            if os.path.isdir(src) and not os.path.islink(src):
                os.makedirs(dst, exist_ok=True)
                if rel not in meta['product']:
                    P.add(rel, meta['mi_ext']['product/' + rel])
            else:
                if os.path.lexists(dst):
                    os.remove(dst)
                shutil.copy2(src, dst, follow_symlinks=False)
                P.add(rel, meta['mi_ext']['product/' + rel])
                merged += 1
    changes['product'].append(f'mi_ext/product 合并进来（{merged} 个文件）')
    pen_skipped, ai_skipped = apply_product_feature_overrides(S, P)
    if pen_skipped:
        changes['product'].append(f'手写笔 MIPP：跳过（{pen_skipped}）')
    else:
        changes['product'].append('手写笔 MIPP：已关闭四项小米蓝牙 MIPP 功能声明')
    if ai_skipped:
        changes['product'].append(f'AI 键特性：跳过（{ai_skipped}）')
    else:
        changes['product'].append(f'AI 键特性：启用 {AI_KEY_FEATURE}')
    if pen_skipped is None or ai_skipped is None:
        written = []
        if pen_skipped is None:
            written.append('四项手写笔配置')
        if ai_skipped is None:
            written.append('AI 键特性')
        changes['system'].append('在原生 SKU 解析器读取的位置写入 ' + '、'.join(written) + ' 覆盖')
    miext_prop = open(os.path.join(M, 'etc', 'build.prop'), encoding='utf-8', errors='surrogateescape').read()
    edit_lines(os.path.join(P.root, 'etc', 'build.prop'),
               lambda ls: product_prop(ls, miext_prop.splitlines(), keep_finddevice, debug))
    changes['product'].append('build.prop：4K 页、去掉 lcd_density、小米平板 8 身份、手写笔、skiagl')
    df = os.path.join(P.root, 'etc', 'device_features', 'yupei.xml')
    if not os.path.isfile(df):
        raise SourceError('product 里没有 etc/device_features/yupei.xml：这个小米版本没核对过')
    face_src = None
    if with_face:
        print('  小米软件人脸解锁（com.miui.face，不走 TEE）…', flush=True)
        try:
            face_src = face.get(face_apk)
        except SourceError as e:
            if face_apk:
                raise
            print(f'  ⚠ {e}：这次不启用人脸解锁（设置里的入口保持隐藏）；网络好了重跑 framework 即可', flush=True)
    if face_src:
        changes['product'].append(f'{FACE_DIR}：小米软件人脸解锁（{add_software_face(P, meta, sysroot, face_src, df)}），'
                                  'device_features/yupei.xml：support_tee_face_unlock=false（#126）')
    else:
        changes['product'].append('device_features/yupei.xml：人脸解锁（' + disable_face_unlock(df) + '，#118）')
    # 144 Hz only with the displayfeature HAL that vendor installs for this same verified Xiaomi version: without it
    # the entry is offered but does nothing (package checks vendor really has the HAL from this package, #97)
    fps144 = info['version'] in DISPLAYFEATURE_VERSIONS
    before, after = patch_device_features(df, fps144)
    changes['product'].append(f'device_features/yupei.xml：fpsList {before} → {after}（'
                              + ('加 144，#97' if fps144 else f'不加 144：displayfeature HAL 只验证过 {"、".join(DISPLAYFEATURE_VERSIONS)}，#97')
                              + '；去掉 90：屏幕 90 Hz 下感应不到笔，联想原厂也只给 60/120/144，#160）')
    for ov in OVERLAYS:
        src = os.path.join(WORK, 'overlay', ov)
        if os.path.exists(src):
            shutil.copyfile(src, os.path.join(P.root, 'overlay', ov))
            P.add('overlay/' + ov, meta['product']['overlay/NcmTetheringResCommon_Sys.apk'], 0o100644)
            changes['product'].append('overlay/' + ov)
        else:
            print(f'  ⚠ 没有 work/overlay/{ov}：USB 网络共享（NCM）在 Mac 上可能用不了（见 hyperos/README.md）')
    # Lenovo keyboard microphone-mute key: AOSP toggles the microphone privacy state only when framework-res says the
    # device supports the toggle; Lenovo's framework-res does, Xiaomi Pad 8's does not (#171, tb/micmute.py)
    print('  麦克风静音键：config_supportsMicToggle overlay…', flush=True)
    mic_notes = micmute.check_others(os.path.join(P.root, 'overlay'), os.path.join(E.root, 'overlay'))
    with open(os.path.join(P.root, micmute.APK), 'wb') as f:
        f.write(micmute.build())
    P.add(micmute.APK, meta['product']['overlay/NcmTetheringResCommon_Sys.apk'], 0o100644)
    changes['product'].append(f'{micmute.APK}：config_supportsMicToggle=true（照联想原厂），键盘麦克风静音键由 AOSP 切换麦克风隐私开关并提示'
                              + ''.join(f'；{n}' for n in mic_notes) + '（#171）')
    # Enabling input_shortcut_support_ai_key also exposes HyperOS's native AI-key settings page. The official
    # SecurityCoreAdd.apk in the yupei image ships placeholder labels ("a", "a1", ...) for that page and its
    # MiuiSecurityCoreOverlay.apk has no string translations; add a zh-CN string overlay of our own (#188).
    print('  AI 键设置页：中文标签 overlay…', flush=True)
    rmtree(os.path.join(out, 'aikeyzh'))
    with open(os.path.join(P.root, aikeyzh.APK), 'wb') as f:
        f.write(aikeyzh.build(os.path.join(out, 'aikeyzh')))
    P.add(aikeyzh.APK, meta['product']['overlay/NcmTetheringResCommon_Sys.apk'], 0o100644)
    changes['product'].append(f'{aikeyzh.APK}：AI 键设置页的 zh-CN 标签（替换官方占位符 a/a1…，#188）')
    print('  设置里的 AI 键入口标签 overlay…', flush=True)
    rmtree(os.path.join(out, 'aikeyzh-settings'))
    with open(os.path.join(P.root, aikeyzh.SETTINGS_APK), 'wb') as f:
        f.write(aikeyzh.build_settings(os.path.join(out, 'aikeyzh-settings')))
    P.add(aikeyzh.SETTINGS_APK, meta['product']['overlay/NcmTetheringResCommon_Sys.apk'], 0o100644)
    changes['product'].append(f'{aikeyzh.SETTINGS_APK}：设置应用的 AI 键入口标签（替换官方占位符 a，#188）')
    # The page then draws a Xiaomi pen with two key labels; the Lenovo pen has one key: one label, one point (#215)
    if si['patched']:
        print('  「手写笔与键盘」页：联想笔只画一个按键（overlay）…', flush=True)
        sca = os.path.join(P.root, 'app', 'SecurityCoreAdd', 'SecurityCoreAdd.apk')
        try:
            if not os.path.isfile(sca):
                raise stylusids.Skip('product 里没有 app/SecurityCoreAdd/SecurityCoreAdd.apk')
            data, si['overlay'] = stylusids.build_overlay(sca, os.path.join(out, 'stylusonekey'))
            with open(os.path.join(P.root, stylusids.OVERLAY_APK), 'wb') as f:
                f.write(data)
            P.add(stylusids.OVERLAY_APK, meta['product']['overlay/NcmTetheringResCommon_Sys.apk'], 0o100644)
            changes['product'].append(f'{stylusids.OVERLAY_APK}：「手写笔与键盘」页的笔图只标一个“按键”'
                                      f'（第二个点挪到第一个点：{si["overlay"]["second_x_ratio"]}，#215）')
        except stylusids.Skip as e:
            si['overlay'] = {'skipped': str(e)}
            print(f'  ⚠ 手写笔单键 overlay 跳过（{e}）：页面上的笔图仍标两个按键', flush=True)
            changes['product'].append(f'手写笔单键 overlay 跳过：{e}')
    cam_dir = os.path.join(P.root, 'priv-app', 'MiuiCamera')
    cam = os.path.join(cam_dir, 'MiuiCamera.apk')
    if not os.path.isfile(cam):
        raise SourceError('product 里没有 priv-app/MiuiCamera/MiuiCamera.apk：这个小米版本没核对过')
    print('  小米相机修复（apktool 解包 → 补角色表、微距入口、去 persist 自检 → 重新打包签名）…', flush=True)
    patched = cam + '.tb710fu'
    where = miuicamera.build(cam, patched, os.path.join(out, 'miuicamera'))
    os.replace(patched, cam)                      # same path: keeps the official uid/gid/mode/SELinux label
    shutil.rmtree(os.path.join(cam_dir, 'oat'), ignore_errors=True)
    left = leftovers(P, cam_dir, 'MiuiCamera.apk')
    if left:
        raise SourceError(f'priv-app/MiuiCamera 里多出 {left}：打补丁不该留下别的文件')
    changes['product'].append(f'priv-app/MiuiCamera：前摄角色表（{where["role_table"]}）、persist 自检'
                              f'（{where["lut_check"]}），测试密钥重签，去掉旧的 oat/')
    still_status = '已应用' if where['lenovo_stills'] else '跳过（主 dex 未验证，见 #88）'
    changes['product'].append(f'priv-app/MiuiCamera：全尺寸拍照和单摄人像修复{still_status}')
    macro_status = (f'已应用（角色 22 → 无角色的后置摄像头，{where["macro_feature"]} 打开微距开关）'
                    if where['macro_feature'] else '跳过（主 dex 未验证）')
    changes['product'].append(f'priv-app/MiuiCamera：后置微距入口{macro_status}（#169）')
    beauty_status = ('已应用（美颜版本缺失回退现代分支、旧类型映射、未知类型跳过）'
                     if where['beauty_crash'] else '跳过（主 dex 未验证）')
    changes['product'].append(f'priv-app/MiuiCamera：美颜 / 人像美颜面板闪退修复{beauty_status}（#213）')
    # The system updater downloads and installs Xiaomi Pad 8 (yupei) OTAs: SM8750 firmware and vendor, never meant
    # for this tablet. Upgrades go through this project (flash --stage upgrade) instead (#49).
    upd = os.path.join(P.root, 'app', 'Updater')
    if not os.path.isfile(os.path.join(upd, 'Updater.apk')):
        raise SourceError('product 里没有 app/Updater/Updater.apk：这个小米版本没核对过，系统更新的位置变了')
    rmtree(upd)
    changes['product'].append('去掉 app/Updater（系统自带更新：会下载小米平板 8 的整包，#49）')
    # Optional trimming and a replacement browser; both are off by default.
    trimmed = debloat.apply(P, trim, rmtree) if trim else {}
    for g, r in trimmed.items():
        if r['removed']:
            changes['product'].append(f'精简 {g}：去掉 ' + '、'.join(r['removed']))
        if r['missing']:
            changes['product'].append(f'精简 {g}：这个小米版本没有 ' + '、'.join(r['missing']) + '（跳过）')
    edge = debloat.add_edge(P, meta, edge_apk, rmtree) if edge_apk else None
    if edge:
        changes['product'].append(f'{debloat.EDGE_DIR}：Microsoft Edge {edge["version"]}（签名 {edge["signer_sha256"][:16]}…，'
                                  f'第一次开机装成普通应用，可卸载、可在应用商店更新）'
                                  + ('；去掉小米浏览器 ' + debloat.BROWSER_DIR if edge['browser_removed'] else ''))
    chrome = debloat.add_chrome(P, meta, chrome_apk, rmtree) if chrome_apk else None
    if chrome:
        if chrome['directory'] != chrome_input['directory'] or 'chrome_preinstall' not in ms:
            raise SourceError('Chrome 组件与预装补丁目录不一致，停止构建')
        chrome['preinstall'] = ms['chrome_preinstall']
        changes['product'].append(f'{chrome["directory"]}：Google Chrome {chrome["version"]}（签名 {chrome["signer_sha256"][:16]}…，'
                                  f'第一次开机装成普通应用，可卸载）'
                                  + ('；去掉小米浏览器 ' + debloat.BROWSER_DIR if chrome['browser_removed'] else ''))
    if not keep_finddevice:
        shutil.rmtree(os.path.join(P.root, 'priv-app', 'MIUIFindDeviceCN'), ignore_errors=True)
        changes['product'].append('去掉 priv-app/MIUIFindDeviceCN（开机向导用）')
    if debug:
        ak = os.path.join(P.root, 'etc', 'security', 'adb_keys')
        pub = os.path.expanduser('~/.android/adbkey.pub')
        if os.path.exists(pub):
            os.makedirs(os.path.dirname(ak), exist_ok=True)
            open(ak, 'a').write(open(pub).read())
            P.add('etc/security/adb_keys', meta['product']['etc/build.prop'], 0o100644)
            changes['product'].append('etc/security/adb_keys（本机 adb 公钥）')

    # images
    res = {'xiaomi': xiaomi_dir, 'version': info['version'], 'find_device': keep_finddevice, 'debug': debug,
           'debloat': trimmed, 'edge': edge, 'chrome': chrome,
           'changes': changes, 'fps144': bool(fps144), 'face_unlock': bool(face_src), 'miuicamera': where, 'miuiservices': ms, 'miuiinput': mi, 'penrate': pr, 'audiorotation': ar, 'stylusids': si, 'penhaptic': ph, 'keyboardled': led, 'devicespecs': ds,
           'aikeyzh': {'apk': aikeyzh.APK, 'target': aikeyzh.TARGET, 'strings': len(aikeyzh.LABELS),
                       'settings_apk': aikeyzh.SETTINGS_APK, 'settings_target': aikeyzh.SETTINGS_TARGET,
                       'settings_strings': len(aikeyzh.SETTINGS_LABELS)},
           'images': {}}
    for st in (S, P) + ((E,) if e_changed else ()):
        print(f'  打包 {st.name}（EROFS lz4hc）…', flush=True)
        t0 = time.time()
        n = st.mkfs(os.path.join(out, f'{st.name}.img'))
        print(f'    {n} 个条目，{time.time() - t0:.0f} 秒；没有元数据、按父目录默认的 {len(st.defaulted)} 个', flush=True)
        res.setdefault('defaulted', {})[st.name] = st.defaulted[:50]
        if st.skipped:
            print(f'    没打包 {len(st.skipped)} 个 macOS 访达元数据文件（{", ".join(st.skipped[:3])}…）', flush=True)
    rmtree(M)
    if not e_changed:
        shutil.copyfile(img['system_ext'], os.path.join(out, 'system_ext.img'))
    for n in ('system', 'system_ext', 'product'):
        p = os.path.join(out, f'{n}.img')
        with open(p, 'rb') as f:
            fs, _ = layout.fs_type(f.read(4096))
        res['images'][n] = {'bytes': os.path.getsize(p), 'sha256': file_sha256(p), 'fs': fs}
    res['created'] = time.strftime('%Y-%m-%dT%H:%M:%S%z')
    with open(os.path.join(out, 'framework.json'), 'w') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    return out, res


def report(out, res):
    print('\n==== 框架侧 ====')
    for n, i in res['images'].items():
        print(f'{n:11} {i["fs"]:5} {i["bytes"] / 2**30:6.2f} GiB  sha256 {i["sha256"][:16]}…')
    for part, cs in res['changes'].items():
        for c in cs:
            print(f'{part:8} {c}')
    for part, d in res.get('defaulted', {}).items():
        if d:
            print(f'⚠ {part}：{len(d)} 个条目没有元数据，按父目录默认，例如 {d[:3]}')
    print(f'\n✅ {out}')
    return True
