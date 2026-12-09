"""bootchain: the boot chain for the new system, signed with the AOSP test keys at the device's rollback indexes.

Inputs: the Lenovo stock boot images (pull), the vendor and framework images (vendor, framework), the device
profile (check) and the device's full backup (backup). Output: work/build/bootchain/<tag>/
  boot, init_boot, dtbo         Lenovo stock (boot is re-signed only if its rollback index differs from the device)
  vendor_boot                   Lenovo stock, first-stage fstab with erofs entries, hash footer re-added
  vendor odm vendor_dlkm system_dlkm system system_ext product
                                the images with a dm-verity hashtree footer (no FEC)
  vbmeta                        testkey_rsa4096; the chain layout of the Lenovo vbmeta (boot loc 3, recovery
                                loc 1, vbmeta_system loc 2), hash/hashtree descriptors of the images above
  vbmeta_system                 testkey_rsa2048 (testkey_rsa4096 when the device chain uses it); system, system_ext, product + the device's own pvmfw
  bootchain.json                rollback indexes used, sha256 of every output, the checks done
recovery and pvmfw are not written: the device keeps its own (their descriptors/keys must match, checked here).
recovery is chained to the key the device's recovery is signed with: the test key, or Lenovo's own key on the stock
ZUXOS 1.5.04.495 (whose ABL the package then replaces, see abl.py).
Rollback indexes are exactly the device's current values: never raised, so stock firmware still boots later.

Uses the AOSP avbtool + test keys in tools/avb/ and mkbootimg/unpack_bootimg in tools/mkbootimg/ (both in the
repository, see tools/THIRD_PARTY.md), and lz4.
"""
import glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time

from . import avb
from .backup import file_sha256
from .sources import TOOLS, WORK, SourceError
from .vendor import fstab_add_erofs

AVB_DIR = os.path.join(TOOLS, 'avb')
MKB_DIR = os.path.join(TOOLS, 'mkbootimg')
K4096, K2048 = os.path.join(AVB_DIR, 'testkey_rsa4096.pem'), os.path.join(AVB_DIR, 'testkey_rsa2048.pem')
VBMETA_HASH = ('init_boot', 'dtbo', 'vendor_boot')          # hash descriptors in vbmeta
VBMETA_TREE = ('odm', 'system_dlkm', 'vendor', 'vendor_dlkm')  # hashtree descriptors in vbmeta
SYSTEM_TREE = ('system', 'system_ext', 'product')           # hashtree descriptors in vbmeta_system
CHAINS = {'boot': (3, 'rsa4096'), 'recovery': (1, 'rsa4096'), 'vbmeta_system': (2, 'rsa2048')}
# vbmeta_system on a test-key chain: the 495 no-unlock supplement signs it with testkey_rsa2048, but a chain re-signed
# by other tools may use testkey_rsa4096 (#127). The build signs it with the key the device's vbmeta chains to, so a
# later --stage system / upgrade (which keeps the device's vbmeta) still matches.
VS_KEYS = {'testkey_rsa2048': 'rsa2048', 'testkey_rsa4096': 'rsa4096'}
KEYFILES = {'rsa4096': (K4096, 'SHA256_RSA4096'), 'rsa2048': (K2048, 'SHA256_RSA2048')}
VBMETA_PAD = 4096


def need(path, what):
    if not os.path.exists(path):
        raise SourceError(f'缺 {path}：{what}')
    return path


def avbtool(*args):
    p = subprocess.run([sys.executable, need(os.path.join(AVB_DIR, 'avbtool.py'),
                        '仓库自带的 AOSP avbtool.py（重新检出仓库）'), *map(str, args)], capture_output=True, text=True)
    if p.returncode:
        raise SourceError(f'avbtool {args[0]} 失败：{(p.stdout + p.stderr).strip()[-600:]}')
    return p.stdout


def mkb(script):
    return [sys.executable, need(os.path.join(MKB_DIR, script), '仓库自带的 AOSP mkbootimg（重新检出仓库）')]


