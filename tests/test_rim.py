"""Exercise the emitted MIPS words, including the branch delay slots."""
import struct
import unittest
from roster import source
from physics import ELF
from rim import START, END, magnet


def bits(x):
    return struct.unpack("<I", struct.pack("<f", x))[0]


def run(code, x, z, vy):
    reg = [0] * 32
    reg[2] = 0x1000
    reg[31] = 0xDEAD
    mem = {
        0: bits(x),
        4: bits(11),
        8: bits(z),
        12: bits(1),
        16: bits(vy),
        20: bits(2),
        36: bits(41.75 if x >= 0 else -41.75),
    }
    pc = 0
    pending = None
    for _ in range(50):
        if pc == 0xDEAD:
            return reg[2], mem
        assert -2 <= pc < len(code)
        w = code[pc] if pc >= 0 else [0x03E00008, 0x0000102D][pc + 2]
        op = w >> 26
        a, t, d = w >> 21 & 31, w >> 16 & 31, w >> 11 & 31
        u = w & 65535
        n = u - 65536 if u >= 32768 else u
        next_pc = pending if pending is not None else pc + 1
        pending = None
        if op == 0:
            k = w & 63
            if k == 8:
                pending = reg[a]
            elif k == 0:
                reg[d] = (reg[t] << (w >> 6 & 31)) & 0xFFFFFFFF
            elif k == 2:
                reg[d] = reg[t] >> (w >> 6 & 31)
            elif k == 43:
                reg[d] = int(reg[a] < reg[t])
            elif k == 45:
                reg[d] = reg[a] + reg[t]
            else:
                raise AssertionError(hex(w))
        elif op in (1, 4, 5):
            take = {1: reg[a] < 0x80000000, 4: reg[a] == reg[t], 5: reg[a] != reg[t]}[
                op
            ]
            if take:
                pending = pc + 1 + n
        elif op == 35:
            reg[t] = mem[reg[a] + n - 0x1000]
        elif op == 43:
            mem[reg[a] + n - 0x1000] = reg[t]
        elif op == 15:
            reg[t] = u << 16
        elif op == 13:
            reg[t] = reg[a] | u
        elif op == 14:
            reg[t] = reg[a] ^ u
        elif op == 9:
            reg[t] = reg[a] + n
        else:
            raise AssertionError(hex(w))
        reg[0] = 0
        pc = next_pc
    raise AssertionError("no return")


@unittest.skipUnless(source.is_file(), "USA disc image required")
class RimTests(unittest.TestCase):
    def test_paths(self):
        with source.open("rb") as f:
            f.seek(ELF + START - 8)
            code = struct.unpack("<39I", f.read(END - START + 8))
        self.assertEqual(code[:2], (0x03E00008, 0x0000102D))
        code = struct.unpack("<37I", magnet(struct.pack("<37I", *code[2:])))
        for side in (-1, 1):
            for x in (0, 32, 33, 38, 41.75, 45, 50, 60):
                for z in (-9, -5, 0, 3, 7, 8):
                    for vy in (-1, 0, 1):
                        result, m = run(code, x * side, z, vy)
                        snap = vy < 0 and 33 <= x < 50 and abs(z) < 8
                        self.assertEqual(
                            result,
                            int(snap or (40.54 <= x <= 43.625 and abs(z) <= 3.375)),
                        )
                        self.assertEqual(m[0], bits(side * (41.75 if snap else x)))
                        self.assertEqual(m[8], bits(0 if snap else z))
                        self.assertEqual(m[16], bits(vy))
                        self.assertEqual(
                            (m[12], m[20]), (0, 0) if snap else (bits(1), bits(2))
                        )

    def test_rebounds_keep_stock_hoop_routine(self):
        from physics import gameplay
        import mmap

        with source.open("rb") as f, mmap.mmap(
            f.fileno(), 0, access=mmap.ACCESS_READ
        ) as iso:
            changes = gameplay(iso, 1, 1.75, True, 10, 1, radius=6, lively=True)
            for p, data in changes:
                self.assertTrue(p + len(data) <= ELF + START or p >= ELF + END)
            self.assertIn(ELF + 0x297D84, dict(changes))
