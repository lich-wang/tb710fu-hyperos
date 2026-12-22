"""Xiaomi PC engine (WPS Office PC, CAJ Viewer PC, CAD Viewer PC) on the Lenovo vendor (#137).

The three "PC" launchers (product/data-app, com.xiaomi.{wps,caj,cad}launcher) and the remote desktop client
com.xiaomi.mslgrdp run in the SELinux domain mslg_app (system_ext seapp_contexts). The engine behind them is a
Linux user space in a chroot: yupei's odm ships it as mslgservice + a few shell scripts + an init script
(etc/init/mslgservice.rc) + the root file system (etc/assets/rootfs-<version>.tgz, unpacked to /data/vendor/rootfs
on first boot) + /usr as an EROFS image (etc/assets/mslgusrimg, loop-mounted read only); the apps download the
WPS / CAJ / CAD images themselves and ask init to loop-mount them. It needs no Xiaomi kernel driver or HAL: chroot,
losetup, tar and sh come from the Lenovo vendor toybox, /dev/msl is a plain directory.

The Lenovo vendor has none of it, and no policy for mslg_app: zygote may not switch to it, the app aborts while
starting (white screen). This adds to the Lenovo vendor image:
  * the odm files, checked by sha256, under /vendor instead of /odm (bin/hw/mslgservice, bin/mslg-*.sh,
    etc/mslg/...), the init script and the scripts with their /odm/ paths changed to these;
  * ro.vendor.mslg.rootfs.version (mslgservice compares it with the unpacked rootfs), the six vendor_mslg_prop
    property contexts and the file contexts (/dev/msl, /data/rootfs, /data/vendor/rootfs, the new files);
  * every statement of yupei's vendor policy that names an mslg type, with the platform version suffix changed to
    this vendor's (202404 -> 34_0), attribute sets reduced to their mslg members, neverallow checks left out.
    A statement that names a type, class or permission this policy does not have (a Xiaomi vendor type) is left
    out and listed in vendor.json; the rest compiles with the Xiaomi platform policy (checked offline with secilc).
Every check runs before the first write; anything unexpected skips the whole port with the reason.
"""
import hashlib, os, re, shutil, subprocess, tempfile

from .sources import SourceError

# Xiaomi versions whose odm carries exactly the files below (same sha256: checked for 4.0.14 too, #205)
VERSIONS = ('OS4.0.12.0.XPZCNXM', 'OS4.0.14.0.XPZCNXM')
ROOTFS = 'rootfs-26.04.02.tgz'
# (yupei odm path, sha256, vendor path, mode, gid, label); scripts and the rc get /odm/ paths rewritten
FILES = (
    ('/bin/hw/mslgservice', '28c5bb36c16309d5db94d33a7a16725f56c215a08901c451d321918547cd852d',
     '/bin/hw/mslgservice', 0o755, 2000, 'mslgd_exec'),
    ('/bin/start-rootfs.sh', '02dbff9b99907c14a41d4e8056bcbb22a9d178815f3292283295649f9adb348b',
     '/bin/mslg-start-rootfs.sh', 0o755, 2000, 'mslgd_exec'),
    ('/bin/losetup.sh', 'a3ed1d729c81469b6baaabcb5fc7b18125724611468c980db34353a948fe80a1',
     '/bin/mslg-losetup.sh', 0o755, 2000, 'mslgd_exec'),
    ('/bin/tar-rootfs.sh', 'eeb5da73deda13ec889de2ab913b04af8ae139d217977c429f993285865ac2fd',
     '/bin/mslg-tar-rootfs.sh', 0o755, 2000, 'mslgd_exec'),
    ('/bin/set_dns.sh', '9dc7ce4488668f2cd785444c2a77cffea9407aeb23bccb54746d518e8a1cabd2',
     '/bin/mslg-set-dns.sh', 0o755, 2000, 'mslgd_exec'),
    ('/bin/clear-wpsdata.sh', '0171d47b5e7c723c79a09b769471c1c955a1671129f948eb5da6978799127082',
     '/bin/mslg-clear-wpsdata.sh', 0o755, 2000, 'mslgd_exec'),
    ('/bin/clear-cajdata.sh', '4d9a9ba3c135e5b3875406f32447ed2d4c635667b73f0c37518a86c50ad0081c',
     '/bin/mslg-clear-cajdata.sh', 0o755, 2000, 'mslgd_exec'),
    ('/bin/clear-caddata.sh', '051ce68ed82fec2129c23c6a636dd879e6d00bd67de0f38b987ce16f0d914b47',
     '/bin/mslg-clear-caddata.sh', 0o755, 2000, 'mslgd_exec'),
    ('/etc/init/mslgservice.rc', '1addfdc27ae0e4369ce7adb354cf381d73cc1b2463a8226f210640dbf2787b73',
     '/etc/init/mslgservice.rc', 0o644, 0, 'vendor_configs_file'),
    ('/etc/assets/md5.txt', 'e47934b83bbd23bffa582b40cc3bffbff1960552bc9fa3bb50f3b745d586ad79',
     '/etc/mslg/md5.txt', 0o644, 0, 'vendor_configs_file'),
    ('/etc/assets/mslgusrimg', '6cbd68d6f14f2aea2a84fb8323803f6d8237f0e3854cdaa1765c36d78ebb0f85',
     '/etc/mslg/mslgusrimg', 0o644, 0, 'vendor_file'),
    ('/etc/assets/' + ROOTFS, 'd4c1727d0bbac02ef994fb822fec1f02058409ee78c088702aa5fa0193c7e97b',
     '/etc/mslg/' + ROOTFS, 0o644, 0, 'vendor_configs_file'),
)
NEW_DIRS = ('/etc/mslg',)
# path rewrites in the scripts and the rc, longest first
REWRITE = [(b'/odm/' + s.lstrip('/').encode(), b'/vendor/' + d.lstrip('/').encode())
           for s, _, d, _, _, _ in FILES] + [(b'/odm/etc/assets/', b'/vendor/etc/mslg/')]
