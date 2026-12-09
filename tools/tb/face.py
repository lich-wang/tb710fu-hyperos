"""Xiaomi's software face unlock (com.miui.face, no TEE) for framework (#126).

The yupei framework only offers TEE face unlock (mifaced + a trusted app in Xiaomi's TEE), which the Lenovo firmware
cannot run. Xiaomi tablets without TEE face ship com.miui.face instead: a system app (platform certificate, system uid)
that does the matching itself. The verified copy comes from the official Redmi Pad Pro (dizi) package:

1. from Xiaomi's server, only the payload operations of the product partition that hold the file (~45 MB of the
   5.1 GiB package, HTTP Range; each operation checked against the payload manifest's sha256), unpacked into a sparse
   image and read with dump.erofs --cat (erofs-utils 1.8 or later);
2. if that fails, the unmodified copy in this project's Release.

Either way the APK must match APK_SHA256. The result is cached in work/face/.
"""
import bz2, hashlib, http.client, lzma, os, shutil, subprocess, tempfile, urllib.request
from concurrent.futures import ThreadPoolExecutor

from .sources import WORK, SourceError, aria2_cmd

APK_NAME = 'Biometric-1.45.2-dizi-OS3.0.308.0.WNSCNXM.apk'
APK_BYTES = 76480854
APK_SHA256 = '8d6298d50d1158163a9afeb9f319d541e54eff3705ce21c85d1089d79bda5d91'
APK_VERSION = '1.45.2-A110023'
RELEASE_URL = 'https://github.com/lich-wang/tb710fu-hyperos/releases/download/face-1.45.2/' + APK_NAME

