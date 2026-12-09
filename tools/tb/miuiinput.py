"""Patch system_ext/lib64/libmiinputflinger.so so the right-edge back gesture is not handed to the app on the first
sample (#141).

The Xiaomi input dispatcher (MiInputDispatcherStubImpl::checkPenetrateStateLocked) decides, while a finger that went
down on a GestureStubLeft/Right window moves, whether it is a back gesture (horizontal) or something for the app below
(vertical): with dx, dy the movement since the down point, it hands the stream to the app ("penetrate", the stub gets
ACTION_CANCEL) as soon as dy > 2 * dx, and marks it a gesture once dx >= 20 px and 2 * dx >= dy. The vertical test
has no minimum distance.

The Lenovo touch panel reports the right edge clamped at its maximum (raw 31999 of 0..32000) for the first samples
of a swipe that starts there, so the horizontal coordinate does not change at first while the finger jitters a pixel
or two along the edge: dx = 0, dy = 1 → the back gesture is cancelled (most right-edge swipes; the left edge is not
clamped and works). The patch gives the vertical test the same 20 px the horizontal one has: hand over only when
dy > max(2 * dx, 20); smaller movements stay undecided and are tested again on the next sample, as before.

How: the three instructions `fadd s1, s2, s2; fcmp s0, s1; b.le <horizontal test>` (s2 = dx, s0 = dy) become a
branch to a few instructions appended to the end of the executable segment (zero padding up to the next page;
p_filesz/p_memsz grow by the same amount): fadd s1, s2, s2; fmov s3, #20.0; fmax s1, s1, s3; fcmp s0, s1;
b.le <horizontal test>; b <hand over>. s1 = max(2dx, 20) is also what the horizontal test compares dy with, which
only runs with dx >= 20 (2dx >= 40): unchanged there. s3 is free (the horizontal test loads 20.0 into it itself).
The anchors are found by the function's dynamic symbol and the exact instruction pattern; when they are not found
exactly once (another Xiaomi version) the patch is skipped and framework.json says why.
"""
import hashlib, struct

SYMBOL = b'_ZN7android25MiInputDispatcherStubImpl25checkPenetrateStateLockedElRKNS_15inputdispatcher11MotionEntryERl'
REL = 'lib64/libmiinputflinger.so'
THRESHOLD = 20.0

SUB_W8_W0_1 = 0x51000408      # sub  w8, w0, #1        (window type 1/2 = GESTURE_LEFT/RIGHT)
CMP_W8_1 = 0x7100051f         # cmp  w8, #1
FADD_S1_S2_S2 = 0x1e222841    # fadd s1, s2, s2        (2 * dx)
FCMP_S0_S1 = 0x1e212000       # fcmp s0, s1            (dy vs 2 * dx)
FMOV_S3_20 = 0x1e269003       # fmov s3, #20.0
FMAX_S1_S1_S3 = 0x1e234821    # fmax s1, s1, s3


def _bcond(w, cond):
    return w & 0xff00001f == 0x54000000 | cond


def _bcond_target(w, at):
    imm = (w >> 5) & 0x7ffff
    if imm & 0x40000:
        imm -= 0x80000
    return at + imm * 4


def _enc_bcond(at, to, cond):
    off = (to - at) // 4
    if not -0x40000 <= off < 0x40000:
        raise Skip(f'条件跳转 0x{at:x} → 0x{to:x} 超出 ±1 MiB')
    return 0x54000000 | (off & 0x7ffff) << 5 | cond


def _enc_b(at, to):
    off = (to - at) // 4
    if not -0x2000000 <= off < 0x2000000:
        raise Skip(f'跳转 0x{at:x} → 0x{to:x} 超出 ±128 MiB')
    return 0x14000000 | (off & 0x3ffffff)


class Skip(Exception):
    pass


def patch_bytes(data):
    """Return (patched bytes, info); raise Skip with the reason when the anchors are not as expected."""
    try:
        return _patch_bytes(data)
    except (struct.error, IndexError) as e:            # truncated or malformed ELF
        raise Skip(f'ELF 结构读不出来（{e}）') from None