REWRITE.sort(key=lambda r: -len(r[0]))
PROP = ('ro.vendor.mslg.rootfs.version', ROOTFS)
FILE_CONTEXTS = (
    r'/(vendor|system/vendor)/bin/hw/mslgservice    u:object_r:mslgd_exec:s0',
    r'/(vendor|system/vendor)/bin/mslg-[a-z-]+\.sh    u:object_r:mslgd_exec:s0',
    r'/(vendor|system/vendor)/etc/mslg/mslgusrimg    u:object_r:vendor_file:s0',
    r'/dev/msl(/.*)?    u:object_r:mslg_device:s0',
    r'/dev/shm(/.*)?    u:object_r:shmfs:s0',          # shared memory of the rootfs (rc chowns it to 7100)
    r'/data/rootfs(/.*)?    u:object_r:mslg_tmp_file:s0',
    r'/data/vendor/rootfs(/.*)?    u:object_r:mslg_rootfs_file:s0',
)
LENOVO_SHM = (b'/dev/shm(/.*)?', b'u:object_r:pcsys_rootfs_file:s0')   # ZUXOS 2.5.02.089 vendor_file_contexts
PROPERTY_CONTEXT_KEYS = (b'persist.vendor.unzip.mslgrootfs', b'vendor.mslgrootfs.isready', b'vendor.mslgrootfs.version',
                         b'vendor.setup.mslgrootfs', b'vendor.mslg.', b'ro.vendor.mslg.rootfs.version')
XIAOMI_VERSION_SUFFIX = '_202404'
KEYWORDS = {'allow', 'auditallow', 'dontaudit', 'allowx', 'typetransition', 'typeattributeset', 'type', 'roletype',
            'object_r', 'self', 'ioctl', 'range', 'all', 'not', 'and', 'or'}


def erofs_cat(img, path):
    exe = shutil.which('dump.erofs')
    if not exe:
        raise SourceError('没有 dump.erofs（erofs-utils）')
    p = subprocess.run([exe, '--cat', f'--path={path}', img], capture_output=True)
    if p.returncode != 0:
        raise SourceError(f'dump.erofs 读不出 {os.path.basename(img)}:{path}：{p.stderr.decode(errors="replace")[-300:]}')
    return p.stdout


def _declared(cil):
    """Names a CIL file declares: types, attributes, classes, commons and their permissions."""
    names = set(re.findall(r'^\((?:type|typeattribute|typealias) (\S+)\)', cil, re.M))
    for kind, name, perms in re.findall(r'^\((class|common|classpermission) (\S+) \(([^)]*)\)', cil, re.M):
        names.add(name)
        names.update(perms.split())
    names.update(re.findall(r'^\(classcommon \S+ (\S+)\)', cil, re.M))
    return names