def run(cmd, **kw):
    p = subprocess.run(cmd, capture_output=True, **kw)
    if p.returncode:
        raise SourceError(f'{os.path.basename(cmd[0])} 失败：{(p.stdout + p.stderr)[-600:]!r}')
    return p.stdout


def info(img):
    t = avbtool('info_image', '--image', img)
    return {'text': t,
            'salt': (re.search(r'Salt:\s+([0-9a-f]+)', t) or [None, None])[1],
            'props': re.findall(r"Prop: (\S+) -> '([^']*)'", t),
            'rollback': int((re.search(r'Rollback Index:\s+(\d+)', t) or [0, 0])[1]),
            'partition_size': int((re.search(r'Image size:\s+(\d+)', t) or [0, 0])[1])}


# ---------------------------------------------------------------- pieces

def vendor_boot(src, dest, work):
    """Lenovo vendor_boot with erofs entries in the first-stage fstab; hash footer with the original salt/props."""
    i = info(src)
    part_size = os.path.getsize(src)
    unpacked = os.path.join(work, 'vb')
    args = run(mkb('unpack_bootimg.py') + ['--boot_img', src, '--out', unpacked, '--format', 'mkbootimg'],
               text=True).strip()
    argv = split_args(args)      # unpack_bootimg shell-quotes paths (spaces in TB_WORK)
    frags = [argv[i + 1] for i, a in enumerate(argv[:-1]) if a == '--vendor_ramdisk_fragment']
    if len(frags) != 1:
        raise SourceError(f'vendor_boot 有 {len(frags)} 个 ramdisk 片段，只支持 1 个')
    rd = frags[0]
    cpio = run(['lz4', '-dc', rd])
    entries, trailer = cpio_read(cpio)
    name = 'first_stage_ramdisk/fstab.qcom'
    hit = [e for e in entries if e['name'] == name]
    if not hit:
        raise SourceError(f'vendor_boot ramdisk 里没有 {name}')
    old = hit[0]['data'].decode()
    new, added = fstab_add_erofs(old)
    hit[0]['data'] = new.encode()
    with open(rd, 'wb') as f:
        f.write(run(['lz4', '-l', '-12', '--favor-decSpeed', '-c'], input=cpio_write(entries, trailer)))
    # rebuild with the same header arguments
    cmd = mkb('mkbootimg.py') + argv + ['--vendor_boot', dest]
    run(cmd)
    if os.path.getsize(dest) > part_size:
        raise SourceError('vendor_boot 重新打包后超过分区大小')
    footer = ['add_hash_footer', '--image', dest, '--partition_name', 'vendor_boot',
              '--partition_size', part_size, '--salt', i['salt']]
    for k, v in i['props']:
        footer += ['--prop', f'{k}:{v}']
    avbtool(*footer)
    return {'fstab': name, 'erofs_added': added}


def split_args(s):
    import shlex
    return shlex.split(s)


def cpio_read(b):
    """newc cpio -> ([{'hdr': fields, 'name', 'data'}], trailer header)"""
    out, i = [], 0
    while True:
        h = b[i:i + 110]
        if h[:6] != b'070701':
            raise SourceError('ramdisk 不是 newc cpio')
        f = [int(h[6 + 8 * k:14 + 8 * k], 16) for k in range(13)]
        namesize, filesize = f[11], f[6]
        name = b[i + 110:i + 110 + namesize - 1].decode()
        p = (i + 110 + namesize + 3) & ~3
        data = b[p:p + filesize]
        i = (p + filesize + 3) & ~3
        if name == 'TRAILER!!!':
            return out, f
        out.append({'f': f, 'name': name, 'data': data})