OFFICIAL = {
    'name': 'dizi-ota_full-OS3.0.308.0.WNSCNXM-user-16.0-dbd14a49c9.zip',
    'url': 'https://bkt-sgp-miui-ota-update-alisgp.oss-ap-southeast-1.aliyuncs.com/OS3.0.308.0.WNSCNXM/dizi-ota_full-OS3.0.308.0.WNSCNXM-user-16.0-dbd14a49c9.zip',
    'bytes': 5470398348,
    'partition': 'product',          # EROFS, 4262768640 bytes
    'partition_bytes': 4262768640,
    'block_size': 4096,
    'path': '/app/Biometric/Biometric.apk',
}
# (offset in the zip, length, InstallOperation type, data sha256, destination extents (start block, blocks)) of every
# payload operation dump.erofs reads for the file: superblock, the directories on the way, the inode, its data.
OPS = [
    (62351703, 1649744, 8, '61d61ffbe8216176028065d23514f152749a468a4dac3494121cc32ac5920a96', [(0, 512)]),
    (102462627, 1497688, 8, 'd408608fd87ca100e38e65a7106a363e7394b6f0439c79eea1af08a00266cae4', [(10752, 512)]),
    (103960315, 1357296, 8, 'cc0bd5e7365e8f5c658277cb6e0535289777c5a5da7b72067c4f76fe691bee12', [(11264, 512)]),
    (105317611, 1162060, 8, '0759fa135b4fbd794636f60b1ceec32857a9796a98d59c517a775f1d2568c579', [(11776, 512)]),
    (106479671, 1537768, 8, 'f70e420e6bdfc64439b3a2b89598c551cd17afc6379029e6696ccbe2b0cf3936', [(12288, 512)]),
    (108017439, 1541721, 1, '1e9aafbc29d425e5e1e8d0e88dcf9378036d98fa9ff629adcf97ff2a68dac00b', [(12800, 512)]),
    (109559160, 1564584, 8, 'be9500c8d2791f400b702b796fc54b4ad2fc93338b7426c511b7b2ce988a0ba6', [(13312, 512)]),
    (111123744, 1518824, 1, 'b294fc6887ffd71976ea0d474aedf3786596d4430348a694d410bec34205e947', [(13824, 512)]),
    (112642568, 1340863, 1, 'bbd586c5fd5ffb9bf726300d47089f604fe42d62c851c16a8475d51db2541a96', [(14336, 512)]),
    (113983431, 1644900, 1, '44469193cbc114f1f7c974805179f9fbaaa0465cb4ebc0b59685ed09d66f7286', [(14848, 512)]),
    (115628331, 1512032, 1, '1f907430f865aa1ec910b45573e3f094eaef3713885ca993ebf2492eee98ac36', [(15360, 512)]),
    (117140363, 1603982, 1, '9ab6fc8f06cf3e25fd29176511cc6f2827f2b4fe8b75b4ca600eb79b4011df80', [(15872, 512)]),
    (118744345, 1571839, 1, '3e23a0968d9bb2dcc940f89fbf89fb2a0bc6f8d53c78968d4c6726c3882a6dd4', [(16384, 512)]),
    (120316184, 1582443, 1, '70f22a0a8c260521bf3cf4152cc3879ea04030d1af46f711951d689e4f0c68fc', [(16896, 512)]),
    (121898627, 1840712, 8, 'e3db1953196fbf529c4197d80eca51c92b71247bc8f428f9f28db6fc4bfbc350', [(17408, 512)]),
    (123739339, 1933196, 8, '56fe9470b481e7d22241209cffa173a6cec0d388e7aa2f47b9040b6cb514be20', [(17920, 512)]),
    (125672535, 1436292, 1, 'b3736baff920c7f0979e3b72f29299fb4a143aa1f0aa706b542a9042e9726673', [(18432, 512)]),
    (127108827, 1475142, 1, '698dc52a309a8ffaf849101c24c4b00a368f2bbf950852bb3e17eb9a47caa9be', [(18944, 512)]),
    (128583969, 1358745, 1, 'aff451f212e331474bb6d21a8968b1253ee6cc5cb578a76de163e058b64a917c', [(19456, 512)]),
    (129942714, 1295930, 1, '826571002eca9212dcd1c18f87fe2b27a748f046a96c1600891b3edd2d9027ca', [(19968, 512)]),
    (131238644, 1378348, 1, '35998dcaa1c90415d9b9bf08aebf41048b92eeeceb71bf7d7fca2157cce56291', [(20480, 512)]),
    (132616992, 1495220, 8, '7f48228650c4836e54f9aa48dd6671cc16d48b7379485aba70a6a1e04c91e3ca', [(20992, 512)]),
    (134112212, 1383180, 1, 'd6d608e274e8414f239636b112be254c0530f9e510288dee9673a207a16b4a6e', [(21504, 512)]),
    (135495392, 1694152, 8, '7a086349c334f11ae53fd8cbf8eeb48721745d07db1145f850936843394f3eea', [(22016, 512)]),
    (137189544, 1844496, 8, '7357e16b8c6c11a158194a00655c2d42adb23935f6d22dba7359b3ccd13cab62', [(22528, 512)]),
    (139034040, 1128736, 1, 'b1674d04a79a5ac6751bebfaff086e274a4fc44fb4146585b842c782b9700765', [(23040, 512)]),
    (140162776, 1130664, 1, 'c9ea3b42ba916a3c2fa37a488cdda9a164fea084d6e05f530227dbf95d0b421e', [(23552, 512)]),
    (141293440, 1131251, 1, '8ca06fc8519f0e69ea4c061d643c745d4904d68fd391a65ada25e85bb94f9883', [(24064, 512)]),
    (142424691, 1129795, 1, '0649fa1019aa69af898743300f1e10b547d50a914d6b87b19fb5fbd9cf458b29', [(24576, 512)]),
    (143554486, 1287752, 8, '101c70211ed7e984815583714441cc8481674b135dd735b3d5210cbd293b21b9', [(25088, 512)]),
    (144842238, 1261100, 8, 'b61b3e76a806c2528f2be6cad9804c2773eb68412827d070e49e932ffee5418a', [(25600, 512)]),
    (146103338, 1403284, 8, '98568ef11f0d6856bb1c547d9014c5e86863e6f6903d3550e913de726b0e1805', [(26112, 512)]),
]
REPLACE, REPLACE_BZ, REPLACE_XZ = 0, 1, 8


def path():
    return os.path.join(WORK, 'face', APK_NAME)


def _sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def _ok(p):
    return os.path.isfile(p) and os.path.getsize(p) == APK_BYTES and _sha256(p) == APK_SHA256


def _range(url, start, length, tries=6):
    last = None
    for _ in range(tries):
        try:
            req = urllib.request.Request(url, headers={'Range': f'bytes={start}-{start + length - 1}'})
            with urllib.request.urlopen(req, timeout=120) as r:
                if r.status != 206:
                    raise OSError(f'HTTP {r.status}（服务器不支持分段下载）')
                data = r.read()
            if len(data) == length:
                return data
            last = f'只收到 {len(data)} / {length} 字节'
        except (OSError, http.client.HTTPException) as e:
            last = e
    raise SourceError(f'分段下载失败：{last}')


