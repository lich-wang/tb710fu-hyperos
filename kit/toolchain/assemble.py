"""Assemble a kit release from the CI-built assets.

  python3 kit/toolchain/assemble.py <tag> <assets-dir> <out-dir> [--repo lich-wang/tb710fu-hyperos]

Writes kit/deps.lock.json (address, size, sha256 of each "release" asset of kit/deps.json) and kit/bootstrap.txt
(the runtime the launchers fetch with curl), then packs the repository at HEAD (git archive) plus those two files
and COMMIT into <out-dir>/TB710FU-flashkit-<tag>.zip, launchers at the top. The asset files are copied next to it.
"""
import argparse, hashlib, io, json, os, shutil, subprocess, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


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
    with zipfile.ZipFile(io.BytesIO(tree)) as src, zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
        for info in src.infolist():
            out = zipfile.ZipInfo(f'{name}/{info.filename}', date_time=info.date_time)
            out.external_attr, out.compress_type = info.external_attr, zipfile.ZIP_DEFLATED
            z.writestr(out, src.read(info))
        z.writestr(f'{name}/COMMIT', commit + '\n')
        z.writestr(f'{name}/kit/VERSION', a.tag.lstrip('v') + '\n')
        z.writestr(f'{name}/kit/deps.lock.json', json.dumps(lock, indent=2) + '\n')
        z.writestr(f'{name}/kit/bootstrap.txt', '\n'.join(boot) + '\n')
        for launcher in ('flash-mac.command', 'flash-windows.cmd'):
            data = src.read(f'kit/{launcher}')
            zi = zipfile.ZipInfo(f'{name}/{launcher}', date_time=(2026, 1, 1, 0, 0, 0))
            zi.external_attr = (0o100755 if launcher.endswith('.command') else 0o100644) << 16
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, data)
    for f in lock['assets']:
        shutil.copy2(os.path.join(a.assets, f), a.out)
    with open(os.path.join(a.out, 'SHA256SUMS'), 'w') as f:
        for n in sorted(os.listdir(a.out)):
            if n != 'SHA256SUMS':
                f.write(f'{sha256(os.path.join(a.out, n))}  {n}\n')
    print(zpath)


if __name__ == '__main__':
    main()
