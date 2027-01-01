#!/usr/bin/env python3
"""TB710FU: Xiaomi HyperOS from official sources on a locked bootloader.

  tb710fu.py doctor [--usb]            is this computer ready (tools, downloads, disk, gh, USB); --usb: practise 9008
  tb710fu.py check                     9008 (default): read-only check of the connected tablet
  tb710fu.py check --adb               same over adb (needs root: Magisk, allow Shell)
  tb710fu.py check FILE|DIR|ZIP|7Z...  offline: abl / vbmeta of an official package or of dumped images
  tb710fu.py backup                    9008: full read-only backup (GPT + all but userdata and non-super partitions of 4 GiB or more), resumable
  tb710fu.py pull                      Lenovo stock parts for the build, from a full backup of the tablet
  tb710fu.py pull --package ZIP|7Z|DIR  ... or from an official Lenovo 9008 package
  tb710fu.py import OTA.zip            Xiaomi Pad 8 (yupei) parts from the official Xiaomi full OTA package
  tb710fu.py vendor                    vendor side of the new super from the Lenovo stock parts (docs/porting.md)
  tb710fu.py framework                 system, system_ext, product from the imported Xiaomi images (docs/porting.md)
  tb710fu.py bootchain                 boot chain + verity footers, test-key signed at the device's rollback indexes
  tb710fu.py abl [SOURCE]              only for the stock ZUXOS 1.5.04.495 ABL: the CN 17.0.04.279 ABL that replaces it,
                                       the repository copy by default (or from the official Lenovo CN 279 9008
                                       package / an abl image), checked; package does this by itself
  tb710fu.py package                   flash package for this tablet (super with / without Find Device + manifest)
  tb710fu.py flash [--stage first|after-setup|upgrade|system|adopt]   9008: write the package (asks first; reads every write back)
  tb710fu.py restore                   9008: write the boot chain and super back from the tablet's own backup
  tb710fu.py restore-stock             9008: back to Lenovo's stock ZUXOS 1.5.04.495 (also needs the tablet's full backup)
  tb710fu.py report                    text for the flash report issue (versions, ABL, package; read only)
  tb710fu.py clean [--dry-run]         delete the build intermediates (work/build, unpacked Xiaomi images) once the package is built

The check answers whether the tablet's bootloader (ABL) trusts the public AOSP test key, and writes the
device profile (work/device/latest.json: slot, rollback indexes, super layout, firmware fingerprint) that
the later steps (pull / build / flash) use. Only flash and restore write to the device, and only after the
user confirms the printed plan.

Options: --loader FILE (9008 firehose programmer; default work/firehose/*, else the repository copy), --serial (adb), --no-firmware
(skip the firmware fingerprint, faster), --no-reset (stay in 9008 afterwards).
Python 3.8+, standard library only; 9008 needs bkerler/edl at sources.EDL_COMMIT (see docs/testing.md, or $EDL).
"""
import argparse, json, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tb import abl, backup, bootchain, check, clean, debloat, doctor, flash, framework, lenovo, package, report, sources, stock, vendor, xiaomi  # noqa: E402


def cmd_check(a):
    if a.paths:
        for p in a.paths:
            if not os.path.exists(p):
                sys.exit(f'{p}: 不存在')
        return 0 if check.check_files(a.paths) else 1
    src = None
    try:
        if a.adb:
            src = sources.AdbSource(a.serial)
        else:
            os.makedirs(os.path.join(sources.WORK, 'device'), exist_ok=True)
            log = os.path.join(sources.WORK, 'device', f'edl-{time.strftime("%Y%m%d-%H%M%S")}.log')
            loader = sources.find_loader(a.loader)
            print(f'9008 只读检查（加载器 {loader}，日志 {log}）…', flush=True)
            src = sources.EdlSource(loader, log)
        prof = check.run_check(src, firmware=not a.no_firmware)
        path = check.save(prof)
        check.report(prof)
        print(f'\n设备档案：{path}')
    except sources.SourceError as e:
        print(f'\n{e}', file=sys.stderr)
        prof = None
    finally:
        # leave 9008 even when the check failed half way, unless asked to stay
        if src is not None and src.kind == 'edl' and not a.no_reset:
            try:
                src.reset()
                print('已让平板退出 9008 重启。')
            except sources.SourceError as e:
                print(f'复位失败（拔线长按电源键重启即可）：{e}')
    if prof is None:
        return 1
    return 0 if prof['ok'] else 1


def edl_source(a):
    os.makedirs(os.path.join(sources.WORK, 'device'), exist_ok=True)
    log = os.path.join(sources.WORK, 'device', f'edl-{time.strftime("%Y%m%d-%H%M%S")}.log')
    loader = sources.find_loader(a.loader)
    print(f'9008（加载器 {loader}，日志 {log}）…', flush=True)
    return sources.EdlSource(loader, log)


