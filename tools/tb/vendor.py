"""vendor: the vendor side of the new super, from Lenovo's stock images (see docs/porting.md).

  vendor       Lenovo stock + an erofs entry next to every ext4 logical partition in
               /etc/fstab.qcom (the Xiaomi system, system_ext and product are EROFS); avb= flags are kept.
               Matching Lenovo configurations also get the pen action (#87), the yupei refresh switch (#97)
               an empty IMTService for Find Device (#89, tools/mtdstub/) and an ITouchFeature that passes
               Xiaomi's double tap to wake switch to the Lenovo touch driver (#119, tools/touchstub/);
               the backlight-to-nits map from the Lenovo product as a static overlay, which the Xiaomi automatic
               brightness ramp needs (#134, tb/brightness.py; Java, apktool, zipalign, apksigner).
  odm, vendor_dlkm, system_dlkm   Lenovo stock, unchanged

Output: work/build/vendor/<Lenovo source>/<name>.img, plain filesystems with the AVB footer and hashtree removed
(the build signs them again with the device's rollback indexes), plus vendor.json (sources, changes, sha256).

The vendor is edited in place with e2fsprogs (no root): the ext4 image is grown, its deduplicated blocks are
unshared (`e2fsck -E unshare_blocks`, Android builds use the shared_blocks feature, which e2fsprogs cannot write),
the file is replaced keeping mode, owner and SELinux label, and the image is shrunk back to its minimum.
Every other file keeps its content and metadata.
"""
import glob, hashlib, json, os, re, shutil, struct, subprocess, tempfile, time

from . import avb, brightness, layout, lenovo
from .backup import file_sha256
from .sources import WORK, SourceError

LOGICAL = ('system', 'system_ext', 'product', 'vendor', 'vendor_dlkm', 'system_dlkm', 'odm')
FSTAB = '/etc/fstab.qcom'
FPS_SWITCH = b'ro.vendor.fps.switch.default'
DISPLAY_PROP = b'u:object_r:vendor_display_prop:s0'
PROPERTY_CONTEXTS = '/etc/selinux/vendor_property_contexts'
BT_INIT = '/etc/init/android.hardware.bluetooth@1.1-service-qti.rc'
# The four Xiaomi MIPP feature keys (#87): framework turns them off in device_features.xml; a Bluetooth init
# script that already sets any of them is left alone.
PEN_FEATURES = (
    'persist.vendor.bluetooth.mipp.supported',
    'persist.vendor.bluetooth.mipp.pen.supported',
    'persist.vendor.bluetooth.n83.mipp.pen.supported',
    'persist.vendor.bluetooth.p81c.mipp.pen.supported',
)
# The donor stack compares this string property with ro.product.device.
# 0 differs from both yupei and the stack's fallback device name, false.
PEN_INIT = b'''
on boot && property:ro.product.vendor.device=TB710FU && property:ro.product.device=yupei
    setprop persist.vendor.bluetooth.mipp.supported 0
'''

PASS = ('odm', 'vendor_dlkm', 'system_dlkm')

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEPOLICY = '/etc/selinux/vendor_sepolicy.cil'
PLAT_PUB = '/etc/selinux/plat_pub_versioned.cil'
SEPOLICY_VERS = '/etc/selinux/plat_sepolicy_vers.txt'
FILE_CONTEXTS = '/etc/selinux/vendor_file_contexts'
SERVICE_CONTEXTS = '/etc/selinux/vendor_service_contexts'


def stub_cil(domain, title, clients, extra=''):
    """A vendor HAL domain like Lenovo's own (hal_lenovodisplay_default), reduced to what a small AIDL service
    needs: started by init, registers with servicemanager, called by `clients`. {v} is the vendor policy
    version (34.0 -> 34_0)."""
    lines = [f'; {title}']
    for t in (domain, domain + '_exec', domain + '_service'):
        lines += [f'(type {t})', f'(roletype object_r {t})']
    lines += [f'(typeattributeset domain ({domain}))', f'(typeattributeset halserverdomain ({domain}))',
              f'(typeattributeset file_type ({domain}_exec))', f'(typeattributeset exec_type ({domain}_exec))',
              f'(typeattributeset vendor_file_type ({domain}_exec))',
              f'(typeattributeset service_manager_type ({domain}_service))',
              f'(typeattributeset hal_service_type ({domain}_service))',
              f'(typeattributeset protected_service ({domain}_service))',
              f'(allow init_{{v}} {domain}_exec (file (read getattr map execute open)))',
              f'(allow init_{{v}} {domain} (process (transition)))',
              f'(allow {domain} {domain}_exec (file (read getattr map execute open entrypoint)))',
              f'(dontaudit init_{{v}} {domain} (process (noatsecure)))',
              f'(allow init_{{v}} {domain} (process (siginh rlimitinh)))',
              f'(typetransition init_{{v}} {domain}_exec process {domain})',
              f'(allow {domain} servicemanager_{{v}} (binder (call transfer)))',
              f'(allow servicemanager_{{v}} {domain} (binder (transfer)))',
              f'(allow {domain} servicemanager_{{v}} (fd (use)))',
              f'(allow servicemanager_{{v}} {domain} (dir (search)))',
              f'(allow servicemanager_{{v}} {domain} (file (read open)))',
              f'(allow servicemanager_{{v}} {domain} (process (getattr)))',
              f'(allow {domain} {domain}_service (service_manager (add find)))']
    lines += [f'(allow {c}_{{v}} {domain}_service (service_manager (find)))' for c in clients]
    lines += [f'(allow {c}_{{v}} {domain} (binder (call transfer)))' for c in clients]
    lines += [f'(allow {domain} {c}_{{v}} (binder (transfer)))' for c in clients]
    return '\n'.join(lines) + '\n' + extra


