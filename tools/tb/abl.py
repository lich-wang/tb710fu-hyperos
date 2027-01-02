"""abl: the AOSP-capable Lenovo ABL that replaces the stock ZUXOS ABL (1.5.04.495, 1.5.04.519, 2.5.02.089, 2.5.10.114, ...).

Lenovo's stock ZUXOS ABLs (1.5.04.495, 1.5.04.519, 2.5.02.089 and the older one an OTA leaves in the other slot;
2.5.10.114 by hash only, not analysed) carry the AOSP test key only as a second copy: the key it verifies vbmeta
with is Lenovo's own (the same evidence as the Y700 Gen 4 OEM ABL, which rejects test-key vbmeta while it holds
such a copy). A test-key boot chain therefore also needs the ABL of CN ZUI 17.0.04.279, which holds only the test
key. The "495 no-unlock supplement" writes exactly that ABL, and the reference tablet has run it for months.
Stock ABLs not listed by hash are recognised by structure (structural(), #289): the same two keys, a LENOVO
signature and the 279 ABL's anti-rollback metadata.

The repository carries that abl.elf unchanged (firmware/lenovo-cn-279/abl.elf, see tools/THIRD_PARTY.md), so
`tb710fu.py abl` with no argument uses it, and `package` takes it by itself when the ABL has not been resolved yet.
`tb710fu.py abl SOURCE` takes it instead from the official Lenovo CN 17.0.04.279 9008 package (.7z / .zip / folder,
member abl.elf) or from an abl image (e.g. abl_a.bin of a backup). Either way it is padded to the 1 MiB partition
and checked byte for byte. Output: work/abl/abl.img + abl.json. Read only: nothing here talks to the device.
"""
import json, os, tempfile, time

from . import avb
from .backup import file_sha256
from .sources import REPO, WORK, SourceError, sha256

PARTITION_BYTES = 1 << 20
# abl.elf of the official Lenovo CN ZUI 17.0.04.279 9008 package, unchanged (checked against PINNED on every use).
BUNDLED = os.path.join(REPO, 'firmware', 'lenovo-cn-279', 'abl.elf')

# The one replacement ABL: CN ZUI 17.0.04.279 abl.elf (241464 bytes, sha256 45106e3b…) zero-padded to the partition.
PINNED = {
    'bytes': PARTITION_BYTES,
    'sha256': '6cfa16e65c2dadd0fc557dd356e6c383c693b4c3b7f0a651d92bb9f6e38b74a8',
    'elf_sha256': '45106e3b7864be760a2631d9a12780604040153ac23541e11e2e23e028dd0489',
    'source': 'CN ZUI 17.0.04.279 abl.elf（= ZUXOS 1.5.04.495 免解锁补充包的 abl.img）',
}

# ABLs that embed the test key only as a second copy and verify with Lenovo's key (sha256 without the zero padding).
# Each was checked with the Freedom installer's effective-key analysis (the key LinuxLoader code references most):
# Lenovo's 7B34B551… (2 references) against the AOSP test key (1 reference), as on the Y700 Gen 4 OEM ABL.
OEM_EFFECTIVE = {
    '8787d92eb449c1f619807ee73f54eee120607ed539575b8a26a8378ee282a93e': 'ZUXOS 1.5.04.495（联想官方原厂）',
    'b48946cec1b4ce819b8bcf6606e7b9c8aba7d7299c30bc93328e48397579b628': 'ZUXOS 1.5.04.519（联想官方原厂）',
    '1b6cabbf97dbcd6d7fd0511e366290846b8cbc8a1661f46aeb529273e346aa8e': 'ZUXOS 2.5.02.089（联想官方原厂，Android 17）',
    # #165: sha256 read by the reporter (1 MiB partition a66b8958…); recognised by hash only (in UNANALYSED below)
    'e915339d453cf4a4f755d81706cc1e10a2b474fab9bcb630dbb00500f280b143': 'ZUXOS 2.5.10.114（联想官方原厂，Android 17）',
    # #235: ROW 18.5.10.114, both slots of one tablet (1 MiB partitions ee96eda2… / a2450a05…; 7B34B551… 2 references
    # against the test key 1, MBN v7 common and OEM metadata the same as the 279 ABL's; the other slot's version is not known)
    'c2dfbcdd59968ce046a7e30a78fc64c8d363cae5bfaa9a5181af0b4cc1a09cd5': 'ROW 18.5.10.114（联想官方原厂，Android 17）',
    '2d84b8f67bec4758b8e59863e094d229b1dbb6035db9d3fc4346b153ac791886': '联想官方原厂（ROW 18.5.10.114 平板的另一槽，版本不明，可能是 OTA 前的旧版）',
    # the older stock ABL an A/B OTA to 495 / 519 leaves in the other slot (installer #147, #86 here)
    'e0e7b6bdfbc2dedeeebae262e84cd909b8bf126def8cfd9ec1983c6a5d11e9aa': '联想官方原厂（OTA 前的旧版本）',
}

