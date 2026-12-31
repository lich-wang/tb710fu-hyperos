"""Build the kit's runtime asset on the platform it is for (CI: macos-15 / windows-latest).

  python/   python-build-standalone CPython 3.12.15 (20261020), with edlclient from bkerler/edl at the commit
            this project verified (tools/tb/sources.py EDL_COMMIT) and its dependencies (requirements-edl.txt,
            installed with --require-hashes); edl's own loader collection is left out
  macOS:    bin/aria2c and lib/libusb-1.0.dylib from macos-build.sh (--extra <its runtime output>)
  Windows:  bin/aria2c.exe, the official aria2 1.37.0 Windows build (native TLS; #120), and bin/7zr.exe, the
            official standalone 7-Zip 26.04 for .7z archives (restore-stock unpacks Lenovo's package; #271)

Usage: python3 runtime-build.py <macos-arm64|windows-x64> <output archive> [--extra DIR]
Needs git (pip installs edl from its git commit, which also records the commit for `doctor`).
"""
import argparse, hashlib, os, shutil, subprocess, sys, tarfile, tempfile, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
EDL = 'git+https://github.com/bkerler/edl@1cda1a616748d608667b2d13b73a28d3197ceb45'
PBS = 'https://github.com/astral-sh/python-build-standalone/releases/download/20261020/'
ARIA2_WIN = ('https://github.com/aria2/aria2/releases/download/release-1.37.0/aria2-1.37.0-win-64bit-build1.zip',
             '67d015301eef0b612191212d564c5bb0a14b5b9c4796b76454276a4d28d9b288')
# 7zr.exe reads .7z only (AES-encrypted ones included), which is all restore-stock needs; same bytes as 7-zip.org/a/7zr.exe
SEVENZR_WIN = ('https://github.com/ip7z/7zip/releases/download/26.04/7zr.exe',
               '256feca8e274e5da655e2a284fabafd9f554365eb164862089dacd4e8276d282')
SEVENZR_LICENSE = ('https://raw.githubusercontent.com/ip7z/7zip/26.04/DOC/License.txt',
                   'dac8389b6bc39339537bc351772106afe7951cb242cdf03e855b67c3a683deb1')
PYTHON = {
    'macos-arm64': ('cpython-3.12.15%2B20261020-aarch64-apple-darwin-install_only.tar.gz',
                    '921fc822416bbad146b026d2051dbfe08338ce4144ced64c56afd899a4351752'),
    'windows-x64': ('cpython-3.12.15%2B20261020-x86_64-pc-windows-msvc-install_only.tar.gz',
                    '5e7d27ae6181fcf1f992c5a221b8fa7a320e7fd576c476434886292ccf2e20fb'),
}


def fetch(url, sha, dest):
    with urllib.request.urlopen(url, timeout=120) as r, open(dest, 'wb') as f:
        shutil.copyfileobj(r, f, 1 << 20)
    got = hashlib.sha256(open(dest, 'rb').read()).hexdigest()
    if got != sha:
        raise SystemExit(f'sha256 mismatch for {url}: {got}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('platform', choices=sorted(PYTHON))
    ap.add_argument('output')
    ap.add_argument('--extra')
    a = ap.parse_args()
    out = tempfile.mkdtemp()
    name, sha = PYTHON[a.platform]
    tgz = os.path.join(out, 'python.tar.gz')
    fetch(PBS + name, sha, tgz)
    with tarfile.open(tgz) as t:
        # -> out/python ('data' filter where this Python has it, 3.12+ and recent 3.8-3.11 patch releases)
        t.extractall(out, **({'filter': 'data'} if hasattr(tarfile, 'data_filter') else {}))
    os.remove(tgz)
    py = os.path.join(out, 'python', 'python.exe' if a.platform.startswith('windows') else 'bin/python3')
    pip = [py, '-E', '-s', '-m', 'pip', 'install', '--disable-pip-version-check', '--no-cache-dir', '--no-warn-script-location']
    subprocess.run(pip + ['--require-hashes', '-r', os.path.join(HERE, 'requirements-edl.txt')], check=True)
    subprocess.run(pip + ['--no-deps', EDL], check=True)
    subprocess.run([py, '-E', '-s', '-c', 'import edlclient, usb, serial; print("edlclient ok")'], check=True)
    # edl's bundled collection of third-party firehose loaders (~300 MB): never used (tb710fu.py always passes
    # --loader with the Lenovo loader in firmware/) and not ours to redistribute. The directory stays, empty.
    site = os.path.join(out, 'python', 'Lib' if a.platform.startswith('windows') else 'lib/python3.12', 'site-packages')
    loaders = os.path.join(site, 'Loaders')
    if os.path.isdir(loaders):
        shutil.rmtree(loaders)
        os.makedirs(loaders)
    if a.platform == 'windows-x64':
        z = os.path.join(out, 'aria2.zip')
        fetch(*ARIA2_WIN, z)
        os.makedirs(os.path.join(out, 'bin'))
        with zipfile.ZipFile(z) as zf:
            for member, target in (('aria2-1.37.0-win-64bit-build1/aria2c.exe', 'aria2c.exe'),
                                   ('aria2-1.37.0-win-64bit-build1/COPYING', 'ARIA2-COPYING')):
                with zf.open(member) as src, open(os.path.join(out, 'bin', target), 'wb') as dst:
                    shutil.copyfileobj(src, dst)
        os.remove(z)
        fetch(*SEVENZR_WIN, os.path.join(out, 'bin', '7zr.exe'))
        fetch(*SEVENZR_LICENSE, os.path.join(out, 'bin', '7ZIP-LICENSE.txt'))
    if a.platform == 'macos-arm64':
        if not a.extra:
            raise SystemExit('--extra <macos-build.sh runtime output> is required on macOS')
        for d in ('bin', 'lib'):
            shutil.copytree(os.path.join(a.extra, d), os.path.join(out, d))
    for junk in ('__pycache__',):
        for r, dirs, _ in os.walk(out):
            if junk in dirs:
                shutil.rmtree(os.path.join(r, junk))
                dirs.remove(junk)
    if a.output.endswith('.zip'):
        with zipfile.ZipFile(a.output, 'w', zipfile.ZIP_DEFLATED) as z:
            for r, _, files in os.walk(out):
                for f in sorted(files):
                    p = os.path.join(r, f)
                    z.write(p, os.path.relpath(p, out))
    else:
        with tarfile.open(a.output, 'w:gz') as t:
            for n in sorted(os.listdir(out)):
                t.add(os.path.join(out, n), n)
    shutil.rmtree(out)
    print(a.output, hashlib.sha256(open(a.output, 'rb').read()).hexdigest(), os.path.getsize(a.output))


if __name__ == '__main__':
    main()