def stub_vintf(package, interface):
    return ('<manifest version="1.0" type="device">\n'
            '    <hal format="aidl">\n'
            f'        <name>{package}</name>\n'
            '        <version>1</version>\n'
            '        <interface>\n'
            f'            <name>{interface}</name>\n'
            '            <instance>default</instance>\n'
            '        </interface>\n'
            '    </hal>\n'
            '</manifest>\n').encode()


# Small vendor AIDL services built from tools/<name>/ (checked-in binary + sha256, never built here).
# Each entry: name, instance, files, contexts, the platform types its rules use, the SELinux text and the
# vendor properties it needs (key, value, property type, kind for vendor_property_contexts).
#
# mtdstub (#89): an empty IMTService, so Find Device stops waiting forever for Xiaomi's TEE service.
MTD = {
    'name': 'mtdstub',
    'instance': 'vendor.xiaomi.hardware.aidl.mtdservice.IMTService/default',
    'bin': '/bin/hw/vendor.xiaomi.hardware.aidl.mtdservice-stub',
    'rc': '/etc/init/vendor.xiaomi.hardware.aidl.mtdservice-stub.rc',
    'rc_text': (b'# Empty IMTService for Find Device (TB710FU, tb710fu-hyperos #89)\n'
                b'service vendor.mtdservice-stub /vendor/bin/hw/vendor.xiaomi.hardware.aidl.mtdservice-stub\n'
                b'    class hal\n'
                b'    user nobody\n'
                b'    group nobody\n'),
    'vintf': '/etc/vintf/manifest/vendor.xiaomi.hardware.aidl.mtdservice-stub.xml',
    'vintf_text': stub_vintf('vendor.xiaomi.hardware.aidl.mtdservice', 'IMTService'),
    'file_context': (r'/(vendor|system/vendor)/bin/hw/vendor\.xiaomi\.hardware\.aidl\.mtdservice-stub'
                     '    u:object_r:tb_mtdstub_exec:s0'),
    'domain': 'tb_mtdstub',
    'platform': ('init', 'servicemanager', 'platform_app', 'system_app', 'system_server'),
    'cil': stub_cil('tb_mtdstub', 'Empty IMTService for Find Device (TB710FU, tb710fu-hyperos #89)',
                    ('platform_app', 'system_app', 'system_server')),
    'props': (),
}
# touchstub (#119): ITouchFeature for Xiaomi's "double tap to wake" switch, written to the Lenovo touch
# driver's /proc/gesture_control. The node is root-owned (init may not chown /proc files), so the service runs
# as root in its own domain, allowed to write proc files only. ro.vendor.touchfeature.type bit 0 tells the
# framework (TouchWakeUpFeatureManager) the HAL supports double tap; it is labelled with the QTI public vendor
# property type, which system_server and the Settings app can read.
TOUCH = {
    'name': 'touchstub',
    'instance': 'vendor.xiaomi.hw.touchfeature.ITouchFeature/default',
    'bin': '/bin/hw/vendor.xiaomi.hw.touchfeature-stub',
    'rc': '/etc/init/vendor.xiaomi.hw.touchfeature-stub.rc',
    'rc_text': (b'# ITouchFeature double tap to wake -> /proc/gesture_control (TB710FU, tb710fu-hyperos #119)\n'
                b'service vendor.touchfeature-stub /vendor/bin/hw/vendor.xiaomi.hw.touchfeature-stub\n'
                b'    class hal\n'
                b'    user root\n'
                b'    group system\n'),
    'vintf': '/etc/vintf/manifest/vendor.xiaomi.hw.touchfeature-stub.xml',
    'vintf_text': stub_vintf('vendor.xiaomi.hw.touchfeature', 'ITouchFeature'),
    'file_context': (r'/(vendor|system/vendor)/bin/hw/vendor\.xiaomi\.hw\.touchfeature-stub'
                     '    u:object_r:tb_touchstub_exec:s0'),
    'domain': 'tb_touchstub',
    'platform': ('init', 'servicemanager', 'platform_app', 'system_app', 'system_server', 'proc'),
    'cil': stub_cil('tb_touchstub', 'ITouchFeature double tap to wake (TB710FU, tb710fu-hyperos #119)',
                    ('platform_app', 'system_app', 'system_server'),
                    '(allow tb_touchstub proc_{v} (file (read write open getattr)))\n'),
    'props': ((b'ro.vendor.touchfeature.type', b'1', b'vendor_public_vendor_default_prop', b'int'),),
}
STUBS = (MTD, TOUCH)