# Statements of yupei's mslg policy block that do not name an mslg type (so the filter below would miss them),
# seen as denials on the Lenovo vendor: the kernel loop worker reads the read-only usr image (vendor_file), init
# bind-mounts the shared storage (fuse / mnt_user_file) into the rootfs, vendor_init restorecons /dev/shm,
# the PC launchers read /proc/memory. Each must be in yupei's policy verbatim.
UNNAMED = (
    '(allow kernel_202404 vendor_file_202404 (file (read)))',
    '(allow init_202404 fuse_202404 (dir (mounton)))',
    '(allow init_202404 fuse_202404 (file (mounton)))',
    '(allow init_202404 mnt_user_file_202404 (lnk_file (read write create open)))',
    '(allow vendor_init_202404 tmpfs_202404 (dir (relabelfrom)))',
    '(allow platform_app_202404 procfs_memory (file (read)))',
    '(allow platform_app_202404 procfs_memory (file (open)))',
)


def port_policy(xiaomi_vendor_cil, vers, known):
    """yupei's mslg statements for this vendor. known = every name the combined policy declares.
    Returns (lines, dropped lines with the unknown names)."""
    v = '_' + vers.replace('.', '_')
    keep, dropped = [], []
    present = set(xiaomi_vendor_cil.splitlines())
    missing = [l for l in UNNAMED if l not in present]
    if missing:
        raise SourceError(f'小米 vendor 策略里没有 {missing[0]}')
    for line in xiaomi_vendor_cil.splitlines():
        if ('mslg' not in line and line not in UNNAMED) or line.startswith(('(neverallow', '(neverallowx')):
            continue
        if line.count('(') != line.count(')'):
            raise SourceError(f'看不懂小米 vendor 策略的这一行：{line[:120]}')
        if line.startswith('(typeattributeset '):
            attr = line.split()[1]
            members = [m for m in re.findall(r'[\w.]+', line[len('(typeattributeset ' + attr):]) if 'mslg' in m]
            if attr.startswith('base_typeattr_'):
                continue                                # only used by the neverallow checks left out
            line = f'(typeattributeset {attr} ({" ".join(members)}))'
        line = re.sub(r'(\w+)' + XIAOMI_VERSION_SUFFIX + r'\b', lambda m: m.group(1) + v, line)
        bare = re.sub(r'"[^"]*"', ' ', line)                  # object names of name transitions
        tokens = {t for t in re.findall(r'(?<![\w.])[A-Za-z_][\w.]*', bare) if t not in KEYWORDS}
        unknown = sorted(t for t in tokens if t not in known)
        if unknown:
            dropped.append({'line': line, 'unknown': unknown})
        else:
            keep.append(line)
    return keep, dropped


