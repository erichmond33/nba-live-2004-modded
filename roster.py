"""Packed player records for the US PS2 disc (SLUS_207.55)."""
import os
import struct
from pathlib import Path

root = Path(__file__).resolve().parent
source = Path(os.environ.get("NBA_LIVE_ISO", root / "input.iso")).expanduser()
# XDB.VIV / xdbplyr0.dbc
base = 2248996176
start = base + 3712
end = start + 680 * 434


def packed(row, offset, shift, mask):
    return (struct.unpack_from("<H", row, offset)[0] >> shift) & mask


def edit(row, key, value):
    offset = {"height": 100, "weight": 88}[key]
    if not 0 <= value <= 1023:
        raise ValueError("Expected a ten-bit roster value")
    old = struct.unpack_from("<H", row, offset)[0]
    struct.pack_into("<H", row, offset, (old & ~(1023 << 3)) | value << 3)