# ---------------------------------------------------------------- fstab

def fstab_add_erofs(text):
    """Add an erofs line after every ext4 line of a logical partition (same fs_mgr flags). Idempotent."""
    out, added = [], []
    lines = text.splitlines()
    have = {(l.split()[1], l.split()[2]) for l in lines if l.strip() and not l.lstrip().startswith('#')
            and len(l.split()) >= 5}
    for l in lines:
        out.append(l)
        f = l.split()
        if (len(f) >= 5 and not l.lstrip().startswith('#') and f[2] == 'ext4' and f[0] in LOGICAL
                and 'logical' in f[4].split(',') and (f[1], 'erofs') not in have):
            # same column layout as the ext4 line: replace the type and the mount options
            m = re.match(r'(\s*\S+\s+\S+\s+)ext4(\s+)(\S+)(\s+)(.*)', l)
            out.append(f'{m.group(1)}erofs{m.group(2)[:-1] or " "}{"ro".ljust(len(m.group(3)))}{m.group(4)}{m.group(5)}')
            added.append(f[0])
    return '\n'.join(out) + ('\n' if text.endswith('\n') else ''), added


# ---------------------------------------------------------------- e2fsprogs

def e2tool(name):
    for d in ('', '/opt/homebrew/opt/e2fsprogs/sbin', '/usr/local/opt/e2fsprogs/sbin', '/sbin', '/usr/sbin'):
        p = os.path.join(d, name) if d else shutil.which(name)
        if p and os.access(p, os.X_OK):
            return p
    raise SourceError(f'找不到 {name}：要 e2fsprogs（macOS: brew install e2fsprogs；Linux: apt install e2fsprogs）')


# e2fsprogs writes the current time into the superblock and new inodes; a fixed time keeps builds reproducible
E2FS_ENV = dict(os.environ, LC_ALL='C', E2FSPROGS_FAKE_TIME='1230768000', E2FSCK_TIME='1230768000')


def run(*cmd, ok=(0,)):
    p = subprocess.run(cmd, capture_output=True, text=True, errors='replace', env=E2FS_ENV)
    if p.returncode not in ok:
        raise SourceError(f'{os.path.basename(cmd[0])} 失败（{p.returncode}）：{(p.stdout + p.stderr).strip()[-600:]}')
    return p.stdout + p.stderr


def debugfs(img, *cmds, write=False, missing_ok=None):
    with tempfile.NamedTemporaryFile('w', suffix='.cmd', delete=False) as f:
        f.write('\n'.join(cmds) + '\n')
    try:
        out = run(e2tool('debugfs'), *(['-w'] if write else []), '-f', f.name, img)
    finally:
        os.remove(f.name)
    bad = [l for l in out.splitlines() if re.search(r'(?i)error|not found|could not|invalid|failed', l)]
    if missing_ok and [line.strip() for line in bad] == [f'{missing_ok}: File not found by ext2_lookup']:
        return None
    if bad:
        raise SourceError('debugfs: ' + '; '.join(bad[:5]))
    return out


def fsck_clean(img):
    """e2fsck -fn exits 0 only when the filesystem is clean."""
    return subprocess.run([e2tool('e2fsck'), '-fn', img], capture_output=True, env=E2FS_ENV).returncode == 0


def strip_footer(src, dest):
    """Copy the filesystem part of a partition image (drops hashtree, FEC and AVB footer)."""
    with open(src, 'rb') as f:
        f.seek(-avb.FOOTER_SIZE, 2)
        info = avb.footer_info(f.read(avb.FOOTER_SIZE))
        size = info['original_size'] if info else os.path.getsize(src)
        f.seek(0)
        with open(dest, 'wb') as o:
            left = size
            while left:
                b = f.read(min(left, 1 << 22))
                if not b:
                    raise SourceError(f'{src}: 比 footer 记录的大小短')
                o.write(b)
                left -= len(b)
    return bool(info)