def prepare(xdir, xinfo, vendor_files):
    """Everything the port writes, or (None, reason). vendor_files: the Lenovo vendor's build.prop, policy,
    plat_pub_versioned, policy version, file and property contexts (bytes, by vendor path)."""
    from .vendor import SEPOLICY, PLAT_PUB, SEPOLICY_VERS, FILE_CONTEXTS as FC, PROPERTY_CONTEXTS as PC
    if xinfo.get('version') not in VERSIONS:
        return None, f'小米版本 {xinfo.get("version")} 不是核对过的 {"、".join(VERSIONS)}'
    imgs = {n: os.path.join(xdir, f'{n}.img') for n in ('vendor', 'odm', 'system', 'system_ext', 'product')}
    for n, p in imgs.items():
        if not os.path.isfile(p):
            return None, f'小米底包里没有 {n}.img'
    vers = vendor_files[SEPOLICY_VERS].strip().decode()
    if not re.fullmatch(r'\d+\.\d+|\d{6}', vers):
        return None, f'看不懂策略版本 {vers!r}'
    lenovo_cil = vendor_files[SEPOLICY].decode('utf-8', 'surrogateescape')
    if 'mslg' in lenovo_cil:
        return None, 'vendor 策略里已经有 mslg'
    bp = vendor_files['/build.prop'].decode('utf-8', 'surrogateescape')
    if re.search(r'^\s*' + re.escape(PROP[0]) + r'\s*=', bp, re.M):
        return None, f'vendor build.prop 已经有 {PROP[0]}'
    pc = vendor_files[PC]
    if b'mslg' in pc or b'mslg' in vendor_files[FC] or b'/dev/msl' in vendor_files[FC]:
        return None, 'vendor 的文件 / 属性上下文里已经有 mslg'
    # the rootfs needs /dev/shm labelled shmfs. A Lenovo vendor that labels it pcsys_rootfs_file (its own PC engine,
    # ZUXOS 2.5.02.089) gets that one line replaced; any other /dev/shm entry is not ours to override
    shm = [l.strip() for l in vendor_files[FC].split(b'\n') if l.strip().startswith(b'/dev/shm')]
    unknown = [l for l in shm if l.split() != list(LENOVO_SHM)]
    if unknown:
        return None, f'vendor 的 file_contexts 里 /dev/shm 有不认识的条目：{unknown[0].decode("utf-8", "replace")}'

    # yupei's policy, contexts and files
    xcil = erofs_cat(imgs['vendor'], '/etc/selinux/vendor_sepolicy.cil').decode('utf-8', 'surrogateescape')
    xpc = erofs_cat(imgs['vendor'], '/etc/selinux/vendor_property_contexts')
    xprops = [l for l in xpc.splitlines() if l.split()[:1] and l.split()[0] in PROPERTY_CONTEXT_KEYS]
    if sorted(l.split()[0] for l in xprops) != sorted(PROPERTY_CONTEXT_KEYS):
        return None, '小米 vendor_property_contexts 里的 mslg 属性和核对过的不一样'
    odm_prop = erofs_cat(imgs['odm'], '/etc/build.prop').decode('utf-8', 'surrogateescape')
    if f'{PROP[0]}={PROP[1]}' not in odm_prop.splitlines():
        return None, f'小米 odm build.prop 里的 {PROP[0]} 不是 {PROP[1]}'
    known = set(KEYWORDS)
    known |= _declared(lenovo_cil) | _declared(vendor_files[PLAT_PUB].decode('utf-8', 'surrogateescape'))
    for n, p in (('system', '/system/etc/selinux/plat_sepolicy.cil'),
                 ('system_ext', '/etc/selinux/system_ext_sepolicy.cil'),
                 ('product', '/etc/selinux/product_sepolicy.cil')):
        known |= _declared(erofs_cat(imgs[n], p).decode('utf-8', 'surrogateescape'))
    new_types = set(re.findall(r'^\(type (\S*mslg\S*)\)', xcil, re.M))
    known |= new_types
    try:
        lines, dropped = port_policy(xcil, vers, known)
    except SourceError as e:
        return None, str(e)
    for t in sorted(new_types):
        if f'(type {t})' not in lines:
            return None, f'小米策略里的类型 {t} 没能带过来'
    for label in {f[5] for f in FILES}:
        if label not in known:
            return None, f'策略里没有文件类型 {label}'
    files = []
    for src, sha, dest, mode, gid, label in FILES:
        data = erofs_cat(imgs['odm'], src)
        got = hashlib.sha256(data).hexdigest()
        if got != sha:
            return None, f'odm:{src} sha256 不对（{got[:12]}…，预期 {sha[:12]}…）'
        if src.endswith(('.sh', '.rc')):
            for a, b in REWRITE:
                data = data.replace(a, b)
            if b'/odm/' in data:
                return None, f'odm:{src} 改路径后还有 /odm/'
        elif dest == '/bin/hw/mslgservice':
            # built against yupei's newer libc++ (std::basic_filebuf, missing from the Lenovo VNDK 34 one): link
            # it to the copy displayfeature already installs as /vendor/lib64/libcxx.so (#101), like that HAL
            from .vendor import _rewrite_libcxx
            data, n = _rewrite_libcxx(data)
            if n != 1:
                return None, f'odm:{src} 里 libc++.so 依赖不是一个（{n}）'
        files.append((dest, data, mode, gid, f'u:object_r:{label}:s0'))
    return {'xiaomi_version': xinfo['version'], 'version': vers, 'cil': lines, 'dropped': dropped, 'files': files, 'props': [f'{PROP[0]}={PROP[1]}'],
            'property_contexts': [l.decode() for l in xprops], 'file_contexts': list(FILE_CONTEXTS),
            'replaced_file_contexts': [l.decode() for l in shm]}, None


