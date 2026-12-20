"""Fixed-width edits for SLUS_207.55 and AI/ACT/AIACT.VIV."""
import struct
import re

ELF = 1390592
ACT = 177985536


def gameplay(
    iso,
    gravity,
    bounce,
    reach,
    hoop,
    court,
    falls=False,
    turbo=False,
    radius=0,
    magnet=False,
    lively=False,
):
    changes = []

    def constant(offset, old, new):
        pos = ELF + offset
        n = len(old)
        actual = struct.unpack_from("<" + "I" * n, iso, pos)
        expected = (0x3C010000 | old[0],) + ((0x34210000 | old[1],) if n == 2 else ())
        if actual != expected:
            raise ValueError(f"Wrong instructions at {offset:x}: {actual}")
        bits = struct.unpack("<I", struct.pack("<f", new))[0]
        if n == 1 and bits & 65535:
            raise ValueError("Value cannot be encoded in a single LUI")
        data = struct.pack("<I", 0x3C010000 | (bits >> 16))
        if n == 2:
            data += struct.pack("<I", 0x34210000 | (bits & 65535))
        changes.append((pos, data))

    if gravity:
        # Per-step Y correction and delta-V in the free ball update.
        for off in (0x29636C, 0x2963C8, 0x299EC0):
            constant(off, (0x3C40,), gravity * 3 / 256)
        constant(0x299EB8, (0x3BC0,), gravity * 3 / 512)
    if bounce:
        # First argument to the normal impulse routine at ELF offset 2957e8.
        for off in (0x296D44, 0x297D50, 0x297D84):
            constant(off, (0x3F26, 0x6666), bounce)
    if lively or bounce:
        for off in (0x298C04, 0x298C68, 0x298EA8, 0x299048):
            constant(off, (0x3F19, 0x999A), 2.25 if lively else bounce)
    if lively:
        # Both floor contact paths use the same restitution and X/Z damping.
        for off in (0x296FF8, 0x297064):
            constant(off, (0x3F33, 0x3333), 0.90)
        for off in (0x29701C, 0x297088):
            constant(off, (0x3F4C, 0xCCCD), 0.96)

    def immediate(off, expected, value):
        if struct.unpack_from("<I", iso, ELF + off)[0] != expected:
            raise ValueError(f"Unexpected range instruction at {off:x}")
        changes.append((ELF + off, struct.pack("<H", value & 65535)))

    if court != 1:
        # Court coordinates use eighths of a foot. Preserve strict comparisons.
        for off, word in (
            (0x29B720, 0x25020178),
            (0x29B73C, 0x24630178),
            (0x29B770, 0x2402FE88),
            (0x29B790, 0x24420178),
            (0x29B7C8, 0x250200C8),
            (0x29B7D8, 0x2402FF38),
            (0x29B7F8, 0x246300C8),
            (0x29B854, 0x244200C8),
            (0x2CF154, 0x25220178),
            (0x2CF174, 0x24C30178),
            (0x2CF198, 0x252300C8),
            (0x2CF1BC, 0x252300C8),
            (0x2CF1C8, 0x24C20178),
            (0x2CF1F0, 0x252300C8),
            (0x2CF204, 0x252300C8),
            (0x2CF230, 0x24C300C8),
            (0x2CF288, 0x24C200C8),
            (0x2D1E88, 0x24C20178),
            (0x2D1EA8, 0x24C200C8),
            (0x302B5C, 0x2A220179),
            (0x302B74, 0x2A22FE88),
            (0x302B7C, 0x286200C9),
            (0x302B8C, 0x286200C9),
            (0x302B94, 0x2862FF38),
            (0x302BA4, 0x2862FF38),
        ):
            n = (word + 32768) % 65536 - 32768
            extra = int(n in (377, 201))
            immediate(off, word, round((n - extra) * court) + extra)
        # One X/Z clamp only. Does not scale the mesh or court markings.
        for off, hi, v in [
            (0x14C88C, 0x423C, 47),
            (0x14C8BC, 0xC23C, -47),
            (0x14C8DC, 0x41C8, 25),
            (0x14C8FC, 0xC1C8, -25),
        ]:
            constant(off, (hi,), v * court)
    if hoop != 10:
        # Vertical bounds, crossing checks and contact heights. No mesh changes.
        for off, hi in [
            (0x2954BC, 0x4112),
            (0x2954E0, 0x4156),
            (0x296BDC, 0x4126),
            (0x296BF8, 0x411A),
            (0x296CE4, 0x4126),
            (0x297128, 0x4108),
            (0x29749C, 0x4126),
        ]:
            constant(
                off,
                (hi,),
                struct.unpack("<f", struct.pack("<I", hi << 16))[0] + hoop - 10,
            )
        for off, hi, lo in [
            (0x296894, 0x411E, 0x9DE7),
            (0x2969D4, 0x411D, 0xECDA),
            (0x2969F4, 0x411E, 0x9DE7),
            (0x296E80, 0x411F, 0x4EF3),
            (0x297474, 0x4118, 0x9DE7),
        ]:
            constant(
                off,
                (hi, lo),
                struct.unpack("<f", struct.pack("<I", hi << 16 | lo))[0] + hoop - 10,
            )
    if magnet:
        import rim

        offset = ELF + rim.START
        changes.append((offset, rim.magnet(iso[offset : ELF + rim.END])))
    if radius:
        # Squared horizontal distance at the descending rim-plane crossing.
        # Keep the upward-crossing check and the rim contact geometry stock.
        constant(0x296A8C, (0x3F21, 0x13A3), radius * radius)
    if reach:
        # Widen the player-input gate before 2b47c8 is called.
        immediate(0x2C64B0, 0x2C620070, 753)
        # Prefer the selector scanning the first block (regular dunks).
        # The stock XOR fallback still tries type 2 if type 3 fails.
        if struct.unpack_from("<I", iso, ELF + 0x2B47F4)[0] != 0x0040902D:
            raise ValueError("Unexpected shot selector")
        changes.append((ELF + 0x2B47F4, struct.pack("<I", 0x24120003)))
        # 8 coordinate units per foot. Keep angle and minimum-range tests.
        immediate(0x2B46C8, 0x2C420049, 753)
        immediate(0x2B4814, 0x24430040, 752)
        # Replace the upper bound load with a 94-foot limit in the shared
        # animation selector. The following signed comparison stays intact.
        if struct.unpack_from("<4I", iso, ELF + 0x2B1964) != (
            0x96030262,
            0x8FA20004,
            0x0043102A,
            0x14400088,
        ):
            raise ValueError("Unexpected animation selection code")
        changes.append((ELF + 0x2B1968, struct.pack("<I", 0x240202F0)))
        # Paired player-distance tests before the pass path calls 2b3b90.
        immediate(0x2F7860, 0x2C4200A1, 753)
        immediate(0x2F7870, 0x2C420119, 753)
        immediate(0x2F79A4, 0x2C420081, 753)
        pos = ACT + 0xB960
        table = iso[pos : pos + 13581]
        if not table.startswith(b"DUNK\r\ndunktable\r\n97"):
            raise ValueError("Wrong action table")
        counts = [0, 0]
        for line in re.finditer(rb"[^\r]+", table):
            tokens = list(re.finditer(rb"\S+", line.group()))
            if len(tokens) != 47 or tokens[3].group() not in (
                b"DUNK_REG",
                b"DUNK_ALLEYOOP",
            ):
                continue
            counts[tokens[3].group() == b"DUNK_ALLEYOOP"] += 1
            upper = tokens[23]
            if not 0 < float(upper.group()) <= 3:
                raise ValueError("Unexpected dunk parameter")
            width = len(upper.group())
            value = b"4" if width == 1 else b"4.0".ljust(width, b"0")
            if len(value) != width or float(value) <= float(upper.group()):
                continue
            changes.append((pos + line.start() + upper.start(), value))
        if counts != [54, 8]:
            raise ValueError(counts)
    if falls:
        image = iso[ELF : ELF + 5569808]
        # Swap existing lookup slots. Each animation remains registered once.
        slots = {}
        for slot in range(0x4A594C, 0x4A5A2C, 4):
            ptr = image[slot : slot + 4]
            off = int.from_bytes(ptr, "little") - 0xFF000
            key = image[off : off + 40].split(bytes(1))[0]
            slots[key] = (ELF + slot, ptr)
        names = [key for key in slots if b"STUMBLE" in key]
        if len(names) != 12:
            raise ValueError("Unexpected animation registry")
        for name in names:
            fall = name.replace(b"STUMBLE", b"FALL")
            a, x = slots[name]
            b, y = slots[fall]
            changes.extend([(a, y), (b, x)])
    if turbo:
        pos = ACT + 0x10DF0
        length = 45513
        loco = iso[pos : pos + length]
        header = ACT + 0xA8
        if iso[header : header + 11] != length.to_bytes(3, "big") + b"loco.act":
            raise ValueError("Unexpected loco directory entry")
        lines = loco.split(b"\r\n")
        count = 0
        for i, line in enumerate(lines):
            parts = line.split(b";")
            if len(parts) != 6 or parts[0] != b"w":
                continue
            if not re.fullmatch(
                rb"(cputransdrib|drib|def|offball)jog(big|sml)(skip)?", parts[2]
            ):
                continue
            if not re.fullmatch(rb"(drib|def|offball)turbo(big|sml)", parts[3]):
                continue
            if b"fv;" + parts[3] + b";" not in loco:
                raise ValueError("Missing turbo action")
            parts[2], parts[3] = parts[3], parts[2]
            lines[i] = b";".join(parts)
            count += 1
        result = b"\r\n".join(lines)
        if count != 47 or len(result) != length or not result.endswith(b"*\r\n"):
            raise ValueError((count, len(result)))
        changes.append((pos, result))
    return sorted(changes)