def replace_file(img, path, data):
    """Replace a file inside an ext4 image, keeping mode, owner and security.selinux."""
    st = debugfs(img, f'stat {path}')
    mode = int(re.search(r'Mode:\s+0?([0-7]+)', st).group(1), 8)
    uid = int(re.search(r'User:\s+(\d+)', st).group(1))
    gid = int(re.search(r'Group:\s+(\d+)', st).group(1))
    with tempfile.TemporaryDirectory() as t:
        ea = os.path.join(t, 'ea')
        debugfs(img, f'ea_get -f {ea} {path} security.selinux')
        selinux = open(ea, 'rb').read()
        new = os.path.join(t, 'new')
        open(new, 'wb').write(data)
        debugfs(img, f'rm {path}', f'write {new} {path}', f'sif {path} mode 0{0o100000 | mode:o}',
                f'sif {path} uid {uid}', f'sif {path} gid {gid}', f'ea_set -f {ea} {path} security.selinux',
                write=True)
    st2 = debugfs(img, f'stat {path}')
    with tempfile.TemporaryDirectory() as t:
        ea2 = os.path.join(t, 'ea')
        debugfs(img, f'ea_get -f {ea2} {path} security.selinux')
        label = open(ea2, 'rb').read()
    got = (int(re.search(r'Mode:\s+0?([0-7]+)', st2).group(1), 8), int(re.search(r'User:\s+(\d+)', st2).group(1)),
           int(re.search(r'Group:\s+(\d+)', st2).group(1)), label)
    if got != (mode, uid, gid, selinux):
        raise SourceError(f'{path}: 替换后元数据不对 {got}')


def apply_pen_init(img):
    info = debugfs(img, f'stat {BT_INIT}', missing_ok=BT_INIT)
    if info is None:
        return f'跳过：没有 {BT_INIT}'
    inode_type = re.search(r'(?m)^Inode:\s+\d+\s+Type:\s+(\S+)', info)
    if not inode_type:
        raise SourceError(f'debugfs 无法读取 {BT_INIT} 的 inode 类型')
    if inode_type.group(1) != 'regular':
        return f'跳过：{BT_INIT} 不是普通文件'
    with tempfile.TemporaryDirectory() as tmp:
        rc = os.path.join(tmp, 'bluetooth.rc')
        debugfs(img, f'dump {BT_INIT} {rc}')
        with open(rc, 'rb') as source:
            original = source.read()
    services = [line.split(b'#', 1)[0].split() for line in original.splitlines()]
    target = [fields for fields in services if fields[:2] == [b'service', b'vendor.bluetooth-1-1-qti']]
    if len(target) != 1:
        return f'跳过：蓝牙服务段匹配到 {len(target)} 项'
    if len(target[0]) < 3 or not target[0][2].startswith(b'/'):
        return '跳过：蓝牙服务缺少预期的可执行文件路径'
    if any(name.encode() in original for name in PEN_FEATURES):
        return '跳过：蓝牙 rc 已含 MIPP 配置，保留原文件'
    replace_file(img, BT_INIT, original.rstrip(b'\n') + b'\n' + PEN_INIT)
    return f'已应用：{BT_INIT}'


