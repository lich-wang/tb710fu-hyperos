"""Offline tests for recognising stock Lenovo ABLs by structure (#289).

The bundled CN 17.0.04.279 abl.elf only holds testkey_rsa4096. Writing Lenovo's public AVB key
(tests/data/lenovo_abl_avb_key.bin, read from a stock ZUXOS 1.5.04.495 abl) into its code segment gives an ABL
with the same two keys and the same MBN metadata as the stock ones, without a copy of a stock ABL.
"""
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from tb import abl, avb, check

ABL_279 = (ROOT / 'firmware' / 'lenovo-cn-279' / 'abl.elf').read_bytes()
LENOVO_KEY = (ROOT / 'tests' / 'data' / 'lenovo_abl_avb_key.bin').read_bytes()
KEY_AT = 0x38a00            # inside the LOAD segment (0x1000 + 0x39000), after its LZMA stream (ends 0x389ae)


def with_lenovo_key(data=ABL_279):
    out = bytearray(data)
    out[KEY_AT:KEY_AT + len(LENOVO_KEY)] = LENOVO_KEY
    return bytes(out)


def hash_segment_offset(data):
    phoff, = struct.unpack_from('<I', data, 0x1c)
    phentsize, phnum = struct.unpack_from('<HH', data, 0x2a)
    for i in range(phnum):
        h = phoff + i * phentsize
        if (struct.unpack_from('<I', data, h + 24)[0] >> 24) & 7 == 2:
            return struct.unpack_from('<I', data, h + 4)[0]
    raise AssertionError('no hash segment')


class AblStructureTest(unittest.TestCase):
    def test_279_trusts_testkey(self):
        r = abl.classify(ABL_279)
        self.assertIs(r['trusts_testkey'], True)
        self.assertFalse(r.get('replace'))

    def test_mbn_metadata_matches_pinned(self):
        md = avb.mbn_metadata(ABL_279)
        self.assertEqual(abl.sha256(md), abl.PINNED_MBN_METADATA)
        self.assertIsNone(avb.mbn_metadata(b'not an elf'))

    def test_unknown_stock_abl_recognised(self):
        data = with_lenovo_key()
        self.assertEqual({k['sha1'] for k in avb.check_abl(data)['keys']}, {abl.LENOVO_KEY_SHA1, abl.TESTKEY_SHA1})
        r = abl.classify(data)
        self.assertIs(r['trusts_testkey'], False)
        self.assertTrue(r['replace'])
        self.assertTrue(r['structural'])
        self.assertIsNone(r['error'])
        prof = {'abl': r, 'warnings': [], 'errors': []}
        check.verdict(prof)
        self.assertEqual(prof['testkey'], 'needs_abl')
        self.assertFalse(prof['errors'])
        self.assertIn('按结构认出', prof['warnings'][0])

    def test_padding_to_partition_is_ignored(self):
        r = abl.classify(with_lenovo_key().ljust(abl.PARTITION_BYTES, b'\0'))
        self.assertTrue(r.get('structural'))

    def test_different_anti_rollback_metadata_refused(self):
        data = bytearray(with_lenovo_key())
        off = hash_segment_offset(data)
        data[off + 40 + 16] ^= 1                    # a byte of the common metadata
        r = abl.classify(bytes(data))
        self.assertIsNone(r['trusts_testkey'])
        self.assertFalse(r.get('replace'))
        self.assertIn('MBN', r['error'])
        prof = {'abl': r, 'warnings': [], 'errors': []}
        check.verdict(prof)
        self.assertEqual(prof['testkey'], 'unknown')

    def test_other_signer_refused(self):
        data = with_lenovo_key().replace(b'LENOVO', b'OTHERS')
        r = abl.classify(data)
        self.assertFalse(r.get('replace'))
        self.assertIn('LENOVO', r['error'])

    def test_other_key_refused(self):
        old = abl.LENOVO_KEY_SHA1
        abl.LENOVO_KEY_SHA1 = '0' * 40              # as if the ABL held some other vendor key
        try:
            r = abl.classify(with_lenovo_key())
        finally:
            abl.LENOVO_KEY_SHA1 = old
        self.assertFalse(r.get('replace'))
        self.assertIn('7B34B551', r['error'])

    def test_hash_list_still_wins(self):
        data = with_lenovo_key()
        abl.OEM_EFFECTIVE[abl.sha256(data)] = 'test entry'
        try:
            r = abl.classify(data)
        finally:
            del abl.OEM_EFFECTIVE[abl.sha256(data)]
        self.assertEqual(r['known'], 'test entry')
        self.assertFalse(r.get('structural'))


if __name__ == '__main__':
    unittest.main()