def _patch_bytes(data):
    d = bytearray(data)
    if d[:4] != b'\x7fELF' or d[4] != 2 or d[5] != 1 or struct.unpack_from('<H', d, 18)[0] != 183:
        raise Skip('不是 64 位 ARM ELF')
    phoff, shoff = struct.unpack_from('<QQ', d, 0x20)
    phentsize, phnum, shentsize, shnum = struct.unpack_from('<HHHH', d, 0x36)
    phs = []
    for i in range(phnum):
        o = phoff + i * phentsize
        p_type, p_flags, p_offset, p_vaddr, _, p_filesz, p_memsz, p_align = struct.unpack_from('<IIQQQQQQ', d, o)
        phs.append(dict(o=o, type=p_type, flags=p_flags, offset=p_offset, vaddr=p_vaddr, filesz=p_filesz,
                        memsz=p_memsz, align=p_align))
    loads = [p for p in phs if p['type'] == 1]

    def off_of(va):
        for p in loads:
            if p['vaddr'] <= va < p['vaddr'] + p['filesz']:
                return va - p['vaddr'] + p['offset']
        raise Skip(f'地址 0x{va:x} 不在任何 LOAD 段里')

    secs = []
    for i in range(shnum):
        o = shoff + i * shentsize
        name, typ, flags, addr, off, size, link = struct.unpack_from('<IIQQQQI', d, o)
        secs.append(dict(type=typ, flags=flags, addr=addr, offset=off, size=size, link=link))
    dynsym = [s for s in secs if s['type'] == 11]
    if len(dynsym) != 1:
        raise Skip('没有唯一的 .dynsym')
    sym, strtab = dynsym[0], secs[dynsym[0]['link']]
    func = None
    for o in range(sym['offset'], sym['offset'] + sym['size'], 24):
        st_name, st_info, _, st_shndx, st_value, st_size = struct.unpack_from('<IBBHQQ', d, o)
        s = strtab['offset'] + st_name
        if st_shndx and d[s:s + len(SYMBOL) + 1] == SYMBOL + b'\0':
            func = (st_value, st_size)
            break
    if not func or not func[1]:
        raise Skip('找不到 checkPenetrateStateLocked')
    va0, size = func
    fo = off_of(va0)
    words = struct.unpack_from(f'<{size // 4}I', d, fo)
    hits = [i for i in range(len(words) - 5)
            if words[i] == SUB_W8_W0_1 and words[i + 1] == CMP_W8_1 and _bcond(words[i + 2], 8)
            and words[i + 3] == FADD_S1_S2_S2 and words[i + 4] == FCMP_S0_S1 and _bcond(words[i + 5], 13)]
    if len(hits) != 1:
        raise Skip(f'竖直方向判定的指令找到 {len(hits)} 处（应为 1）')
    site = va0 + (hits[0] + 3) * 4                 # the fadd
    horizontal = _bcond_target(words[hits[0] + 5], site + 8)
    hand_over = site + 12
    if not va0 <= horizontal < va0 + size:
        raise Skip('横向判定的跳转目标不在函数里')

    # cave: right after the executable segment's file contents
    text = [p for p in loads if p['flags'] & 1]
    if len(text) != 1 or text[0]['filesz'] != text[0]['memsz']:
        raise Skip('可执行段不是唯一的、或大小不一致')
    t = text[0]
    cave = (t['vaddr'] + t['filesz'] + 15) & ~15
    code_len = 6 * 4
    end = cave + code_len
    page = 0x1000
    limit = min([p['vaddr'] for p in loads if p['vaddr'] > t['vaddr']] + [(t['vaddr'] + t['filesz'] + page - 1) & ~(page - 1)])
    if end > limit:
        raise Skip('可执行段后面没有空位')
    cfo = cave - t['vaddr'] + t['offset']
    if any(d[t['offset'] + t['filesz']:cfo + code_len]):
        raise Skip('可执行段后面的填充不是全零')
    for s in secs:
        if s['type'] != 8 and s['size'] and s['offset'] < cfo + code_len and cfo < s['offset'] + s['size']:
            raise Skip('可执行段后面的填充里有节')

    code = [FADD_S1_S2_S2, FMOV_S3_20, FMAX_S1_S1_S3, FCMP_S0_S1,
            _enc_bcond(cave + 16, horizontal, 13), _enc_b(cave + 20, hand_over)]
    struct.pack_into('<6I', d, cfo, *code)
    struct.pack_into('<I', d, off_of(site), _enc_b(site, cave))
    grow = end - (t['vaddr'] + t['filesz'])
    struct.pack_into('<QQ', d, t['o'] + 32, t['filesz'] + grow, t['memsz'] + grow)
    return bytes(d), {'site': f'0x{site:x}', 'cave': f'0x{cave:x}', 'threshold_px': THRESHOLD}


def patch(path):
    """Patch the file in place (keeps its inode metadata to the caller). Returns the info dict, or raises Skip."""
    data = open(path, 'rb').read()
    new, info = patch_bytes(data)
    with open(path, 'wb') as f:
        f.write(new)
    info['sha256_before'] = hashlib.sha256(data).hexdigest()
    info['sha256'] = hashlib.sha256(new).hexdigest()
    return info