# Recognised by hash without the effective-key analysis above (no copy of the file): replaced the same way, on the
# evidence of the device (Lenovo-signed chain boots green; a tester booted after the 279 swap, #168), but the
# key it verifies with is reported as not analysed.
UNANALYSED = {
    'e915339d453cf4a4f755d81706cc1e10a2b474fab9bcb630dbb00500f280b143',
}

# Stock ABLs not in OEM_EFFECTIVE are recognised by their structure (#289), so a new Lenovo firmware does not have
# to wait for its hash to be added here. Every analysed stock ABL above holds exactly these two AVB keys:
# Lenovo's own (AVB key blob sha256 7b34b551…, sha1 below) and testkey_rsa4096.
LENOVO_KEY_SHA1 = '8fcb864f11f53ed11284615fb67685522085d3a2'
TESTKEY_SHA1 = '2597c218aae470a130f61162feaae70afd97f011'
# sha256 of the MBN v7 common + QTI + OEM metadata of the pinned 279 ABL (avb.mbn_metadata; QTI is empty): it carries
# the anti-rollback version. The stock 495 / 519 ABLs have the same bytes (#96, #257), so an XBL that accepts them
# should accept the 279 one too (inferred; shown on the 519 tablet of #86).
PINNED_MBN_METADATA = '54453ee588544732040e0eb315634051ee546d6714becacca71c6361d0625464'


def structural(res, data):
    """Why a mixed ABL outside OEM_EFFECTIVE is (None) or is not (the reason) a stock Lenovo ABL by structure."""
    keys = {k['sha1'] for k in res['keys']}
    if keys != {LENOVO_KEY_SHA1, TESTKEY_SHA1}:
        return ('里面的公钥不是已分析过的联想原厂 abl 那两把（联想 7B34B551… + testkey_rsa4096）：'
                + '、'.join(k['name'] or k['sha1'][:16] + '…' for k in res['keys']))
    if 'LENOVO' not in res['signer']:
        return f'abl 镜像里找不到 LENOVO 证书名（{"、".join(res["signer"]) or "读不到"}）'
    md = avb.mbn_metadata(data[:avb.elf_extent(data)])
    if md is None:
        return '读不到 abl 哈希段的 MBN 元数据（防回滚版本）'
    if sha256(md) != PINNED_MBN_METADATA:
        return ('abl 哈希段的 MBN 元数据（含防回滚版本）和 CN 17.0.04.279 abl 不同：'
                '不能确定平板的 XBL 会接受换上去的 279 abl')
    return None


def classify(data):
    """check_abl() of avb plus the decision for the stock Lenovo ABLs:

    trusts_testkey True    only test keys (the 279 / 354 / 414 / ROW 059 ABLs, and the pinned one);
    trusts_testkey False   with replace=True: a stock ABL that the pinned ABL replaces, known by hash (OEM_EFFECTIVE)
                           or by structure (structural(): structural=True);
    otherwise              what check_abl says, with the reason a mixed ABL is not recognised."""
    res = avb.check_abl(data)
    digest = sha256(data.rstrip(b'\0'))
    known = OEM_EFFECTIVE.get(digest)
    if known:
        effective = ('联想自己的密钥（推测：只按 sha256 认出，没做有效密钥分析；平板上联想密钥签的启动链是 green）'
                     if digest in UNANALYSED else '联想自己的密钥（测试密钥只是第二份副本）')
        res.update(trusts_testkey=False, replace=True, known=known, error=None, effective=effective)
    elif res['trusts_testkey'] is None and res['keys'] and not res['error'].startswith('没在'):
        why = structural(res, data)
        if why is None:
            res.update(trusts_testkey=False, replace=True, structural=True, error=None,
                       known='联想官方原厂（没收录的版本，按结构认出）',
                       effective='联想自己的密钥（推测：按结构认出——只有联想 7B34B551… 和测试公钥副本，含 LENOVO 证书名，'
                                 '防回滚元数据和 279 abl 相同，与已分析过的 495 / 519 / 2.5.x 一样；没做有效密钥分析）')
        else:
            res['error'] += f'（{why}）'
    return res