def apply_refresh_switch(img):
    """Restore yupei's switch and label it with Lenovo's readable display property type (#97)."""
    files = {}
    with tempfile.TemporaryDirectory() as tmp:
        for path in ('/build.prop', PROPERTY_CONTEXTS):
            info = debugfs(img, f'stat {path}', missing_ok=path)
            if info is None:
                return f'跳过：没有 {path}'
            inode = re.search(r'(?m)^Inode:\s+\d+\s+Type:\s+(\S+)', info)
            if not inode:
                raise SourceError(f'debugfs 无法读取 {path} 的 inode 类型')
            if inode.group(1) != 'regular':
                return f'跳过：{path} 不是普通文件'
            local = os.path.join(tmp, os.path.basename(path))
            debugfs(img, f'dump {path} {local}')
            with open(local, 'rb') as source:
                files[path] = source.read()

    props = [line.partition(b'=') for line in files['/build.prop'].splitlines()]
    device = [v.strip() for k, _, v in props if k.strip() == b'ro.product.vendor.device']
    if device != [b'TB710FU']:
        return '跳过：vendor 机型不匹配或不唯一'
    values = [v.strip() for k, _, v in props if k.strip() == FPS_SWITCH]
    if values and values != [b'true']:
        return '跳过：刷新率开关已有其他值或重复定义'

    rules = [line.split() for line in files[PROPERTY_CONTEXTS].splitlines() if line.strip()]
    anchors = [r[1:] for r in rules if r[0] == b'ro.vendor.display.']
    if len(anchors) != 1 or anchors[0] not in ([DISPLAY_PROP], [DISPLAY_PROP, b'prefix'],
                                               [DISPLAY_PROP, b'prefix', b'string']):
        return '跳过：未找到唯一的联想显示属性前缀映射'
    exact_rule = [FPS_SWITCH, DISPLAY_PROP, b'exact', b'bool']
    existing = [r for r in rules if r[0] == FPS_SWITCH]
    if existing and existing != [exact_rule]:
        return '跳过：刷新率开关已有其他属性映射或重复定义'
    for rule in rules:
        name = rule[0]
        if (name not in (b'ro.vendor.', FPS_SWITCH) and name.startswith(b'ro.vendor.') and
                FPS_SWITCH.startswith(name) and rule[2:3] != [b'exact']):
            return '跳过：已有更具体的 vendor 属性前缀覆盖刷新率开关'

    # Validate both halves before changing either file. A failed write aborts the temporary image build.
    additions = []
    if not values:
        additions.append(('/build.prop', FPS_SWITCH + b'=true'))
    if not existing:
        additions.append((PROPERTY_CONTEXTS, b' '.join(exact_rule)))
    for path, line in additions:
        original = files[path]
        newline = b'' if original.endswith(b'\n') else b'\n'
        replace_file(img, path, original + newline + line + b'\n')
    if not additions:
        return '已存在：属性值和标签均匹配'
    return '已应用：' + '、'.join(path for path, _ in additions)


def read_regular(img, path):
    """Content of a regular file in the image, None when it does not exist."""
    info = debugfs(img, f'stat {path}', missing_ok=path)
    if info is None:
        return None
    inode = re.search(r'(?m)^Inode:\s+\d+\s+Type:\s+(\S+)', info)
    if not inode:
        raise SourceError(f'debugfs 无法读取 {path} 的 inode 类型')
    if inode.group(1) != 'regular':
        raise SourceError(f'{path} 不是普通文件')
    with tempfile.TemporaryDirectory() as tmp:
        local = os.path.join(tmp, 'f')
        debugfs(img, f'dump {path} {local}')
        with open(local, 'rb') as f:
            return f.read()


def add_file(img, path, data, mode, uid, gid, label):
    """Create a new file inside an ext4 image with the given mode, owner and SELinux label."""
    with tempfile.TemporaryDirectory() as t:
        new, ea = os.path.join(t, 'new'), os.path.join(t, 'ea')
        with open(new, 'wb') as f:
            f.write(data)
        with open(ea, 'wb') as f:
            f.write(label.encode() + b'\0')
        debugfs(img, f'write {new} {path}', f'sif {path} mode 0{0o100000 | mode:o}', f'sif {path} uid {uid}',
                f'sif {path} gid {gid}', f'ea_set -f {ea} {path} security.selinux', write=True)
        st = debugfs(img, f'stat {path}')
        ea2 = os.path.join(t, 'ea2')
        debugfs(img, f'ea_get -f {ea2} {path} security.selinux')
        with open(ea2, 'rb') as f:
            got_label = f.read()
    got = (int(re.search(r'Mode:\s+0?([0-7]+)', st).group(1), 8), int(re.search(r'User:\s+(\d+)', st).group(1)),
           int(re.search(r'Group:\s+(\d+)', st).group(1)), got_label.rstrip(b'\0'))
    if got != (mode, uid, gid, label.encode()) or read_regular(img, path) != data:
        raise SourceError(f'{path}: 新建文件不对 {got[:3]}')


def stub_binary(stub):
    """The checked-in stub and its pinned sha256 (tools/<name>/<name>.sha256)."""
    path = os.path.join(TOOLS, stub['name'], stub['name'])
    with open(path + '.sha256') as f:
        want = f.read().split()[0]
    with open(path, 'rb') as f:
        data = f.read()
    if hashlib.sha256(data).hexdigest() != want:
        raise SourceError(f'{path} 的 sha256 和 {stub["name"]}.sha256 不一致')
    return data, want


