"""super_nofind.img stored as a patch against super_find.img (the two differ in a few MiB, mostly at other offsets).

Patch file (lzma-compressed): a JSON header line, then records
  b'C' dst:u64 src:u64 count:u32        copy `count` blocks of the source starting at block `src`
  b'D' dst:u64 count:u32 + data          `count` new blocks
Blocks are 4096 bytes; the target's length is a multiple of that. apply() checks the source's and the result's
size + sha256 against the header and only then moves the result into place.

  python superpatch.py make SOURCE TARGET PATCH
  python superpatch.py apply SOURCE PATCH OUT
"""
import hashlib, json, lzma, os, struct, sys

BS = 4096
READ = BS * 1024


def blocks(path):
    with open(path, 'rb') as f:
        while True:
            buf = f.read(READ)
            if not buf:
                return
            for i in range(0, len(buf), BS):
                yield buf[i:i + BS]


def key(b):
    return hashlib.blake2b(b, digest_size=16).digest()


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def make(source, target, patch):
    ssize, tsize = os.path.getsize(source), os.path.getsize(target)
    if ssize % BS or tsize % BS:
        raise SystemExit('大小不是 4096 的整数倍')
    skeys, first = [], {}
    for i, b in enumerate(blocks(source)):
        k = key(b)
        skeys.append(k)
        first.setdefault(k, i)
    with open(source, 'rb') as sf:
        def same(j, b):                         # the digest matched: compare the bytes, never trust a hash alone
            sf.seek(j * BS)
            return sf.read(BS) == b

        ops, run, new = [], None, []          # run = [dst, src, count]; new = [dst, [blocks]]

        def flush_run():
            nonlocal run
            if run:
                ops.append(('C', *run))
                run = None

        def flush_new():
            nonlocal new
            if new:
                ops.append(('D', new[0], b''.join(new[1])))
                new = []

        for i, b in enumerate(blocks(target)):
            k = key(b)
            if run and run[1] + run[2] < len(skeys) and skeys[run[1] + run[2]] == k and same(run[1] + run[2], b):
                run[2] += 1
                continue
            j = first.get(k)
            if j is not None and same(j, b):
                flush_run()
                flush_new()
                run = [i, j, 1]
                continue
            flush_run()
            if not new:
                new = [i, []]
            new[1].append(b)
        flush_run()
        flush_new()
    head = {'format': 'tbkit-superpatch-1', 'block': BS,
            'source': {'name': os.path.basename(source), 'bytes': ssize, 'sha256': file_sha256(source)},
            'target': {'name': os.path.basename(target), 'bytes': tsize, 'sha256': file_sha256(target)}}
    with lzma.open(patch + '.tmp', 'wb', preset=6) as f:
        f.write(json.dumps(head).encode() + b'\n')
        for op in ops:
            if op[0] == 'C':
                f.write(b'C' + struct.pack('<QQI', op[1], op[2], op[3]))
            else:
                f.write(b'D' + struct.pack('<QI', op[1], len(op[2]) // BS) + op[2])
    os.replace(patch + '.tmp', patch)
    copies = sum(o[3] for o in ops if o[0] == 'C')
    print(f'{len(ops)} 段，复用 {copies} 块，新数据 {(tsize // BS - copies) * BS / 2**20:.1f} MiB，'
          f'补丁 {os.path.getsize(patch) / 2**20:.1f} MiB')


def header(patch):
    with lzma.open(patch, 'rb') as f:
        return json.loads(f.readline())


def apply(source, patch, out, progress=print):
    with lzma.open(patch, 'rb') as f:
        head = json.loads(f.readline())
        if head.get('format') != 'tbkit-superpatch-1' or head.get('block') != BS:
            raise ValueError(f'{patch} 不是认识的补丁格式')
        src, tgt = head['source'], head['target']
        if os.path.getsize(source) != src['bytes']:
            raise ValueError(f'{source} 的大小不对，不是生成补丁时的那份')
        progress(f'核对 {os.path.basename(source)} …')
        if file_sha256(source) != src['sha256']:
            raise ValueError(f'{source} 的 sha256 不对，不是生成补丁时的那份')
        progress(f'还原 {tgt["name"]}（{tgt["bytes"] / 2**30:.1f} GiB）…')
        h, done, tmp = hashlib.sha256(), 0, out + '.tmp'
        try:
            _restore(f, source, tmp, patch, h, tgt)
        except BaseException:
            if os.path.exists(tmp):                 # bad record, short read, full disk, Ctrl-C: no multi-GiB leftover
                os.remove(tmp)
            raise
        os.replace(tmp, out)
    return head


def _restore(f, source, tmp, patch, h, tgt):
    done = 0
    with open(source, 'rb') as sf, open(tmp, 'wb') as of:
        while True:
            t = f.read(1)
            if not t:
                break
            if t == b'C':
                dst, s, n = struct.unpack('<QQI', f.read(20))
                data_iter = _copy(sf, s, n)
            elif t == b'D':
                dst, n = struct.unpack('<QI', f.read(12))
                data_iter = [f.read(n * BS)]
            else:
                raise ValueError(f'{patch} 已损坏')
            if dst != done // BS:
                raise ValueError(f'{patch} 已损坏（块顺序不对）')
            for chunk in data_iter:
                of.write(chunk)
                h.update(chunk)
                done += len(chunk)
    if done != tgt['bytes'] or h.hexdigest() != tgt['sha256']:
        raise ValueError(f'还原出的 {tgt["name"]} 和记录不一致（大小或 sha256），已删除')


def _copy(sf, start, count):
    sf.seek(start * BS)
    left = count * BS
    while left:
        b = sf.read(min(left, READ))
        if not b:
            raise ValueError('源文件比记录短')
        left -= len(b)
        yield b


if __name__ == '__main__':
    if len(sys.argv) == 5 and sys.argv[1] == 'make':
        make(*sys.argv[2:])
    elif len(sys.argv) == 5 and sys.argv[1] == 'apply':
        apply(*sys.argv[2:])
    else:
        raise SystemExit(__doc__)