def _official(dest):
    dump = shutil.which('dump.erofs')
    if not dump:
        raise SourceError('没有 dump.erofs（erofs-utils）')
    if '--cat' not in subprocess.run([dump, '--help'], capture_output=True, text=True).stdout:
        raise SourceError('dump.erofs 不支持 --cat（要 erofs-utils 1.8 或更新）')
    bs = OFFICIAL['block_size']
    print(f'  从小米官方包取（只下载其中 {len(OPS)} 段，共 {sum(o[1] for o in OPS) / 2**20:.0f} MiB）：{OFFICIAL["name"]}', flush=True)

    def get(op):
        off, length, kind, sha, ext = op
        raw = _range(OFFICIAL['url'], off, length)
        if hashlib.sha256(raw).hexdigest() != sha:
            raise SourceError(f'偏移 {off} 的数据和官方包清单的 sha256 不符：包变了或下载出错')
        data = raw if kind == REPLACE else bz2.decompress(raw) if kind == REPLACE_BZ else lzma.decompress(raw)
        if len(data) != sum(n for _, n in ext) * bs:
            raise SourceError(f'偏移 {off} 解压后大小不对')
        return data

    with tempfile.TemporaryDirectory(dir=os.path.dirname(dest)) as tmp:
        img = os.path.join(tmp, OFFICIAL['partition'] + '.img')
        with open(img, 'wb') as f:
            f.truncate(OFFICIAL['partition_bytes'])            # sparse where the filesystem allows it (else ~4 GiB, temporarily)
            with ThreadPoolExecutor(4) as pool:
                for done, (op, data) in enumerate(zip(OPS, pool.map(get, OPS)), 1):
                    p = 0
                    for start, n in op[4]:
                        f.seek(start * bs)
                        f.write(data[p:p + n * bs])
                        p += n * bs
                    print(f'\r    {done}/{len(OPS)}', end='', flush=True)
        print(flush=True)
        part = dest + '.part'
        with open(part, 'wb') as out:
            r = subprocess.run([dump, '--path=' + OFFICIAL['path'], '--cat', img], stdout=out, stderr=subprocess.PIPE,
                               text=True)
        if r.returncode:
            raise SourceError(f'dump.erofs 读不出 {OFFICIAL["path"]}：{r.stderr.strip()[-300:]}')
        os.replace(part, dest)


def _release(dest, tries=20):
    """aria2c when there is one (several connections, resume), else plain HTTPS with resume (Range) and retries."""
    print(f'  从本项目 Release 下载：{RELEASE_URL}', flush=True)
    part = dest + '.part'
    aria2 = aria2_cmd()
    if aria2:
        r = subprocess.run(aria2 + ['-c', '-x', '4', '-s', '4', '--max-tries=10', '--retry-wait=5', '--connect-timeout=30',
                                    '--file-allocation=none', '--auto-file-renaming=false', '--allow-overwrite=true',
                                    '--console-log-level=warn', '--summary-interval=30',
                                    '-d', os.path.dirname(part), '-o', os.path.basename(part), RELEASE_URL])
        if r.returncode == 0 and os.path.exists(part) and os.path.getsize(part) == APK_BYTES:
            os.replace(part, dest)
            return
        print('  aria2c 没下完，改用 Python 自带的下载接着来', flush=True)
        for leftover in (part, part + '.aria2'):          # aria2c's partial file has holes: start the plain download over
            if os.path.exists(leftover):
                os.remove(leftover)
    last = None
    for _ in range(tries):
        have = os.path.getsize(part) if os.path.exists(part) else 0
        if have >= APK_BYTES:
            break
        try:
            req = urllib.request.Request(RELEASE_URL, headers={'Range': f'bytes={have}-'} if have else {})
            with urllib.request.urlopen(req, timeout=60) as r, open(part, 'ab' if have and r.status == 206 else 'wb') as f:
                while True:
                    b = r.read(1 << 20)
                    if not b:
                        break
                    f.write(b)
                    print(f'\r    {f.tell() / 2**20:.0f} / {APK_BYTES / 2**20:.0f} MiB', end='', flush=True)
        except (OSError, http.client.HTTPException) as e:
            last = e
    print(flush=True)
    if not os.path.exists(part) or os.path.getsize(part) != APK_BYTES:
        raise SourceError(f'下载没完成（{last}）')
    os.replace(part, dest)


def get(given=None):
    """Path of the checked APK: --face-apk PATH (checked), the cache, or downloaded. SourceError when nothing works."""
    if given:
        if not _ok(given):
            raise SourceError(f'{given} 不是验证过的人脸 APK（应为 {APK_BYTES} 字节，sha256 {APK_SHA256}）')
        return given
    dest = path()
    if _ok(dest):
        return dest
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    errors = []
    for name, how in (('小米官方包', _official), ('Release', _release)):
        try:
            how(dest)
            if _ok(dest):
                return dest
            errors.append(f'{name}：sha256 不对')
        except (SourceError, OSError, http.client.HTTPException, lzma.LZMAError, ValueError) as e:
            errors.append(f'{name}：{e}')
        print(f'  ⚠ {errors[-1]}', flush=True)
        if os.path.exists(dest):
            os.remove(dest)
    raise SourceError('取不到人脸 APK（' + '；'.join(errors) + '）')