def reset(src, a):
    if src.kind == 'edl' and not a.no_reset:
        try:
            src.reset()
            print('已让平板退出 9008 重启。')
        except sources.SourceError as e:
            print(f'复位失败（拔线长按电源键重启即可）：{e}')


def do_backup(a, resume=True):
    src = edl_source(a)
    try:
        return backup.run(src, getattr(a, 'out', None), src.sahara.get('chip_serial'), resume=resume)
    finally:
        reset(src, a)


def cmd_backup(a):
    try:
        do_backup(a)
    except sources.SourceError as e:
        sys.exit(f'\n{e}')
    return 0


def cmd_pull(a):
    try:
        if a.package:
            prof = None
            pf = os.path.join(sources.WORK, 'device', 'latest.json')
            if os.path.exists(pf):
                prof = json.load(open(pf))
            out, info = lenovo.from_package(a.package, prof)
        else:
            bdir = a.backup or (None if a.new_backup else backup.latest())
            if not bdir:
                print('先做完整备份（只读，二十多 GB，要十几分钟到半小时）。')
                bdir = do_backup(a, resume=not a.new_backup)
            st = backup.load(bdir)
            out, info = lenovo.from_backup(bdir, st)
    except sources.SourceError as e:
        sys.exit(f'\n{e}')
    ok = lenovo.report(out, info)
    if not ok and not a.package and not info.get('partitions', {}).get('vendor', {}).get('ours'):
        print('\n平板上的系统已经不是联想原厂：用联想官方 9008 包取件：tb710fu.py pull --package 包.zip')
    return 0 if ok else 1


def cmd_import(a):
    try:
        out, info = xiaomi.import_ota(a.ota, force=a.force)
    except sources.SourceError as e:
        sys.exit(f'\n{e}')
    return 0 if xiaomi.report(out, info) else 1


def cmd_vendor(a):
    try:
        out, res = vendor.build(a.lenovo)
    except sources.SourceError as e:
        sys.exit(f'\n{e}')
    return 0 if vendor.report(out, res) else 1


def cmd_framework(a):
    try:
        out, res = framework.build(a.xiaomi, keep_finddevice=not a.no_finddevice, debug=a.debug, face_apk=a.face_apk,
                                   with_face=not a.no_face, trim=debloat.parse(a.debloat), edge_apk=a.edge_apk,
                                   chrome_apk=a.chrome_apk)
    except sources.SourceError as e:
        sys.exit(f'\n{e}')
    return 0 if framework.report(out, res) else 1


def cmd_bootchain(a):
    try:
        out, res = bootchain.build(a.lenovo, a.vendor_dir, a.framework_dir, a.backup, a.profile, verity=not a.no_verity)
    except sources.SourceError as e:
        sys.exit(f'\n{e}')
    return 0 if bootchain.report(out, res) else 1


def latest_package():
    import glob
    c = sorted(glob.glob(os.path.join(sources.WORK, 'out', '*', 'manifest.json')), key=os.path.getmtime)
    return os.path.dirname(c[-1]) if c else None


def write_cmd(a, fn):
    """9008 session for flash / restore: reset only after success (a failed write leaves the tablet in 9008)."""
    src, ok = None, False
    try:
        src = edl_source(a)
        ok = fn(src)
    except sources.SourceError as e:
        print(f'\n❌ {e}', file=sys.stderr)
        if src is not None:
            print('平板留在 9008（没有复位）。', file=sys.stderr)
        return 1
    if ok or a.dry_run:
        # a dry run resets too: the next run must start from a fresh 9008 so the chip serial can be read again
        reset(src, a)
    return 0


def cmd_flash(a):
    pkg = a.package or latest_package()
    if not pkg:
        print('没有刷机包：先跑 tb710fu.py package', file=sys.stderr)
        return 1
    pkg = os.path.abspath(pkg)                      # edl runs elsewhere: a relative path would not be found
    return write_cmd(a, lambda src: flash.run(src, pkg, a.stage, a.backup, a.dry_run, variant=a.variant))


def cmd_restore(a):
    return write_cmd(a, lambda src: flash.restore(src, a.backup, dry_run=a.dry_run))


def cmd_restore_stock(a):
    return write_cmd(a, lambda src: stock.run(src, a.package, dry_run=a.dry_run, slot_b=a.slot_b, backup_dir=a.backup))


def cmd_package(a):
    try:
        out, m = package.build(a.find, a.nofind, allow_debug=a.allow_debug)
    except sources.SourceError as e:
        sys.exit(f'\n{e}')
    return 0 if package.report(out, m) else 1


def cmd_clean(a):
    try:
        return 0 if clean.run(a.dry_run) else 1
    except sources.SourceError as e:
        print(f'\n{e}', file=sys.stderr)
        return 1


