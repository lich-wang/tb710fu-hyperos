"""Run by the kit inside the build environment (Platform.build_command): are all build tools reachable there?

Prints one line per tool and exits 1 when anything is missing. Only the standard library: it runs under the kit's
Python on macOS and under Cygwin's Python on Windows.
"""
import shutil, subprocess, sys

TOOLS = [('mkfs.erofs', ['--version']), ('fsck.erofs', ['--version']), ('debugfs', ['-V']), ('e2fsck', ['-V']),
         ('resize2fs', None), ('dumpe2fs', ['-V']), ('lz4', ['--version']), ('zstd', ['--version']),
         ('openssl', ['version']), ('java', ['-version']), ('apktool', ['--version']), ('zipalign', None),
         ('apksigner', ['--version'])]


def main():
    bad = 0
    for name, args in TOOLS:
        p = shutil.which(name)
        if not p:
            print(f'✗ {name}：找不到')
            bad += 1
            continue
        ver = ''
        if args:
            try:
                r = subprocess.run([p, *args], capture_output=True, text=True, timeout=60)
                ver = ((r.stdout or '') + (r.stderr or '')).strip().splitlines()[0][:70] if (r.stdout or r.stderr) else ''
            except (OSError, subprocess.SubprocessError, IndexError) as e:
                ver = f'（运行失败：{e}）'
                bad += 1
        print(f'✓ {name}  {ver}')
    print('构建工具齐全' if not bad else f'✗ 有 {bad} 项构建工具不可用')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
