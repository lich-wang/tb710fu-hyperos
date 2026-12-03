"""环境检查：把 kit/deps.json 里本平台的依赖下载到 runtime/<平台>/，核对大小和 sha256 后解压。

依赖都不进仓库。下载用 aria2c（多连接、断点续传）；aria2c 本身还没有时退回 Python 的 urllib。
每个依赖解压后在 runtime/<平台>/.installed/<id>.json 记下 sha256：清单变了（升级版本）就重新下载。
"release" 来源的条目（CI 构建的运行时、工具链）地址和 sha256 来自发布时生成的 kit/deps.lock.json。
"""
import hashlib, json, os, shutil, subprocess, sys, tarfile, time, urllib.request, zipfile

from platform_layer import KIT

DEPS = os.path.join(KIT, 'kit', 'deps.json')
LOCK = os.path.join(KIT, 'kit', 'deps.lock.json')
CACHE = os.path.join(KIT, 'downloads')


def load(plat_id):
    with open(DEPS, encoding='utf-8') as f:
        items = json.load(f)['platforms'][plat_id]
    lock = {}
    if os.path.isfile(LOCK):
        with open(LOCK, encoding='utf-8') as f:
            lock = json.load(f).get('assets', {})
    out = []
    for it in items:
        it = dict(it)
        if it.get('source') == 'release':
            got = lock.get(it['asset'])
            if got:
                it.update(url=got['url'], bytes=got['bytes'], sha256=got['sha256'])
        out.append(it)
    return out


def sha256(path, progress=None):
    h, done, size = hashlib.sha256(), 0, os.path.getsize(path)
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
            done += len(b)
            if progress:
                progress(done, size)
    return h.hexdigest()


def stamp_path(root, it):
    return os.path.join(root, '.installed', it['id'] + '.json')


def installed(root, it):
    """Installed from this exact archive and everything it unpacked still there."""
    try:
        with open(stamp_path(root, it), encoding='utf-8') as f:
            st = json.load(f)
    except (OSError, ValueError):
        return False
    if st.get('sha256') != it.get('sha256'):
        return False
    dest = os.path.join(root, it['target']) if it.get('target') else root
    paths = st.get('paths')
    return bool(paths) and all(os.path.lexists(os.path.join(dest, n)) for n in paths)


def stamp_sha(root, it):
    try:
        with open(stamp_path(root, it), encoding='utf-8') as f:
            return json.load(f).get('sha256')
    except (OSError, ValueError):
        return None


def status(root, items):
    """[(item, state)] with state ok / missing / unpinned (a release asset without a lock entry) / restart.

    The bootstrap item (the runtime this program runs in) belongs to the launcher, which installs and replaces it
    before starting Python; here it is only compared with the lock (restart = the launcher has to update it)."""
    out = []
    for it in items:
        if not it.get('sha256'):
            out.append((it, 'unpinned'))
        elif it.get('bootstrap'):
            out.append((it, 'ok' if stamp_sha(root, it) == it['sha256'] else 'restart'))
        else:
            out.append((it, 'ok' if installed(root, it) else 'missing'))
    return out


def aria2(root):
    for c in (os.path.join(root, 'bin', 'aria2c'), os.path.join(root, 'aria2', 'aria2c.exe'),
              os.path.join(root, 'cygwin', 'bin', 'aria2c.exe'), shutil.which('aria2c')):
        if c and os.path.isfile(c):
            return c
    return None


_ARIA2_FLAGS = {}


def aria2_flags(a):
    """Options every aria2c call adds. --async-dns=false makes a c-ares build use the system resolver (Cygwin's
    c-ares does not know the Windows DNS servers); builds without c-ares (the macOS one) do not have the option."""
    if a not in _ARIA2_FLAGS:
        try:
            out = subprocess.run([a, '--version'], capture_output=True, text=True, timeout=30).stdout
        except (OSError, subprocess.SubprocessError):
            out = ''
        _ARIA2_FLAGS[a] = ['--async-dns=false'] if 'Async DNS' in out else []
    return _ARIA2_FLAGS[a]


def download(it, root, say):
    """File of `it` in the download cache, complete and checked (downloads or resumes it)."""
    os.makedirs(CACHE, exist_ok=True)
    name = it.get('asset') or it['url'].rsplit('/', 1)[-1].replace('%2B', '+')
    dest = os.path.join(CACHE, name)
    if os.path.isfile(dest):
        if os.path.getsize(dest) == it['bytes'] and sha256(dest) == it['sha256']:
            return dest
        if os.path.getsize(dest) >= it['bytes'] or not os.path.exists(dest + '.aria2'):
            os.remove(dest)                 # an older version under the same name, or not resumable: start over
    a = aria2(root)
    urls = [it['url'], *it.get('mirrors', [])]         # one file, several sources, all held to the same sha256
    tries = 5
    for attempt in range(tries):
        if a:
            say(f'  aria2c 下载 {name}（{it["bytes"] / 2**20:.1f} MiB）')
            cmd = [a, *aria2_flags(a), '-c', '-x', '8', '-s', '8', '--max-tries=10', '--retry-wait=5', '--file-allocation=none',
                   '--auto-file-renaming=false', '--allow-overwrite=true', '--console-log-level=warn',
                   '--summary-interval=0', f'--checksum=sha-256={it["sha256"]}', '-d', CACHE, '-o', name, *urls]
            r = subprocess.run(cmd)
            ok = r.returncode == 0
        else:
            say(f'  下载 {name}（{it["bytes"] / 2**20:.1f} MiB，还没有 aria2c，用 Python 下载）')
            ok = any(urlget(u, dest, it['bytes'], say) for u in urls)
        if ok and os.path.isfile(dest) and os.path.getsize(dest) == it['bytes'] and sha256(dest) == it['sha256']:
            return dest
        if os.path.isfile(dest) and os.path.getsize(dest) >= it['bytes']:
            os.remove(dest)
        if attempt + 1 < tries:
            wait = 3 * 2 ** attempt                     # 3, 6, 12, 24 s: rides out short network trouble
            say(f'  {name} 没下载好，{wait} 秒后重试（{attempt + 1}/{tries}）')
            time.sleep(wait)
    raise RuntimeError(f'{name} 下载失败（试过 {", ".join(urls)}），检查网络后再选 e')