def cmd_abl(a):
    try:
        path, info = abl.resolve(a.source)
    except sources.SourceError as e:
        print(f'\n{e}', file=sys.stderr)
        return 1
    return 0 if abl.report(path, info) else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('check', help='检查平板（或固件文件）是否信任 AOSP 测试密钥，生成设备档案')
    c.add_argument('paths', nargs='*', help='离线检查：固件文件夹 / .zip / .7z / 镜像文件')
    c.add_argument('--adb', action='store_true', help='用 adb（需要 root）而不是 9008')
    c.add_argument('--serial', default=os.environ.get('ANDROID_SERIAL'), help='adb 序列号')
    c.add_argument('--loader', help='9008 firehose 加载器')
    c.add_argument('--no-firmware', action='store_true', help='不读底层固件做指纹（更快）')
    c.add_argument('--no-reset', action='store_true', help='检查完留在 9008')
    b = sub.add_parser('backup', help='9008 完整只读备份（GPT + 所有分区，不含 userdata 和 4 GiB 及以上的非 super 分区），断了可以接着读')
    b.add_argument('--out', help='备份目录（默认 work/backup/<芯片序列号>-<时间>，有没备份完的会接着读）')
    b.add_argument('--loader', help='9008 firehose 加载器')
    b.add_argument('--no-reset', action='store_true', help='备份完留在 9008')
    p = sub.add_parser('pull', help='取出构建要用的联想原厂组件（从平板的完整备份，或联想官方包）')
    p.add_argument('--package', help='联想官方 9008 包（.zip / .7z / 解压后的文件夹）')
    p.add_argument('--backup', help='用这个备份目录（默认最新的完整备份；没有就先备份）')
    p.add_argument('--new-backup', action='store_true', help='不用已有备份，重新备份')
    p.add_argument('--out', help=argparse.SUPPRESS)
    p.add_argument('--loader', help='9008 firehose 加载器')
    p.add_argument('--no-reset', action='store_true', help='备份完留在 9008')
    i = sub.add_parser('import', help='导入小米平板 8（yupei）官方全量 OTA 包')
    i.add_argument('ota', help='yupei-ota_full-*.zip')
    i.add_argument('--force', action='store_true', help='允许没验证过的版本')
    v = sub.add_parser('vendor', help='用联想原厂组件构建 vendor 侧（vendor 改 fstab，odm/dlkm 原样）')
    v.add_argument('--lenovo', help='pull 的输出目录（默认最新的）')
    f = sub.add_parser('framework', help='用小米官方组件构建 system / system_ext / product')
    f.add_argument('--xiaomi', help='import 的输出目录（默认最新的）')
    f.add_argument('--no-finddevice', action='store_true',
                   help='去掉"查找设备"：清数据后第一次开机向导用（否则激活检查过不去）')
    f.add_argument('--debug', action='store_true', help='调试版：开机就有免授权 adb')
    f.add_argument('--face-apk', help='小米软件人脸解锁 APK 的本地文件（默认自动从小米官方包或本项目 Release 下载，按 sha256 核对）')
    f.add_argument('--no-face', action='store_true', help='不启用人脸解锁（隐藏设置里的入口）')
    f.add_argument('--debloat', nargs='?', const='default', metavar='组',
                   help='精简预装应用（默认不精简）。只写 --debloat = 默认几组；也可写组名列表，'
                        '如 --debloat=default,+games 或 --debloat=-xiaoai（带 - 时要用等号）。组：' + '、'.join(
                            n + ('（默认）' if n in debloat.DEFAULT else '') for n in debloat.NAMES)
                        + '；每组删什么见 docs/porting.md「可选精简」')
    browsers = f.add_mutually_exclusive_group()
    browsers.add_argument('--edge-apk', help='用这个 Microsoft Edge APK（com.microsoft.emmx，arm64，微软签名）替换小米浏览器')
    browsers.add_argument('--chrome-apk', help='用完整 Chrome APK 或平铺分包 APKS（com.android.chrome，仅 arm64，固定签名）替换小米浏览器')
    c = sub.add_parser('bootchain', help='启动链 + 各分区 verity，按设备回滚索引用测试密钥签名')
    c.add_argument('--lenovo', help='pull 的输出目录（默认最新）')
    c.add_argument('--vendor-dir', help='vendor 的输出目录（默认最新）')
    c.add_argument('--framework-dir', help='framework 的输出目录（默认最新）')
    c.add_argument('--backup', help='设备完整备份（默认最新）')
    c.add_argument('--profile', help='设备档案（默认 work/device/latest.json）')
    c.add_argument('--no-verity', action='store_true', help='vbmeta flags=1，关闭 dm-verity（备用方案）')
    l = sub.add_parser('abl', help='设备 abl 是联想原厂的（495、519 等）时：准备替换用的 CN 17.0.04.279 abl（只读，不连设备；package 会自动做）')
    l.add_argument('source', nargs='?', default=None,
                   help='不写就用仓库自带的 firmware/lenovo-cn-279/abl.elf；也可以是联想官方 CN 17.0.04.279 线刷包'
                        '（.7z / .zip / 文件夹）或 abl 镜像')
    k = sub.add_parser('package', help='打成这台平板的刷机包（带/不带查找设备两个 super + manifest）')
    k.add_argument('--find', help='带查找设备的 bootchain 输出目录（默认最新）')
    k.add_argument('--nofind', help='不带查找设备的 bootchain 输出目录（默认最新）')
    k.add_argument('--allow-debug', action='store_true',
                   help='允许调试版框架（framework --debug：adb 免授权，只用于排查启动问题）')
    for name, helptext in (('flash', '9008 写入刷机包（先列计划、要确认，每次写入都读回核对）'),
                           ('restore', '9008 用这台平板自己的完整备份写回启动链和 super')):
        w = sub.add_parser(name, help=helptext)
        if name == 'flash':
            w.add_argument('--stage', choices=('first', 'after-setup', 'upgrade', 'system', 'adopt'), default='first',
                           help='first：启动链 + 不带查找设备的 super + 清数据；after-setup：开机向导之后换带查找设备的 super；'
                                'upgrade：已刷好的平板换新版本 / 新修复，不清数据；'
                                'system：装了 ArmadaOS Freedom 时只换安卓系统（super + 重签的 vbmeta_system，不碰启动链）；'
                                'adopt：本项目刷好、但这台电脑上没有刷入记录的平板（换了电脑或工作区），只读核对后补记录，之后用 upgrade')
            w.add_argument('--package', help='刷机包目录（默认 work/out 里最新的）')
            w.add_argument('--variant', choices=('find', 'nofind'),
                           help='只用于 --stage system：带 / 不带查找设备（默认按上次刷入的记录）。清过数据要重走开机向导时先用 '
                                'nofind（带查找设备的 super 会让向导卡在查找设备一步），向导完成后再用 find')
        w.add_argument('--backup', help='设备完整备份（默认这台平板最新的一份）')
        w.add_argument('--loader', help='9008 firehose 加载器')
        w.add_argument('--dry-run', action='store_true', help='连上平板做完所有检查、打印计划，不写入（之后复位）')
        w.add_argument('--no-reset', action='store_true', help='写完留在 9008')
    r = sub.add_parser('restore-stock', help='9008 恢复成联想官方原厂 495（要先有这台平板的完整备份；不写唯一数据分区，会清空数据）')
    r.add_argument('--package', help='已经下载好的 TB710_ZUXOS_1.5.04.495_Tool.7z（默认下载到 work/stock/）')
    r.add_argument('--loader', help='9008 firehose 加载器')
    r.add_argument('--dry-run', action='store_true', help='连上平板做完所有检查、打印计划，不写入（之后复位）')
    r.add_argument('--backup', help='这台平板的完整备份目录（默认最新的一份）')
    r.add_argument('--slot-b', action='store_true',
                   help='只把 B 槽（底层固件 + 启动链）也写成原厂；分区表要已是原厂的，不清数据')
    r.add_argument('--no-reset', action='store_true', help='写完留在 9008')
    d = sub.add_parser('doctor', help='刷机前的环境检查：工具、下载、磁盘、GitHub CLI、USB；--usb 练习手动进 9008 并测试通信')
    d.add_argument('--usb', action='store_true', help='引导手动进 9008，只读测试 edl 通信后复位')
    d.add_argument('--verify-downloads', action='store_true', help='校验小米底包的 md5（10 GB，要一会儿）')
    d.add_argument('--loader', help='9008 firehose 加载器')
    sub.add_parser('report', help='生成刷机报告要贴的信息（原版本、ABL 状态、刷入的版本；只读，不连设备）')
    cl = sub.add_parser('clean', help='删除构建中间产物（work/build、导入解出的小米镜像），刷机包和联想组件保留；下次构建重新生成')
    cl.add_argument('--dry-run', action='store_true', help='只列出要删的目录和大小')
    a = ap.parse_args()
    return {'check': cmd_check, 'abl': cmd_abl, 'backup': cmd_backup, 'pull': cmd_pull, 'import': cmd_import,
            'vendor': cmd_vendor, 'framework': cmd_framework, 'bootchain': cmd_bootchain,
            'package': cmd_package, 'flash': cmd_flash, 'restore': cmd_restore, 'restore-stock': cmd_restore_stock,
            'report': lambda a: 0 if report.run() else 1,
            'clean': cmd_clean,
            'doctor': lambda a: 0 if doctor.run(a.usb, a.verify_downloads, a.loader) else 1}[a.cmd](a)


if __name__ == '__main__':
    sys.exit(main())
