"""clean: delete the build's intermediate products once the flash package is built (#221).

flash reads only work/out; the intermediates are rebuilt by the next build anyway (a new Xiaomi version or a new
release of this project changes all of them):
  work/build/    vendor, framework (with / without Find Device) and boot chain, about 40 GB per Xiaomi version
  work/xiaomi/*/ the images import unpacked from the Xiaomi OTA (about 11 GB per version; the OTA zip stays)
Kept: work/lenovo (the Lenovo stock parts: once the tablet runs this project's system they can only be taken again
from an official Lenovo package), work/backup, work/out, work/device, work/flash, the downloads in work/.
"""
import os, shutil

from .sources import WORK, SourceError

TARGETS = (('build', '构建中间产物（vendor、framework、启动链）'),
           ('xiaomi', '导入时解出的小米镜像（小米 OTA zip 保留）'))


def _usage(path):
    """Bytes the tree takes on disk (allocated blocks where the platform reports them, else file sizes)."""
    total = 0
    for root, dirs, files in os.walk(path):
        for n in files:
            try:
                st = os.lstat(os.path.join(root, n))
            except OSError:
                continue
            total += st.st_blocks * 512 if hasattr(st, 'st_blocks') else st.st_size
    return total


def plan():
    """[(path, description, bytes)] to delete; SourceError for a target that is not a plain directory under WORK."""
    out = []
    for name, text in TARGETS:
        path = os.path.join(WORK, name)
        if not os.path.lexists(path):
            continue
        if os.path.islink(path) or not os.path.isdir(path):
            raise SourceError(f'{path} 不是普通目录（符号链接或文件），不清理：请手动处理')
        if name == 'xiaomi':
            for d in sorted(os.listdir(path)):
                p = os.path.join(path, d)
                if os.path.islink(p) or not os.path.isdir(p):
                    raise SourceError(f'{p} 不是普通目录（符号链接或文件），不清理：请手动处理')
                out.append((p, text, _usage(p)))
        else:
            out.append((path, text, _usage(path)))
    return out


def run(dry_run=False):
    items = plan()
    if not items:
        print('没有要清理的构建中间产物')
        return True
    total = sum(b for _, _, b in items)
    for path, text, b in items:
        print(f'  {b / 2**30:6.1f} GiB  {os.path.relpath(path, WORK)}  {text}')
    print(f'  {total / 2**30:6.1f} GiB  合计')
    print('保留：work/out（刷机包）、work/lenovo（联想原厂组件）、work/backup、下载的小米 / 联想包、刷入记录')
    if dry_run:
        print('（--dry-run：没有删除）')
        return True
    for path, _, _ in items:
        shutil.rmtree(path)
    print(f'✅ 已删除，腾出约 {total / 2**30:.0f} GiB。下次构建会从 import 起重新生成（多花几分钟到半小时）')
    return True