def apply_stub(img, stub):
    """Add one small vendor AIDL service (see STUBS). Every check runs before the first change; a vendor that
    already has the service, its files, types or properties is left alone with the reason."""
    files = {}
    for path in ('/build.prop', SEPOLICY, PLAT_PUB, SEPOLICY_VERS, FILE_CONTEXTS, SERVICE_CONTEXTS,
                 PROPERTY_CONTEXTS):
        files[path] = read_regular(img, path)
        if files[path] is None:
            return f'跳过：没有 {path}'
    props = [line.partition(b'=') for line in files['/build.prop'].splitlines()]
    if [v.strip() for k, _, v in props if k.strip() == b'ro.product.vendor.device'] != [b'TB710FU']:
        return '跳过：vendor 机型不匹配或不唯一'
    if stub['instance'].encode() in files[SERVICE_CONTEXTS]:
        return f'跳过：vendor 已经有 {stub["instance"]} 的服务上下文'
    for path in (stub['bin'], stub['rc'], stub['vintf']):
        if debugfs(img, f'stat {path}', missing_ok=path) is not None:
            return f'跳过：已有 {path}'
    domain = stub['domain']
    names = set(re.findall(rb'\((?:type|typeattribute) (\S+)\)', files[SEPOLICY]))
    if names & {t.encode() for t in (domain, domain + '_exec', domain + '_service')}:
        return '跳过：vendor 策略里已有同名类型'
    vers = files[SEPOLICY_VERS].strip().decode()
    if not re.fullmatch(r'\d+\.\d+|\d{6}', vers):
        return f'跳过：看不懂策略版本 {vers!r}'
    v = vers.replace('.', '_')
    declared = set(re.findall(rb'\(typeattribute (\S+)\)', files[PLAT_PUB]))
    missing = [f'{t}_{v}' for t in stub['platform'] if f'{t}_{v}'.encode() not in declared]
    if missing:
        return '跳过：平台策略里没有 ' + '、'.join(missing)
    rules = [line.split() for line in files[PROPERTY_CONTEXTS].splitlines()
             if line.strip() and not line.lstrip().startswith(b'#')]
    for key, _, ptype, _ in stub['props']:
        if any(k.strip() == key for k, _, _ in props):
            return f'跳过：vendor build.prop 已经有 {key.decode()}'
        if ptype not in names:
            return f'跳过：vendor 策略里没有属性类型 {ptype.decode()}'
        for rule in rules:
            # an exact rule for this key, or a more specific prefix than ro.vendor. that would win over ours
            if rule[0] == key or (key.startswith(rule[0]) and rule[0] != b'ro.vendor.' and rule[2:3] != [b'exact']):
                return f'跳过：{key.decode()} 已有属性映射 {rule[0].decode()}'

    data, sha = stub_binary(stub)
    add_file(img, stub['bin'], data, 0o755, 0, 2000, f'u:object_r:{domain}_exec:s0')
    add_file(img, stub['rc'], stub['rc_text'], 0o644, 0, 0, 'u:object_r:vendor_configs_file:s0')
    add_file(img, stub['vintf'], stub['vintf_text'], 0o644, 0, 0, 'u:object_r:vendor_configs_file:s0')
    adds = [(FILE_CONTEXTS, stub['file_context'].encode()),
            (SERVICE_CONTEXTS, f'{stub["instance"]}    u:object_r:{domain}_service:s0'.encode()),
            (SEPOLICY, stub['cil'].replace('{v}', v).encode())]
    for key, value, ptype, kind in stub['props']:
        adds += [('/build.prop', key + b'=' + value), (PROPERTY_CONTEXTS, b' '.join((key, b'u:object_r:' + ptype + b':s0', b'exact', kind)))]
    for path, add in adds:
        original = read_regular(img, path)
        newline = b'' if original.endswith(b'\n') else b'\n'
        replace_file(img, path, original + newline + add + (b'' if add.endswith(b'\n') else b'\n'))
    extra = ''.join('、' + k.decode() + '=' + val.decode() for k, val, _, _ in stub['props'])
    return f'已应用：{stub["bin"]}（sha256 {sha[:16]}…）、rc、VINTF、SELinux（策略版本 {vers}）{extra}'


def _crc32c_table():
    t = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = (c >> 1) ^ 0x82F63B78 if c & 1 else c >> 1
        t.append(c)
    return t


_CRC32C = _crc32c_table()


def crc32c(data, crc=0xFFFFFFFF):
    """Raw CRC32C (Castagnoli) without the final inversion, as ext4's metadata checksums use it."""
    for b in data:
        crc = _CRC32C[(crc ^ b) & 0xFF] ^ (crc >> 8)
    return crc


