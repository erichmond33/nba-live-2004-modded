"""NBA Live 2004 USA gameplay preset defaults, indexed by the settings menu."""
import struct
from physics import ELF

# Each preset begins with its style ID. The next 49 words are the menu values.
PRESETS = (0x533AB0, 0x533B78)
CONTROL_TABLE = 0x4FCA58
# Menu IDs follow alphabetic control names, excluding the background.
# Each tuple records the expected stock value for style 1 and style 0.
BOOSTS = {
    37: ("PLAYER_SPEED", 75, 60),
    44: ("USER_BALL_HANDLING", 75, 50),
    49: ("USER_DUNK_FREQUENCY", 100, 50),
    59: ("USER_SHORT_RANGE_SHOOTING", 55, 50),
    55: ("USER_MEDIUM_RANGE_SHOOTING", 60, 50),
    54: ("USER_LONG_RANGE_SHOOTING", 65, 50),
    50: ("USER_DUNK_PERCENTAGE", 85, 50),
    53: ("USER_LAYUP_PERCENTAGE", 80, 50),
    43: ("USER_ADJUSTED_SHOT_PERCENTAGE", 100, 50),
    58: ("USER_RELEASE_SHOT_PERCENTAGE", 100, 50),
}


def slider_patches(iso):
    ids = struct.unpack_from("<49I", iso, ELF + CONTROL_TABLE)
    if len(set(ids)) != 49 or not BOOSTS.keys() <= set(ids):
        raise ValueError("Unexpected gameplay menu control IDs")
    changes = []
    for preset, offset in enumerate(PRESETS):
        pos = ELF + offset
        values = struct.unpack_from("<50I", iso, pos)
        if values[0] != 1 - preset or max(values) > 100:
            raise ValueError("Unrecognized gameplay preset")
        for slot, control in enumerate(ids, 1):
            if control not in BOOSTS:
                continue
            spec = BOOSTS[control]
            if values[slot] != spec[preset + 1]:
                raise ValueError(f"Unexpected default for {spec[0]}")
            if values[slot] != 100:
                changes.append((pos + slot * 4, struct.pack("<I", 100)))
    return changes


# SLUS_207.55: 27d510 divides by 100, then 27d560 dispatches by slot.
# Increase only the upper endpoint of the linear conversion for each user
# slider. The menu and profile format keep their original 0..100 scale.
INTEGER_RANGES = {
    # slot: (handler, low, high, desired equivalent on the stock slider)
    1: (0x27D598, 40, 150, 130),
    15: (0x27D860, -16, 16, 200),
    21: (0x27D9D8, -100, 100, 200),
    22: (0x27DA18, -100, 100, 200),
    23: (0x27DA58, -100, 100, 200),
    24: (0x27DA98, -50, 50, 200),
    25: (0x27DAD8, -50, 50, 200),
    26: (0x27DB18, -150, 150, 200),
}


def overdrive_patches(iso):
    changes = []

    def handler(slot, expected):
        entry = struct.unpack_from("<I", iso, ELF + 0x510290 + 4 * (slot - 1))[0]
        if entry != expected + 0xFF000:
            raise ValueError(f"Unexpected slider handler for slot {slot}")
        return ELF + expected

    for slot, (offset, low, high, target) in INTEGER_RANGES.items():
        pos = handler(slot, offset)
        if struct.unpack_from("<4I", iso, pos) != (
            0x24040000 | (low & 65535),
            0x4600A306,
            0x0C0DF11E,
            0x24050000 | high,
        ):
            raise ValueError(f"Unexpected slider conversion at {offset:x}")
        upper = low + (high - low) * target // 100
        changes.append((pos + 12, struct.pack("<h", upper)))

    # Handling: -0.4..0.4 becomes -0.4..0.8. Release: 0..2 becomes 0..4.
    pos = handler(14, 0x27D810)
    if struct.unpack_from("<3I", iso, pos + 12) != (0x3C013ECC, 0x3421CCCD, 0x44817000):
        raise ValueError("Unexpected ball handling conversion")
    changes.append((pos + 12, struct.pack("<H", 0x3F4C)))
    pos = handler(28, 0x27DBBC)
    if struct.unpack_from("<3I", iso, pos) != (0x44806800, 0x3C014000, 0x44817000):
        raise ValueError("Unexpected release conversion")
    changes.append((pos + 4, struct.pack("<H", 0x4080)))
    return sorted(changes)