def urlget(url, dest, size, say):
    part = dest + '.part'
    have = os.path.getsize(part) if os.path.exists(part) else 0
    req = urllib.request.Request(url, headers={'User-Agent': 'tb710fu-kit', **({'Range': f'bytes={have}-'} if have else {})})
    try:
        with urllib.request.urlopen(req, timeout=60) as r, open(part, 'ab' if have and r.status == 206 else 'wb') as f:
            done = have if r.status == 206 else 0
            last = 0
            for b in iter(lambda: r.read(1 << 20), b''):
                f.write(b)
                done += len(b)
                if time.monotonic() - last > 2:
                    say(f'    {done / 2**20:.0f} / {size / 2**20:.0f} MiB')
                    last = time.monotonic()
        os.replace(part, dest)
        return True
    except OSError as e:
        say(f'    {e}')
        return False


def unpack(archive, dest, strip=False):
    """zip / tar.* into dest (strip: drop the one top-level directory of the archive). A plain file is copied in.
    Returns the top-level names it put into dest."""
    os.makedirs(dest, exist_ok=True)
    tmp = dest.rstrip('/\\') + '.unpack'
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    if archive.endswith('.zip'):
        with zipfile.ZipFile(archive) as z:
            for m in z.infolist():
                path = os.path.realpath(os.path.join(tmp, m.filename))
                if not path.startswith(os.path.realpath(tmp) + os.sep) and path != os.path.realpath(tmp):
                    raise RuntimeError(f'{archive} 里有越界路径 {m.filename}')
                z.extract(m, tmp)
                mode = m.external_attr >> 16
                if mode & 0o111 and os.name != 'nt':
                    os.chmod(path, os.stat(path).st_mode | 0o755)
    elif '.tar' in os.path.basename(archive):
        with tarfile.open(archive) as t:
            # 'data' filter where this Python has it (3.12+, recent 3.8-3.11): no absolute or escaping members
            t.extractall(tmp, **({'filter': 'data'} if hasattr(tarfile, 'data_filter') else {}))
    else:
        shutil.copy2(archive, os.path.join(tmp, os.path.basename(archive)))
    top = os.listdir(tmp)
    if strip and not (len(top) == 1 and os.path.isdir(os.path.join(tmp, top[0]))):
        raise RuntimeError(f'{archive} 不是只有一个顶层目录，和清单不符')
    src = os.path.join(tmp, top[0]) if strip else tmp
    names = sorted(os.listdir(src))
    for n in names:
        d = os.path.join(dest, n)
        if os.path.isdir(d) and not os.path.islink(d):
            shutil.rmtree(d)
        elif os.path.lexists(d):
            os.remove(d)
        shutil.move(os.path.join(src, n), d)
    shutil.rmtree(tmp, ignore_errors=True)
    return names


def install(root, it, say):
    f = download(it, root, say)
    say(f'  解压 {it["id"]} …')
    install_archive(root, it, f)
    say(f'  ✓ {it["what"]}')


def install_archive(root, it, f):
    """Unpack the checked archive `f` of item `it` under `root` and write its install record (also used by
    kit/toolchain/assemble.py to pre-install the full release packages)."""
    dest = os.path.join(root, it['target']) if it.get('target') else root
    try:
        os.remove(stamp_path(root, it))                 # until the new unpack is complete
    except OSError:
        pass
    names = unpack(f, dest, strip=bool(it.get('strip')))
    if sys.platform == 'darwin':
        subprocess.run(['xattr', '-dr', 'com.apple.quarantine', dest], capture_output=True)
    os.makedirs(os.path.dirname(stamp_path(root, it)), exist_ok=True)
    with open(stamp_path(root, it), 'w', encoding='utf-8') as fh:
        json.dump({'sha256': it['sha256'], 'url': it['url'], 'paths': names,
                   'time': time.strftime('%Y-%m-%dT%H:%M:%S')}, fh)


def ensure(root, items, say):
    """Install every missing item. Returns the list of items still not ok."""
    bad = []
    for it, st in status(root, items):
        if st == 'ok':
            continue
        if st == 'unpinned':
            say(f'✗ {it["what"]}：这份工具包没有它的发布地址（kit/deps.lock.json），请从 Release 下载完整的工具包')
            bad.append(it)
            continue
        if st == 'restart':
            say(f'✗ {it["what"]}：不是这个版本的工具包要的那一份。退出后重新运行启动脚本，它会更新运行时')
            bad.append(it)
            continue
        say(f'→ {it["what"]}')
        try:
            install(root, it, say)
        except (OSError, RuntimeError, zipfile.BadZipFile, tarfile.TarError) as e:
            say(f'✗ {it["id"]}：{e}')
            bad.append(it)
    return bad
