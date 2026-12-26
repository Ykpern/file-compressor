import io
import tempfile
import unittest
from pathlib import Path
from archive_codec import compress, decompress, convert_file, CHUNK_SIZE
from block_archive import pack_blocks, restore_files


class StreamingArchiveTests(unittest.TestCase):
    def test_boundaries_and_exact_limit(self):
        for raw in (b'', b'a' * CHUNK_SIZE, bytes(range(256)) * 1000):
            self.assertEqual(decompress(compress(raw), len(raw)), raw)
            if raw:
                with self.assertRaisesRegex(ValueError, 'limit'):
                    decompress(compress(raw), len(raw)-1)

    def test_reject_trailing_truncated_and_corruption(self):
        archive = compress(b'abc' * 1000)
        for bad in (archive + b'junk', archive[:-1], archive[:4] + bytes(32) + archive[36:]):
            with self.assertRaises(ValueError):
                decompress(bad)

    def test_file_round_trip_without_overwrite_or_partial_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, packed, restored = (root / name for name in ('source', 'packed', 'restored'))
            raw = bytes(range(256)) * 2000
            source.write_bytes(raw)
            convert_file('compress', source, packed)
            self.assertEqual(decompress(packed.read_bytes()), raw)
            with self.assertRaises(ValueError):
                convert_file('decompress', packed, restored, len(raw)-1)
            self.assertFalse(restored.exists())
            self.assertFalse(list(root.glob('.archive-*')))
            convert_file('decompress', packed, restored, len(raw))
            self.assertEqual(restored.read_bytes(), raw)
            with self.assertRaises(FileExistsError):
                convert_file('compress', source, restored)
            self.assertEqual(restored.read_bytes(), raw)

    def test_block_budget_counts_repeated_references(self):
        files = {'one': 'abcabc', 'two': 'abc'}
        blocks, manifest = pack_blocks(files, 3)
        self.assertEqual(restore_files(blocks, manifest, 9), files)
        with self.assertRaisesRegex(ValueError, 'limit'):
            restore_files(blocks, manifest, 8)
        with self.assertRaisesRegex(ValueError, 'Missing'):
            restore_files({}, manifest)


if __name__ == '__main__':
    unittest.main()