def cpio_write(entries, trailer):
    o = bytearray()

    def rec(f, name, data):
        f = list(f)
        f[6], f[11] = len(data), len(name) + 1
        o.extend(b'070701' + ''.join(f'{x:08X}' for x in f).encode() + name.encode() + b'\0')
        o.extend(b'\0' * (-len(o) % 4))
        o.extend(data)
        o.extend(b'\0' * (-len(o) % 4))

    for e in entries:
        rec(e['f'], e['name'], e['data'])
    rec(trailer, 'TRAILER!!!', b'')
    return bytes(o)


def min_partition_size(img):
    """Smallest 4 KiB-aligned partition size whose hashtree footer leaves room for the image."""
    size = os.path.getsize(img)

    def fits(p):
        return int(avbtool('add_hashtree_footer', '--partition_size', p, '--do_not_generate_fec',
                           '--calc_max_image_size').strip()) >= size

    lo, hi = size, size + size // 50 + (16 << 20)
    hi = (hi + 4095) // 4096 * 4096
    while not fits(hi):
        hi *= 2
    while hi - lo > 4096:
        mid = (lo + hi) // 2 // 4096 * 4096
        if fits(mid):
            hi = mid
        else:
            lo = mid
    return hi


def hashtree(src, dest, name, props=(), salt_seed=''):
    """Hashtree footer with a fixed salt (from the partition name and the device), so builds are reproducible
    and the find / nofind variants share the same vendor side (same vbmeta)."""
    shutil.copyfile(src, dest)
    p = min_partition_size(dest)
    salt = hashlib.sha256(f'tb710fu-hashtree:{salt_seed}:{name}'.encode()).hexdigest()
    cmd = ['add_hashtree_footer', '--image', dest, '--partition_name', name, '--partition_size', p,
           '--hash_algorithm', 'sha256', '--do_not_generate_fec', '--salt', salt]
    for k, v in props:
        cmd += ['--prop', f'{k}:{v}']
    avbtool(*cmd)
    return p


# ---------------------------------------------------------------- build

TESTKEY4096_SHA1 = '2597c218aae470a130f61162feaae70afd97f011'   # avbtool info_image "Public key (sha1)"

def latest(kind):
    c = sorted(glob.glob(os.path.join(WORK, 'build', kind, '*', f'{kind}.json')), key=os.path.getmtime)
    return os.path.dirname(c[-1]) if c else None


def load_profile(path):
    """Device profile of a successful check, with what the build reads from it."""
    try:
        with open(path) as f:
            prof = json.load(f)
    except (OSError, ValueError):
        raise SourceError(f'读不到设备档案 {path}：先跑 tb710fu.py check')
    if not prof.get('ok'):
        raise SourceError(f'设备档案 {path} 是一次没通过的检查：' + '；'.join(prof.get('errors') or ['原因未记录'])
                          + '。处理后重跑 tb710fu.py check')
    missing = [k for k in ('slot', 'rollback', 'vbmeta', 'device') if not prof.get(k)]
    if missing or not (prof['vbmeta'].get('vbmeta') and prof['vbmeta'].get('recovery')):
        raise SourceError(f'设备档案 {path} 缺少 {missing or "vbmeta 链"}：重跑 tb710fu.py check')
    return prof


BACKUP_FILES = ('pvmfw', 'vbmeta_system', 'recovery')   # what the build takes from the device's backup


def recovery_matches(d, prof):
    """The backup's recovery of the profiled slot carries the key and rollback index check recorded. A backup made
    after ArmadaOS Freedom was installed does not: its installer re-signs recovery with the AOSP test key."""
    rec = (prof.get('vbmeta') or {}).get('recovery') or {}
    try:
        with open(os.path.join(d, f'recovery{prof["slot"]}.bin'), 'rb') as f:
            vb = avb.find_vbmeta(f.read())
        v = avb.parse_vbmeta(vb) if vb else None
    except (OSError, ValueError):
        return False
    return bool(v) and v['key'] == rec.get('key') and v['rollback'] == rec.get('rollback')


