"""Assemble a kit release from the CI-built assets.

  python3 kit/toolchain/assemble.py <tag> <assets-dir> <out-dir> [--repo lich-wang/tb710fu-hyperos]

Writes kit/deps.lock.json (address, size, sha256 of each "release" asset of kit/deps.json) and kit/bootstrap.txt
(the runtime the launchers fetch with curl), then packs the repository at HEAD (git archive) plus those two files
and COMMIT into <out-dir>/TB710FU-flashkit-<tag>.zip, launchers at the top. The asset files are copied next to it.

Per platform it also builds the full package TB710FU-flashkit-<tag>-<platform>.zip: the same tree with every
redistributable dependency of kit/deps.json already unpacked into runtime/<platform>/ and its install record
written (the launcher and the environment check accept them as installed). Only what may not be redistributed
(Google's SDK tools) is left for the environment check to download.
"""
import argparse, hashlib, io, json, os, shutil, stat, subprocess, sys, tempfile, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EPOCH = (2026, 1, 1, 0, 0, 0)


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('tag')
    ap.add_argument('assets')
    ap.add_argument('out')
    ap.add_argument('--repo', default='lich-wang/tb710fu-hyperos')
    a = ap.parse_args()
    base = f'https://github.com/{a.repo}/releases/download/{a.tag}/'
    deps = json.load(open(os.path.join(ROOT, 'kit', 'deps.json'), encoding='utf-8'))
    lock, boot = {'tag': a.tag, 'assets': {}}, []
    for plat, items in deps['platforms'].items():
        for it in items:
            if it.get('source') != 'release':
                continue
            p = os.path.join(a.assets, it['asset'])
            if not os.path.isfile(p):
                raise SystemExit(f'missing asset {it["asset"]}')
            entry = {'url': base + it['asset'], 'bytes': os.path.getsize(p), 'sha256': sha256(p)}
            lock['assets'][it['asset']] = entry
            if it.get('bootstrap'):
                boot.append(f'{plat} {entry["url"]} {entry["sha256"]} {entry["bytes"]}')
    os.makedirs(a.out, exist_ok=True)
    commit = subprocess.run(['git', '-C', ROOT, 'rev-parse', 'HEAD'], capture_output=True, text=True, check=True).stdout.strip()
    tree = subprocess.run(['git', '-C', ROOT, 'archive', '--format=zip', 'HEAD'], capture_output=True, check=True).stdout
    name = f'TB710FU-flashkit-{a.tag}'
    zpath = os.path.join(a.out, name + '.zip')
    def entry(path, mode, date_time=(2026, 1, 1, 0, 0, 0)):
        # git archive records Unix permissions only for executables; every entry gets explicit ones here, or
        # unzip on macOS / Linux would create directories and files with mode 0 (#108)
        zi = zipfile.ZipInfo(path, date_time=date_time)
        zi.create_system, zi.external_attr = 3, (mode << 16) | (0x10 if mode & 0o040000 else 0)
        zi.compress_type = zipfile.ZIP_DEFLATED
        return zi

    with zipfile.ZipFile(io.BytesIO(tree)) as src, zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
        for info in src.infolist():
            if info.is_dir():
                mode = 0o040755
            else:
                mode = 0o100755 if (info.external_attr >> 16) & 0o111 else 0o100644
            z.writestr(entry(f'{name}/{info.filename}', mode, info.date_time), src.read(info))
        z.writestr(entry(f'{name}/COMMIT', 0o100644), commit + '\n')
        z.writestr(entry(f'{name}/kit/VERSION', 0o100644), a.tag.lstrip('v') + '\n')
        z.writestr(entry(f'{name}/kit/deps.lock.json', 0o100644), json.dumps(lock, indent=2) + '\n')
        z.writestr(entry(f'{name}/kit/bootstrap.txt', 0o100644), '\n'.join(boot) + '\n')
        for launcher in ('flash-mac.command', 'flash-windows.cmd'):
            z.writestr(entry(f'{name}/{launcher}', 0o100755 if launcher.endswith('.command') else 0o100644),
                       src.read(f'kit/{launcher}'))
    with zipfile.ZipFile(zpath) as z:                   # nothing may come out unreadable
        bad = [i.filename for i in z.infolist() if not (i.external_attr >> 16) & 0o400]
        if bad:
            raise SystemExit(f'entries without permissions: {bad[:5]}')
    for plat, items in deps['platforms'].items():
        print(full_package(zpath, name, plat, items, lock, a.assets, a.out))
    for f in lock['assets']:
        shutil.copy2(os.path.join(a.assets, f), a.out)
    with open(os.path.join(a.out, 'SHA256SUMS'), 'w') as f:
        for n in sorted(os.listdir(a.out)):
            if n != 'SHA256SUMS':
                f.write(f'{sha256(os.path.join(a.out, n))}  {n}\n')
    print(zpath)


