import unittest

from roster import edit, packed


class RosterTests(unittest.TestCase):
    def test_size_edits_preserve_neighbor_bits(self):
        for key, offset, value in (("height", 100, 120), ("weight", 88, 600)):
            with self.subTest(key=key):
                row = bytearray([0xFF] * 434)
                edit(row, key, value)
                self.assertEqual(packed(row, offset, 3, 1023), value)
                self.assertEqual(row[offset] & 7, 7)
                self.assertEqual(row[offset + 1] & 0xE0, 0xE0)
                self.assertEqual(row[:offset] + row[offset + 2 :], b"\xff" * 432)

    def test_out_of_range_values_rejected(self):
        for value in (-1, 1024):
            with self.assertRaises(ValueError):
                edit(bytearray(434), "height", value)