def _mkdir(img, path, label):
    from .vendor import debugfs
    with tempfile.TemporaryDirectory() as t:
        ea = os.path.join(t, 'ea')
        with open(ea, 'wb') as f:
            f.write(label.encode() + b'\0')
        debugfs(img, f'mkdir {path}', f'sif {path} mode 040755', f'sif {path} uid 0', f'sif {path} gid 0',
                f'ea_set -f {ea} {path} security.selinux', write=True)


def _check(img, xdir, source):
    """apply's read-only part: the prepared port, or {'skipped': reason}."""
    import json
    from .vendor import SEPOLICY, PLAT_PUB, SEPOLICY_VERS, FILE_CONTEXTS as FC, PROPERTY_CONTEXTS as PC, debugfs, read_regular
    vf = {}
    for p in ('/build.prop', SEPOLICY, PLAT_PUB, SEPOLICY_VERS, FC, PC):
        vf[p] = read_regular(img, p)
        if vf[p] is None:
            return {'skipped': f'vendor 里没有 {p}', 'source': source}
    for dest in [f[2] for f in FILES] + list(NEW_DIRS):
        if debugfs(img, f'stat {dest}', missing_ok=dest) is not None:
            return {'skipped': f'vendor 里已有 {dest}', 'source': source}
    if debugfs(img, 'stat /lib64/libcxx.so', missing_ok='/lib64/libcxx.so') is None:
        return {'skipped': 'vendor 里没有 /lib64/libcxx.so（小米 libc++，displayfeature 一起装的）', 'source': source}
    for d in {os.path.dirname(f[2]) for f in FILES} - set(NEW_DIRS):
        if debugfs(img, f'stat {d}', missing_ok=d) is None:
            return {'skipped': f'vendor 里没有目录 {d}', 'source': source}
    with open(os.path.join(xdir, 'xiaomi.json')) as f:
        xinfo = json.load(f)
    r, why = prepare(xdir, xinfo, vf)
    if why:
        return {'skipped': why, 'source': source}
    return r


def apply(img, xdir):
    """Port the PC engine into the Lenovo vendor image img (ext4, writable, enough free space). Returns the record
    for vendor.json; {'skipped': reason} when anything does not match (nothing written then)."""
    from .vendor import SEPOLICY, FILE_CONTEXTS as FC, PROPERTY_CONTEXTS as PC, add_file, read_regular, replace_file
    if not xdir:
        return {'skipped': '没有 import 过的小米底包'}
    source = os.path.realpath(xdir)
    # read-only checks: anything unexpected here (missing dump.erofs, unreadable package, odd vendor) skips the
    # engine and leaves vendor untouched; errors while writing below still abort the build
    try:
        r = _check(img, xdir, source)
    except (SourceError, OSError, ValueError) as e:
        return {'skipped': f'预检出错：{e}', 'source': source}
    if 'skipped' in r:
        return r

    for d in NEW_DIRS:
        _mkdir(img, d, 'u:object_r:vendor_configs_file:s0')
    for dest, data, mode, gid, label in r['files']:
        add_file(img, dest, data, mode, 0, gid, label)
    for path, lines in ((SEPOLICY, ['; Xiaomi PC engine (mslg) from yupei ' + r['xiaomi_version'] + ' (TB710FU, tb710fu-hyperos #137)']
                         + r['cil']), (FC, r['file_contexts']), (PC, r['property_contexts']),
                        ('/build.prop', r['props'])):
        original = read_regular(img, path)
        if path == FC and r['replaced_file_contexts']:
            # replace the Lenovo /dev/shm label (checked in prepare) instead of leaving two entries for the path
            drop = {l.encode() for l in r['replaced_file_contexts']}
            original = b'\n'.join(l for l in original.split(b'\n') if l.strip() not in drop)
        replace_file(img, path, original + (b'' if original.endswith(b'\n') else b'\n')
                     + ''.join(f'{l}\n' for l in lines).encode())
    return {'source': source, 'version': r['xiaomi_version'], 'sepolicy_version': r['version'],
            'files': [{'path': d, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'label': label}
                      for d, data, _, _, label in r['files']],
            'cil_lines': len(r['cil']), 'cil_dropped': r['dropped'], 'props': r['props'],
            'property_contexts': r['property_contexts'], 'file_contexts': r['file_contexts'],
            'replaced_file_contexts': r['replaced_file_contexts']}