def fetch(it, cache):
    """An upstream archive of `it` in `cache`, checked against its size and sha256; downloaded with aria2c from the
    address and its mirrors (#120)."""
    os.makedirs(cache, exist_ok=True)
    name = it['url'].rsplit('/', 1)[-1].replace('%2B', '+')
    dest = os.path.join(cache, name)
    if not (os.path.isfile(dest) and os.path.getsize(dest) == it['bytes'] and sha256(dest) == it['sha256']):
        a = shutil.which('aria2c')
        if not a:
            raise SystemExit('aria2c is required to fetch the upstream dependencies')
        subprocess.run([a, '-c', '-x', '8', '-s', '8', '--max-tries=10', '--retry-wait=5', '--file-allocation=none',
                        '--auto-file-renaming=false', '--allow-overwrite=true', '--console-log-level=warn',
                        '--summary-interval=0', f'--checksum=sha-256={it["sha256"]}', '-d', cache, '-o', name,
                        it['url'], *it.get('mirrors', [])], check=False)
    if not (os.path.isfile(dest) and os.path.getsize(dest) == it['bytes'] and sha256(dest) == it['sha256']):
        raise SystemExit(f'could not fetch {it["id"]} ({it["url"]})')
    return dest


def zip_tree(stage, top, zpath):
    """Zip stage/top with real permissions; symbolic links stay links (macOS runtime and JRE use them)."""
    with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
        base = os.path.join(stage, top)
        for r, dirs, files in os.walk(base):
            dirs.sort()
            rel_dir = os.path.relpath(r, stage)
            zi = zipfile.ZipInfo(rel_dir.replace(os.sep, '/') + '/', date_time=EPOCH)
            zi.create_system, zi.external_attr = 3, (0o040755 << 16) | 0x10
            z.writestr(zi, b'')
            for n in sorted(files) + sorted(d for d in dirs if os.path.islink(os.path.join(r, d))):
                p = os.path.join(r, n)
                st = os.lstat(p)
                zi = zipfile.ZipInfo(os.path.relpath(p, stage).replace(os.sep, '/'), date_time=EPOCH)
                zi.create_system = 3
                if stat.S_ISLNK(st.st_mode):
                    zi.external_attr = (stat.S_IFLNK | 0o777) << 16
                    z.writestr(zi, os.readlink(p))
                else:
                    zi.external_attr = (stat.S_IFREG | (0o755 if st.st_mode & 0o111 else 0o644)) << 16
                    zi.compress_type = zipfile.ZIP_DEFLATED
                    with open(p, 'rb') as f:
                        z.writestr(zi, f.read())
            dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(r, d))]


def full_package(small_zip, name, plat, items, lock, assets, out):
    """TB710FU-flashkit-<tag>-<plat>.zip: the small package plus every redistributable dependency pre-installed."""
    sys.path.insert(0, os.path.join(ROOT, 'kit'))
    import envcheck
    top = f'{name}-{plat}'
    with tempfile.TemporaryDirectory() as t:
        stage = os.path.join(t, 'stage')
        with zipfile.ZipFile(small_zip) as z:
            for info in z.infolist():
                target = os.path.join(stage, top, info.filename.split('/', 1)[1])
                if info.is_dir():
                    os.makedirs(target, exist_ok=True)
                    continue
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with open(target, 'wb') as f:
                    f.write(z.read(info))
                os.chmod(target, (info.external_attr >> 16) & 0o777)
        rt = os.path.join(stage, top, 'runtime', plat)
        for it in items:
            if not it.get('redistributable'):
                continue
            it = dict(it)
            if it.get('source') == 'release':
                it.update(lock['assets'][it['asset']])
                archive = os.path.join(assets, it['asset'])
            else:
                archive = fetch(it, os.path.join(t, 'cache'))
            envcheck.install_archive(rt, it, archive)
            print(f'  {plat}: {it["id"]}')
        zpath = os.path.join(out, top + '.zip')
        zip_tree(stage, top, zpath)
    return zpath


if __name__ == '__main__':
    main()