def device_backup(backup_mod, prof, backup_dir=None):
    """A complete backup of the profiled device (same chip serial) and slot; the latest one when not given.
    Of its files, the ones the build reads (BACKUP_FILES of the current slot) are checked against backup.json."""
    serial = (prof.get('device') or {}).get('chip_serial')
    if not serial:
        raise SourceError('设备档案里没有芯片序列号（adb 检查不读它），认不出该用哪份备份：用 9008 重跑 tb710fu.py check')
    if backup_dir:
        cands = [backup_dir]
    else:
        root = os.path.join(WORK, 'backup')
        cands = sorted((os.path.join(root, d) for d in os.listdir(root)) if os.path.isdir(root) else [], reverse=True)
    for d in cands:
        try:
            with open(os.path.join(d, 'backup.json')) as f:
                st = json.load(f)
        except (OSError, ValueError):
            if backup_dir:
                raise SourceError(f'{d} 不是本工具做的备份（没有 backup.json）')
            continue
        if (st.get('device') or {}).get('chip_serial') != serial:
            if backup_dir:
                raise SourceError(f'{d} 不是这台平板（芯片序列号 {serial}）的备份')
            continue
        if st.get('slot') != prof['slot']:
            if backup_dir:
                raise SourceError(f'{d} 备份时当前槽是 {st.get("slot")}，设备档案是 {prof["slot"]}：重新备份')
            continue
        if not st.get('complete'):
            if backup_dir:
                raise SourceError(f'{d} 还没备份完，先接着跑 backup')
            continue
        # only the files the build reads must be there (a CI work directory holds just these three)
        need_files = {f'{n}{prof["slot"]}.bin': (st.get('items') or {}).get(f'{n}{prof["slot"]}.bin')
                      for n in BACKUP_FILES}
        unrecorded = [n for n, v in need_files.items() if not v]
        if unrecorded:
            raise SourceError(f'{d} 的 backup.json 里没有 {", ".join(unrecorded)}')
        bad = backup_mod.verify_items(d, need_files)
        if bad:
            raise SourceError(f'{d} 里这些文件丢失或和记录不符：{", ".join(bad)}。重新备份。')
        if not backup_dir and not recovery_matches(d, prof):
            # e.g. the full backup flash needs after installing ArmadaOS Freedom: its recovery was re-signed, while
            # the boot chain is built from what check saw; an older backup of that state is the right source
            print(f'  跳过备份 {d}：里面的 recovery 和设备档案记录的不一样（装 ArmadaOS Freedom 后重签过？），找更早的', flush=True)
            continue
        return d
    raise SourceError(f'没有这台平板（芯片序列号 {serial}、当前槽 {prof["slot"]}）、recovery 和设备档案一致的完整备份：'
                      '先跑 tb710fu.py backup（装了 ArmadaOS Freedom 的平板要用装之前的备份，或 --backup 指定）')