def output_dir():
    return os.path.join(WORK, 'abl')


def load():
    """The resolved ABL (path, info), checked again; taken from the repository copy when `abl` has not been run."""
    d = output_dir()
    p = os.path.join(d, 'abl.img')
    if not os.path.isfile(p):
        print(f'平板的 abl 是联想原厂的（只认联想密钥）：刷机包要同时换成 {PINNED["source"]}，取仓库自带的那份', flush=True)
        return resolve()
    if os.path.getsize(p) != PINNED['bytes'] or file_sha256(p) != PINNED['sha256']:
        raise SourceError(f'{p} 不是预期的 abl（大小或 sha256 不对）：重跑 tb710fu.py abl')
    return p, dict(PINNED)


def _pad_check(data, where):
    if len(data) > PARTITION_BYTES or data[PARTITION_BYTES:].strip(b'\0'):
        raise SourceError(f'{where}：比 abl 分区（1 MiB）还大，不是 abl')
    padded = data[:PARTITION_BYTES].ljust(PARTITION_BYTES, b'\0')
    if sha256(padded) != PINNED['sha256']:
        raise SourceError(f'{where}：不是 {PINNED["source"]}（补齐到 1 MiB 后 sha256 {sha256(padded)}，'
                          f'应为 {PINNED["sha256"]}）')
    return padded


def resolve(source=None):
    """Take the pinned ABL from the repository copy (source None), an official Lenovo package or an abl image
    -> (path, info)."""
    from .lenovo import Package
    bundled = source is None
    if bundled:
        source = BUNDLED
        if not os.path.isfile(source):
            raise SourceError(f'仓库里的 {source} 不见了：重新检出仓库（git checkout -- firmware），'
                              '或者 tb710fu.py abl <联想官方 CN 17.0.04.279 线刷包>')
    if not os.path.exists(source):
        raise SourceError(f'{source} 不存在')
    low = source.lower()
    if os.path.isfile(source) and not low.endswith(('.zip', '.7z')):
        if os.path.getsize(source) > 2 * PARTITION_BYTES:
            raise SourceError(f'{source}：太大，不是 abl 镜像（要联想官方线刷包或 abl 镜像）')
        with open(source, 'rb') as f:
            data = _pad_check(f.read(), source)
        origin = {'kind': 'bundled' if bundled else 'image', 'path': os.path.abspath(source)}
    else:
        pkg = Package(source)
        try:
            name = pkg.find('abl.elf')
            if not name:
                raise SourceError(f'{source} 里没有 abl.elf：要联想官方 CN 17.0.04.279 的 9008 线刷包')
            with pkg.open(name) as f:
                data = f.read(2 * PARTITION_BYTES + 1)
            data = _pad_check(data, f'{source}:{name}')
        finally:
            pkg.close()
        origin = {'kind': 'package', 'path': os.path.abspath(source), 'member': name}
    res = classify(data)
    if res.get('trusts_testkey') is not True:
        raise SourceError('这份 abl 不是只认测试密钥的（不该发生：sha256 已核对）')
    d = output_dir()
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='.abl-', dir=d)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(data)
        os.chmod(tmp, 0o644)
        if file_sha256(tmp) != PINNED['sha256']:
            raise SourceError(f'写 {tmp} 后读回不一致')
        os.replace(tmp, os.path.join(d, 'abl.img'))
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
    info = dict(PINNED, origin=origin, keys=res['keys'], signer=res['signer'],
                created=time.strftime('%Y-%m-%dT%H:%M:%S%z'))
    with open(os.path.join(d, 'abl.json'), 'w') as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    return os.path.join(d, 'abl.img'), info


def report(path, info):
    print(f'abl：{path}')
    print(f'  来源 {info["origin"]["path"]}' + (f'（{info["origin"]["member"]}）' if info['origin'].get('member') else ''))
    print(f'  {info["bytes"]} 字节，sha256 {info["sha256"]}')
    print(f'  {info["source"]}；内置根公钥 {", ".join(k["name"] or k["sha1"] for k in info["keys"])}；'
          f'签名证书 {", ".join(info["signer"]) or "?"}')
    print('\n✅ 刷机包会在设备 abl 是联想原厂的（495、519、2.5.02.089、2.5.10.114 等）时把当前槽 abl 换成它')
    return True

