import unittest
import mmap
from roster import source
from physics import gameplay, ELF, ACT


@unittest.skipUnless(source.is_file(), "USA disc image required")
class LoadingTests(unittest.TestCase):
    def setUp(self):
        f = source.open("rb")
        self.addCleanup(f.close)
        self.iso = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        self.addCleanup(self.iso.close)

    def changed(self, offset, size, **flags):
        data = bytearray(self.iso[offset : offset + size])
        for pos, value in gameplay(
            self.iso, 1, 0, flags.pop("reach", False), 10, 1, **flags
        ):
            if offset <= pos < offset + size:
                data[pos - offset : pos - offset + len(value)] = value
        return data

    def test_animation_registry(self):
        image = self.changed(ELF, 5569808, falls=True)
        self.assertEqual(image.count(b"STUMBLE"), 12)
        p = 0x4A594C
        orig = self.iso[ELF + p : ELF + 0x4A5A2C]
        edited = image[p:0x4A5A2C]
        self.assertCountEqual(
            [orig[i : i + 4] for i in range(0, len(orig), 4)],
            [edited[i : i + 4] for i in range(0, len(edited), 4)],
        )
        self.assertNotEqual(orig, edited)

    def test_movement(self):
        a = self.changed(ACT, 145373, turbo=True)
        self.assertEqual(a[:236], self.iso[ACT : ACT + 236])
        old = self.iso[ACT + 0x10DF0 : ACT + 0x10DF0 + 45513].splitlines()
        new = a[0x10DF0 : 0x10DF0 + 45513].splitlines()
        self.assertEqual(list(map(len, old)), list(map(len, new)))
        self.assertEqual(sum(x != y for x, y in zip(old, new)), 47)

    def test_dunk(self):
        a = self.changed(ACT, 145373, reach=True)
        rows = [
            r.split()
            for r in a[0xB960 : 0xB960 + 13581].split(b"\r\n")
            if len(r.split()) == 47
        ]
        self.assertEqual(len(rows), 97)
        orig = self.iso[ACT + 0xB960 : ACT + 0xB960 + 13581]
        before = [r.split() for r in orig.split(b"\r\n") if len(r.split()) == 47]
        counts = {b"DUNK_REG": 0, b"DUNK_ALLEYOOP": 0}
        for old, new in zip(before, rows):
            if old[3] in counts:
                counts[old[3]] += 1
                self.assertEqual(float(new[23]), 4)
                self.assertEqual(len(old[23]), len(new[23]))
                old[23] = new[23]
            self.assertEqual(old, new)
        self.assertEqual(list(counts.values()), [54, 8])
        changes = dict(gameplay(self.iso, 1, 0, True, 10, 1))
        for off, value in [
            (0x2B46C8, 753),
            (0x2B4814, 752),
            (0x2F7860, 753),
            (0x2F7870, 753),
            (0x2F79A4, 753),
        ]:
            self.assertEqual(int.from_bytes(changes[ELF + off], "little"), value)

    def test_court(self):
        for scale in (0.5, 1.5, 2):
            c = dict(gameplay(self.iso, 1, 0, False, 10, scale))
            for off, n in [
                (0x29B720, 376),
                (0x29B7D8, -200),
                (0x2CF230, 200),
                (0x2D1E88, 376),
            ]:
                self.assertEqual(
                    int.from_bytes(c[ELF + off], "little", signed=True), int(n * scale)
                )

    def test_reach_and_rim(self):
        import struct

        changes = dict(gameplay(self.iso, 1, 0, True, 10, 1, radius=6))
        self.assertEqual(changes[ELF + 0x2B1968], struct.pack("<I", 0x240202F0))
        hi, lo = struct.unpack("<II", changes[ELF + 0x296A8C])
        self.assertEqual((hi, lo), (0x3C014210, 0x34210000))
        self.assertNotIn(ELF + 0x29692C, changes)
        self.assertNotIn(ELF + 0x296A8C, dict(gameplay(self.iso, 1, 0, True, 10, 1)))

    def test_raptors(self):
        from combined import patches, start, packed

        old = dict(patches(self.iso))[start]
        new = dict(patches(self.iso, raptors=True))[start]
        count = 0
        for p in range(0, len(new), 434):
            if packed(old[p : p + 434], 208, 6, 127) == 26:
                old[p + 280 : p + 300] = bytes([100]) * 20
                count += 1
        self.assertEqual(count, 14)
        self.assertEqual(old, new)

    def test_lively_rebounds(self):
        import struct

        old = dict(gameplay(self.iso, 1, 1.75, True, 10, 1))
        new = dict(gameplay(self.iso, 1, 1.75, True, 10, 1, lively=True))
        expected = {
            0x298C04: 2.25,
            0x298C68: 2.25,
            0x298EA8: 2.25,
            0x299048: 2.25,
            0x296FF8: 0.9,
            0x297064: 0.9,
            0x29701C: 0.96,
            0x297088: 0.96,
        }
        self.assertEqual(
            {k - ELF for k in old.keys() | new.keys() if old.get(k) != new.get(k)},
            set(expected),
        )
        for off, value in expected.items():
            hi, lo = struct.unpack("<II", new[ELF + off])
            self.assertEqual((hi >> 16, lo >> 16), (0x3C01, 0x3421))
            self.assertEqual(
                struct.pack("<HH", lo & 65535, hi & 65535), struct.pack("<f", value)
            )

    def test_gameplay_presets(self):
        import struct
        from sliders import PRESETS, slider_patches

        changes = dict(slider_patches(self.iso))
        self.assertEqual(len(changes), 17)
        for offset in PRESETS:
            base = ELF + offset
            original = list(struct.unpack_from("<50I", self.iso, base))
            expected = original.copy()
            for slot in (1, 14, 15, 21, 22, 23, 24, 25, 26, 28):
                expected[slot] = 100
            actual = list(original)
            for i in range(50):
                if base + 4 * i in changes:
                    actual[i] = struct.unpack("<I", changes[base + 4 * i])[0]
            self.assertEqual(actual, expected)

    def test_v8_slider_endpoints(self):
        import struct
        from sliders import overdrive_patches

        changes = dict(overdrive_patches(self.iso))
        self.assertEqual(len(changes), 10)
        for slot, expected in [
            (1, 183),
            (15, 48),
            (21, 300),
            (22, 300),
            (23, 300),
            (24, 150),
            (25, 150),
            (26, 450),
            (14, 0.8),
            (28, 4),
        ]:
            entry = struct.unpack_from("<I", self.iso, ELF + 0x510290 + 4 * (slot - 1))[
                0
            ]
            pos = ELF + entry - 0xFF000 + (4 if slot == 28 else 12)
            if slot in (14, 28):
                lo = self.iso[pos + 4 : pos + 6] if slot == 14 else bytes(2)
                actual = struct.unpack("<f", lo + changes[pos])[0]
            else:
                actual = struct.unpack("<h", changes[pos])[0]
            self.assertAlmostEqual(actual, expected)

    def test_mavericks(self):
        from combined import patches, start, packed

        data = dict(patches(self.iso, True, True, True))[start]
        teams = {4: [], 26: []}
        for p in range(0, len(data), 434):
            row = data[p : p + 434]
            team = packed(row, 208, 6, 127)
            if team in teams:
                teams[team].append(tuple(packed(row, k, 3, 1023) for k in (100, 88)))
                self.assertEqual(row[280:300], bytes([99 if team == 4 else 100]) * 20)
        self.assertEqual(len(teams[4]), 14)
        self.assertEqual(teams[4], teams[26])