def build(lenovo_dir=None, vendor_dir=None, framework_dir=None, backup_dir=None, profile=None, verity=True):
    from . import backup as backup_mod, vendor as vendor_mod
    lenovo_dir = lenovo_dir or vendor_mod.latest_lenovo()
    vendor_dir = vendor_dir or latest('vendor')
    framework_dir = framework_dir or latest('framework')
    prof = load_profile(profile or os.path.join(WORK, 'device', 'latest.json'))
    for d, what in ((lenovo_dir, 'pull'), (vendor_dir, 'vendor'), (framework_dir, 'framework')):
        if not d or not os.path.isdir(d):
            raise SourceError(f'缺 {what} 的输出：先跑 tb710fu.py {what}')
    with open(os.path.join(vendor_dir, 'vendor.json')) as f:
        vsrc = json.load(f).get('lenovo') or ''
    if os.path.realpath(vsrc) != os.path.realpath(lenovo_dir):
        raise SourceError(f'vendor 构建（{vendor_dir}）来自 {vsrc}，不是这次的联想组件 {lenovo_dir}：'
                          f'用 tb710fu.py vendor 重建，或指定一致的目录')
    backup_dir = device_backup(backup_mod, prof, backup_dir)
    for k in (K4096, K2048):
        need(k, 'AOSP external/avb/test/data 的测试密钥')
    slot = prof['slot']
    rb = {int(k): v for k, v in prof['rollback'].items()}
    if prof.get('testkey') not in ('trusted', 'needs_abl'):
        raise SourceError('设备档案说 ABL 不信任测试密钥，不能构建')
    if any(k not in rb for k in (0, 2, 3)):
        raise SourceError(f'设备档案的回滚位置不全（{sorted(rb)}，要 0、2、3）：重跑 tb710fu.py check')

    with open(os.path.join(framework_dir, 'framework.json')) as f:
        fw = json.load(f)
    tag = f'{prof["device"].get("chip_serial") or "device"}-{fw["version"]}' + \
          ('' if fw['find_device'] else '-nofind') + ('-debug' if fw['debug'] else '') + ('' if verity else '-noverity')
    tag = re.sub(r'[^\w.-]', '_', tag).lstrip('.')
    root = os.path.join(WORK, 'build', 'bootchain')
    final = os.path.join(root, tag)
    os.makedirs(root, exist_ok=True)
    print(f'启动链：{final}')
    # build in a temporary folder and swap it in at the end: a failed rebuild never damages the previous result
    tmp = tempfile.mkdtemp(prefix=f'.{tag}-new-', dir=root)
    old = None
    try:
        res = _build(tmp, prof, slot, rb, verity, lenovo_dir, vendor_dir, framework_dir, backup_dir)
        if os.path.exists(final):
            old = tempfile.mkdtemp(prefix=f'.{tag}-old-', dir=root)
            os.rmdir(old)
            os.rename(final, old)
        os.rename(tmp, final)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        if old and not os.path.exists(final):
            os.rename(old, final)
        raise
    if old:
        shutil.rmtree(old, ignore_errors=True)
    return final, res