def normalize_ext4(img):
    """Make an edited ext4 image the same on every platform (#106). In the primary and every backup copy:
      - s_kbytes_written ("Lifetime writes") = 0: e2fsprogs adds its own I/O count on close, which differs between
        macOS and Cygwin;
      - the group descriptor table is zeroed after the last group: resize2fs -M leaves the descriptors of the groups
        it removed there, and their contents depend on block placement while the image was larger.
    Nothing reads either. Returns the number of superblock / descriptor copies changed."""
    with open(img, 'r+b') as f:
        f.seek(1024)
        sb = f.read(1024)
        if struct.unpack_from('<H', sb, 0x38)[0] != 0xEF53:
            raise SourceError(f'{img} 不是 ext4')
        first, log_bs = struct.unpack_from('<II', sb, 0x14)
        bpg = struct.unpack_from('<I', sb, 0x20)[0]
        bs = 1024 << log_bs
        compat, incompat, ro_compat = struct.unpack_from('<III', sb, 0x5C)
        is64 = bool(incompat & 0x80)
        blocks = struct.unpack_from('<I', sb, 0x04)[0] | (struct.unpack_from('<I', sb, 0x150)[0] << 32 if is64 else 0)
        desc = struct.unpack_from('<H', sb, 0xFE)[0] if is64 else 32
        groups = (blocks - first + bpg - 1) // bpg
        if compat & 0x200:                                  # sparse_super2: the two backups named in the superblock
            backups = [g for g in struct.unpack_from('<II', sb, 0x24C) if g]
        elif ro_compat & 0x1:                               # sparse_super: groups 1 and powers of 3, 5, 7
            backups = sorted({1} | {p ** k for p in (3, 5, 7) for k in range(1, 40) if p ** k < groups})
        else:
            backups = list(range(1, groups))
        used = groups * desc                                # bytes of live descriptors
        gdt_end = -(-used // bs) * bs                       # to the end of the last descriptor block
        changed = 0
        for g in [0] + [g for g in backups if g < groups]:
            base = (first + g * bpg) * bs
            off = 1024 if g == 0 else base
            f.seek(off)
            b = bytearray(f.read(1024))
            if struct.unpack_from('<H', b, 0x38)[0] != 0xEF53 or (g and struct.unpack_from('<H', b, 0x5A)[0] != g):
                raise SourceError(f'{img}：第 {g} 组的超级块位置不对')
            if struct.unpack_from('<Q', b, 0x178)[0]:
                struct.pack_into('<Q', b, 0x178, 0)
                if ro_compat & 0x400:                       # metadata_csum: superblock checksum over the first 0x3FC
                    struct.pack_into('<I', b, 0x3FC, crc32c(bytes(b[:0x3FC])))
                f.seek(off)
                f.write(b)
                changed += 1
            if incompat & 0x10:                             # meta_bg: descriptors are spread out, leave them
                continue
            gdt = (base // bs + 1) * bs if bs > 1024 or g else 2048   # descriptors start in the block after the superblock
            f.seek(gdt + used)
            tail = f.read(gdt_end - used)
            if tail.strip(b'\0'):
                f.seek(gdt + used)
                f.write(bytes(len(tail)))
                changed += 1
    return changed


def edit_vendor(src, dest, product=None):
    """Add EROFS fstab entries and apply matching pen and refresh configurations; product = the Lenovo product image
    the brightness map is read from (#134)."""
    strip_footer(src, dest)
    e2fsck, resize = e2tool('e2fsck'), e2tool('resize2fs')
    with open(dest, 'r+b') as f:                    # room to unshare the deduplicated blocks
        f.truncate(os.path.getsize(dest) + (1 << 30))
    run(resize, dest)
    run(e2fsck, '-fy', '-E', 'unshare_blocks', dest, ok=(0, 1))
    if 'shared_blocks' in run(e2tool('dumpe2fs'), '-h', dest):
        raise SourceError('vendor: unshare_blocks 没成功')
    with tempfile.TemporaryDirectory() as t:
        old = os.path.join(t, 'fstab')
        debugfs(dest, f'dump {FSTAB} {old}')
        text = open(old).read()
    new, added = fstab_add_erofs(text)
    if added:
        replace_file(dest, FSTAB, new.encode())
    pen_status = apply_pen_init(dest)
    refresh_status = apply_refresh_switch(dest)
    mtd_status = apply_stub(dest, MTD)
    touch_status = apply_stub(dest, TOUCH)
    brightness_status = brightness.apply(dest, product) if product else '跳过：没给联想 product'
    if not fsck_clean(dest):
        raise SourceError('vendor: 改完后 e2fsck 检查不干净')
    run(resize, '-M', dest)
    normalize_ext4(dest)                            # last write: the image is the same on every platform (#106)
    if not fsck_clean(dest):
        raise SourceError('vendor: 收缩后 e2fsck 检查不干净')
    return {'file': FSTAB, 'erofs_added': added, 'pen_hid': pen_status, 'refresh_switch': refresh_status,
            'mtd_stub': mtd_status, 'touch_stub': touch_status, 'brightness_map': brightness_status,
            'before_sha256': hashlib.sha256(text.encode()).hexdigest(),
            'after_sha256': hashlib.sha256(new.encode()).hexdigest()}


def latest_lenovo():
    c = sorted(glob.glob(os.path.join(WORK, 'lenovo', '*', 'lenovo.json')), key=os.path.getmtime)
    return os.path.dirname(c[-1]) if c else None


def build(lenovo_dir=None):
    lenovo_dir = lenovo_dir or latest_lenovo()
    if not lenovo_dir or not os.path.exists(os.path.join(lenovo_dir, 'lenovo.json')):
        raise SourceError('没有联想原厂组件：先跑 tb710fu.py pull')
    with open(os.path.join(lenovo_dir, 'lenovo.json')) as f:
        info = json.load(f)
    errs = lenovo.verdict(info)
    if errs:
        raise SourceError(f'{lenovo_dir} 不能用来构建：' + '；'.join(errs))
    root = os.path.join(WORK, 'build', 'vendor')
    src = os.path.realpath(lenovo_dir)
    # output name from the source folder name: keep letters (any script), digits, . _ -, replace the rest
    name = re.sub(r'[^\w.-]', '_', os.path.basename(src)).lstrip('.') or 'lenovo'
    out = os.path.join(root, name)
    o = os.path.realpath(out)
    if src == o or src.startswith(o + os.sep):
        raise SourceError(f'来源 {lenovo_dir} 就在输出目录 {out} 里，替换输出会删掉来源：把来源放到别处')
    try:
        with open(os.path.join(out, 'vendor.json')) as f:
            prev = os.path.realpath(json.load(f).get('lenovo', ''))
    except (OSError, ValueError):
        prev = None
    if prev and prev != src:
        raise SourceError(f'{out} 是另一个来源（{prev}）的构建结果，不覆盖：改一下来源目录名，或先删掉它')
    print(f'vendor 侧：{lenovo_dir} → {out}')
    os.makedirs(root, exist_ok=True)
    # build in a temporary folder and swap it in at the end: a failed rebuild never damages the previous result
    tmp = tempfile.mkdtemp(prefix=f'.{name}-new-', dir=root)
    old = None
    try:
        res = _build(lenovo_dir, info, tmp)
        if os.path.exists(out):
            old = tempfile.mkdtemp(prefix=f'.{name}-old-', dir=root)
            os.rmdir(old)
            os.rename(out, old)
        os.rename(tmp, out)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        if old and not os.path.exists(out):
            os.rename(old, out)
        raise
    if old:
        shutil.rmtree(old, ignore_errors=True)
    return out, res


def _build(lenovo_dir, info, out):
    res = {'lenovo': os.path.realpath(lenovo_dir), 'lenovo_files': info.get('files', {}), 'images': {}}
    for n in PASS:
        src = os.path.join(lenovo_dir, f'{n}.img')
        if not os.path.exists(src):
            raise SourceError(f'联想原厂组件里没有 {n}.img')
        print(f'  {n}：原样（去掉 AVB footer）', flush=True)
        strip_footer(src, os.path.join(out, f'{n}.img'))
    print('  vendor：fstab 加 erofs …', flush=True)
    change = edit_vendor(os.path.join(lenovo_dir, 'vendor.img'), os.path.join(out, 'vendor.img'),
                         os.path.join(lenovo_dir, 'product.img'))
    res['changes'] = {'vendor': [change]}
    for n in ('vendor',) + PASS:
        p = os.path.join(out, f'{n}.img')
        with open(p, 'rb') as f:
            fs, _ = layout.fs_type(f.read(4096))
        res['images'][n] = {'bytes': os.path.getsize(p), 'sha256': file_sha256(p), 'fs': fs}
    res['created'] = time.strftime('%Y-%m-%dT%H:%M:%S%z')
    with open(os.path.join(out, 'vendor.json'), 'w') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    return res


def report(out, res):
    print('\n==== vendor 侧 ====')
    for n, i in res['images'].items():
        print(f'{n:12} {i["fs"]:5} {i["bytes"] / 2**20:8.1f} MiB  sha256 {i["sha256"][:16]}…')
    for c in res['changes']['vendor']:
        print(f'vendor {c["file"]}：加了 erofs 条目 {", ".join(c["erofs_added"]) or "（已有，没改）"}')
        if 'pen_hid' in c:
            print(f'vendor 手写笔 HID：{c["pen_hid"]}')
        if 'refresh_switch' in c:
            print(f'vendor 刷新率开关：{c["refresh_switch"]}')
        if 'mtd_stub' in c:
            print(f'vendor 查找设备空 IMTService：{c["mtd_stub"]}')
        if 'touch_stub' in c:
            print(f'vendor 双击亮屏 ITouchFeature：{c["touch_stub"]}')
        if 'brightness_map' in c:
            print(f'vendor 亮度映射 overlay：{c["brightness_map"]}')
    print(f'\n✅ {out}')
    return True