def _build(out, prof, slot, rb, verity, lenovo_dir, vendor_dir, framework_dir, backup_dir):
    work = os.path.join(out, 'work')
    os.makedirs(work, exist_ok=True)
    res = {'device': prof['device'], 'slot': slot, 'rollback': rb, 'verity': verity, 'inputs': {
        'lenovo': lenovo_dir, 'vendor': vendor_dir, 'framework': framework_dir, 'backup': backup_dir}, 'checks': []}
    # the build records as they were when these images were made: package checks them, so a vendor / framework rebuilt
    # afterwards (whose json then describes other images) is caught instead of trusted
    res['input_records'] = {k: file_sha256(os.path.join(d, f'{k}.json'))
                            for k, d in (('vendor', vendor_dir), ('framework', framework_dir))}
    print(f'启动链：{out}')

    # 1. the Lenovo vbmeta must have the same chain layout as the device
    stock = info(os.path.join(lenovo_dir, 'vbmeta.img'))['text']
    chains = dict((n, int(l)) for n, l in re.findall(
        r'Chain Partition descriptor:\s+Partition Name:\s+(\S+)\s+Rollback Index Location:\s+(\d+)', stock))
    want = {n: loc for n, (loc, _) in CHAINS.items()}
    chains_keys = dict(CHAINS)
    devchains = prof['vbmeta']['vbmeta']['chains']
    dev = {c['partition']: c['rollback_location'] for c in devchains}
    devkeys = {c['partition']: (c['key'] or {}).get('name') for c in devchains}
    if chains != want or dev != want:
        raise SourceError(f'链式布局不对：联想包 {chains}，设备 {dev}，预期 {want}')
    if prof['testkey'] == 'trusted':
        # recovery is never written: after a first flash over stock 495 it is still Lenovo's (checked in step 2)
        vs_dev = devkeys.get('vbmeta_system')
        if devkeys.get('boot') != 'testkey_rsa4096' or vs_dev not in VS_KEYS:
            raise SourceError(f'设备链上的公钥不是预期的测试密钥（boot 要 testkey_rsa4096，vbmeta_system 要 '
                              f'testkey_rsa2048 或 testkey_rsa4096）：{devkeys}')
        chains_keys['vbmeta_system'] = (CHAINS['vbmeta_system'][0], VS_KEYS[vs_dev])
        res['checks'].append(f'链式布局 {want}、boot 链 testkey_rsa4096、vbmeta_system 链 {vs_dev}（联想包、设备一致）')
    else:
        # stock Lenovo ABL (495, 519, ...): every chain is Lenovo's key; boot and vbmeta_system are rebuilt, recovery is chained to its key
        if any(devkeys.values()):
            raise SourceError(f'设备 abl 是联想原厂的，但链上有测试密钥（{devkeys}）：不是联想原厂的启动链，'
                              '用 restore 或联想官方包恢复后重跑 check')
        res['checks'].append(f'链式布局 {want}（联想包、设备一致）；设备链上是联想自己的密钥（联想原厂，abl 会换成 CN 279）')

    # 2. what the device keeps: recovery and pvmfw
    b = lambda n: need(os.path.join(backup_dir, f'{n}{slot}.bin'), '设备完整备份')  # noqa: E731
    rec = prof['vbmeta']['recovery']
    with open(b('recovery'), 'rb') as f:
        rec_vb = avb.find_vbmeta(f.read())
    if rec_vb is None:
        raise SourceError('设备 recovery 没有 AVB 签名')
    rec_v = avb.parse_vbmeta(rec_vb)
    if rec_v['key'] != rec.get('key') or rec_v['rollback'] != rec.get('rollback'):
        raise SourceError('备份里的 recovery 和设备档案记录的不一样（公钥或回滚索引）：重跑 check 和 backup')
    rec_key = os.path.join(work, 'pk_recovery.bin')
    with open(rec_key, 'wb') as f:
        f.write(avb.key_blob(rec_vb))
    # the key the recovery is really signed with decides the chain, whatever the ABL is (recovery is never written)
    if not rec_v['key'] or rec_v['alg'] == 'NONE':
        raise SourceError('设备 recovery 没有签名公钥，新 vbmeta 的 recovery 链对不上')
    res['recovery_key_sha1'] = rec_v['key']['sha1']
    res['checks'].append(f'recovery 保留设备上的（{avb.key_str(rec_v["key"])}，{rec_v["alg"]}，回滚索引 '
                         f'{rec["rollback"]}）：vbmeta 的 recovery 链用这把公钥')

    # 3. boot images
    for n in ('init_boot', 'dtbo'):
        shutil.copyfile(os.path.join(lenovo_dir, f'{n}.img'), os.path.join(out, f'{n}.img'))
    boot = os.path.join(out, 'boot.img')
    shutil.copyfile(os.path.join(lenovo_dir, 'boot.img'), boot)
    bi = info(boot)
    boot_testkey = f'Public key (sha1):        {TESTKEY4096_SHA1}' in bi['text']
    if bi['rollback'] != rb[3] or not boot_testkey:
        print(f'  boot 回滚索引 {bi["rollback"]}（设备 {rb[3]}）、'
              f'{"testkey_rsa4096" if boot_testkey else "非测试密钥"}签名：按设备回滚索引用 testkey_rsa4096 重签', flush=True)
        avbtool('erase_footer', '--image', boot)
        cmd = ['add_hash_footer', '--image', boot, '--partition_name', 'boot', '--partition_size',
               os.path.getsize(os.path.join(lenovo_dir, 'boot.img')), '--salt', bi['salt'], '--key', K4096,
               '--algorithm', 'SHA256_RSA4096', '--rollback_index', rb[3], '--rollback_index_location', 3]
        for k, v in bi['props']:
            cmd += ['--prop', f'{k}:{v}']
        avbtool(*cmd)
        res['checks'].append(f'boot 按设备回滚索引 {rb[3]} 重签')
    else:
        res['checks'].append(f'boot 原样（回滚索引 {rb[3]} 和设备一致）')
    if f'Public key (sha1):        {TESTKEY4096_SHA1}' not in info(boot)['text']:
        raise SourceError('boot 内嵌的公钥不是 testkey_rsa4096，和 vbmeta 的链式公钥对不上')
    res['checks'].append('boot 内嵌公钥 testkey_rsa4096（= vbmeta 链式公钥）')
    print('  vendor_boot：第一阶段 fstab 加 erofs …', flush=True)
    res['vendor_boot'] = vendor_boot(os.path.join(lenovo_dir, 'vendor_boot.img'), os.path.join(out, 'vendor_boot.img'),
                                     work)

    # 4. logical partitions: hashtree footers (props of the Lenovo ones kept from the stock vbmeta)
    stock_props = re.findall(r"Prop: (\S+) -> '([^']*)'", stock)
    res['partition_sizes'] = {}
    for n in VBMETA_TREE + SYSTEM_TREE:
        src = os.path.join(vendor_dir if n in VBMETA_TREE else framework_dir, f'{n}.img')
        props = [(k, v) for k, v in stock_props if k.startswith(f'com.android.build.{n}.')] if n in VBMETA_TREE else []
        print(f'  {n}：hashtree …', flush=True)
        res['partition_sizes'][n] = hashtree(src, os.path.join(out, f'{n}.img'), n, props,
                                             prof['device'].get('chip_serial', ''))

    # 5. vbmeta_system: system, system_ext, product + the device's own pvmfw
    pv = os.path.join(work, 'pvmfw.img')
    shutil.copyfile(b('pvmfw'), pv)
    pvi = info(pv)['text']
    devvs = info(b('vbmeta_system'))['text']
    dig = re.search(r'Partition Name:\s+pvmfw\s+Salt:\s+\S+\s+Digest:\s+(\S+)', pvi)
    devdig = re.search(r'Partition Name:\s+pvmfw\s+Salt:\s+\S+\s+Digest:\s+(\S+)', devvs)
    if not dig or not devdig or dig[1] != devdig[1]:
        raise SourceError('设备 pvmfw 的摘要和设备 vbmeta_system 里记录的不一致')
    res['checks'].append('pvmfw 用设备上的（摘要和设备 vbmeta_system 一致）')
    pk = {}
    for k, (path, _) in KEYFILES.items():
        pk[k] = os.path.join(work, f'pk_{k}.bin')
        avbtool('extract_public_key', '--key', path, '--output', pk[k])
    vs = os.path.join(out, 'vbmeta_system.img')
    vs_path, vs_alg = KEYFILES[chains_keys['vbmeta_system'][1]]
    res['vbmeta_system_key'] = 'testkey_' + chains_keys['vbmeta_system'][1]
    cmd = ['make_vbmeta_image', '--output', vs, '--key', vs_path, '--algorithm', vs_alg,
           '--rollback_index', rb[2], '--padding_size', VBMETA_PAD]
    for n in SYSTEM_TREE:
        cmd += ['--include_descriptors_from_image', os.path.join(out, f'{n}.img')]
    cmd += ['--include_descriptors_from_image', pv]
    avbtool(*cmd)

    # 6. vbmeta
    vb = os.path.join(out, 'vbmeta.img')
    cmd = ['make_vbmeta_image', '--output', vb, '--key', K4096, '--algorithm', 'SHA256_RSA4096',
           '--rollback_index', rb[0], '--flags', 0 if verity else 1, '--padding_size', VBMETA_PAD]
    pk['recovery'] = rec_key
    for n, (loc, key) in chains_keys.items():
        cmd += ['--chain_partition', f'{n}:{loc}:{pk["recovery" if n == "recovery" else key]}']
    for n in VBMETA_HASH + VBMETA_TREE:
        cmd += ['--include_descriptors_from_image', os.path.join(out, f'{n}.img')]
    avbtool(*cmd)

    # 7. self check: follow the whole chain (recovery / pvmfw = the device's)
    print('  自检 avbtool verify_image --follow_chain_partitions …', flush=True)
    vdir = os.path.join(work, 'verify')
    os.makedirs(vdir, exist_ok=True)
    for f in glob.glob(os.path.join(out, '*.img')):
        dst = os.path.join(vdir, os.path.basename(f))
        if not os.path.exists(dst):
            os.symlink(f, dst)
    for n in ('recovery', 'pvmfw'):
        dst = os.path.join(vdir, f'{n}.img')
        if not os.path.exists(dst):
            os.symlink(os.path.abspath(b(n)), dst)
    # avbtool 1.3.0 passes --key on to the chained vbmeta_system as well, so: follow the chain without --key
    # (every image is checked against its embedded key, the chained ones against --expected_chain_partition),
    # then check that vbmeta's own embedded key is testkey_rsa4096.
    top = info(os.path.join(vdir, 'vbmeta.img'))['text']
    if f'Public key (sha1):        {TESTKEY4096_SHA1}' not in top:
        raise SourceError('vbmeta 内嵌的公钥不是 testkey_rsa4096')
    cmd = ['verify_image', '--image', os.path.join(vdir, 'vbmeta.img'), '--follow_chain_partitions']
    for n, (loc, key) in chains_keys.items():
        cmd += ['--expected_chain_partition', f'{n}:{loc}:{pk["recovery" if n == "recovery" else key]}']
    v = avbtool(*cmd)
    bad = [l for l in v.splitlines() if 'ERROR' in l or 'mismatch' in l.lower()]
    if bad:
        raise SourceError('自检失败：' + '; '.join(bad[:5]))
    # verify_image checks every chained image against its own embedded key only, not against the key in the chain
    # descriptor: compare the two here (what the bootloader does)
    with open(os.path.join(vdir, 'vbmeta.img'), 'rb') as f:
        top_v = avb.parse_vbmeta(avb.find_vbmeta(f.read()))
    for c in top_v['chains']:
        with open(os.path.join(vdir, f'{c["partition"]}.img'), 'rb') as f:
            img_vb = avb.find_vbmeta(f.read())
        own = avb.parse_vbmeta(img_vb)['key'] if img_vb else None
        if not own or not c['key'] or own['sha1'] != c['key']['sha1']:
            raise SourceError(f'自检失败：vbmeta 里 {c["partition"]} 链的公钥和 {c["partition"]} 自己的签名公钥不一致')
    res['checks'].append('vbmeta 每条链的公钥 = 被链分区自己的签名公钥（boot、recovery、vbmeta_system）')
    res['checks'].append(f'avbtool verify_image --follow_chain_partitions 通过（{len(v.splitlines())} 行）')
    res['verify'] = v.splitlines()
    for n, want_rb in ((vb, rb[0]), (vs, rb[2]), (boot, rb[3])):
        got = info(n)['rollback']
        if got != want_rb:
            raise SourceError(f'{os.path.basename(n)} 回滚索引 {got} ≠ 设备 {want_rb}')
    res['checks'].append(f'回滚索引：vbmeta {rb[0]}、vbmeta_system {rb[2]}、boot {rb[3]}（= 设备当前值）')

    shutil.rmtree(work)
    res['images'] = {os.path.basename(f)[:-4]: {'bytes': os.path.getsize(f), 'sha256': file_sha256(f)}
                     for f in sorted(glob.glob(os.path.join(out, '*.img')))}
    res['created'] = time.strftime('%Y-%m-%dT%H:%M:%S%z')
    with open(os.path.join(out, 'bootchain.json'), 'w') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    return res


def report(out, res):
    print('\n==== 启动链 ====')
    for n, i in res['images'].items():
        print(f'{n:14} {i["bytes"] / 2**20:9.1f} MiB  sha256 {i["sha256"][:16]}…')
    for c in res['checks']:
        print(f'✓ {c}')
    if not res['verity']:
        print('⚠ vbmeta flags=1：dm-verity 关闭（备用方案）')
    print(f'\n✅ {out}')
    return True
