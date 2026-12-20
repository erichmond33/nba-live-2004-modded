"""Build and verify one NBA Live 2004 USA arcade disc."""
import ctypes
import os
import sys
from collections import Counter
import mmap
import struct
import shutil
from roster import root, source, start, end, base, packed, edit

dest = root / "Live 04 - Arcade v8.iso"
cfg = 2250369024
sizes = {
    11: (120, 600),
    20: (20, 10),
    2: (None, 600),
    1: (None, 10),
    8: (120, 10),
    5: (20, 600),
}
mixed = [(20, 600), (120, 10), (20, 10), (120, 600), (100, 300)]


def patches(iso, raptors=False, spurs=False, mavericks=False):
    if struct.unpack_from("<5I", iso, base + 32) != (225, 680, 3712, 298836, 434):
        raise ValueError("Wrong disc layout")
    original = iso[cfg : cfg + 234]
    if not original.startswith(
        b"\n//--------- These variables"
    ) or not original.rstrip().endswith(b"r_dmabuffersize 275000"):
        raise ValueError("Unexpected startup config")
    config = (
        original[original.index(b"fe_tracelayouts") :].rstrip()
        + b"\r\nr_ballscale 2.0\r\n"
    )
    if len(config) > len(original):
        raise ValueError("Config too large")
    data = bytearray(iso[start:end])
    counts = Counter()
    mixed_teams = {4, 26} if mavericks else {26}
    for i in range(680):
        row = memoryview(data)[434 * i : 434 * (i + 1)]
        team = packed(row, 208, 6, 127)
        if spurs and team == 24:
            row[280:300] = bytes([99]) * 20
            continue
        if (team not in sizes and team not in mixed_teams) or not 60 <= packed(
            row, 100, 3, 1023
        ) <= 96:
            continue
        h, w = mixed[counts[team] % len(mixed)] if team in mixed_teams else sizes[team]
        counts[team] += 1
        if h is not None:
            edit(row, "height", h)
        edit(row, "weight", w)
        if raptors and team == 26:
            row[280:300] = bytes([100]) * 20
        if team == 4:
            row[280:300] = bytes([99]) * 20
    expected = {11: 14, 20: 15, 2: 15, 1: 14, 8: 13, 5: 15, 26: 14}
    if mavericks:
        expected[4] = 14
    if counts != expected:
        raise ValueError(counts)
    return [(start, data), (cfg, config.ljust(len(original)))]


def verify(iso, changes, path=dest):
    with path.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as out:
        if len(out) != len(iso):
            raise ValueError("Disc size differs")
        last = 0
        for offset, data in changes + [(len(iso), b"")]:
            for i in range(last, offset, 8388608):
                j = min(i + 8388608, offset)
                if iso[i:j] != out[i:j]:
                    raise ValueError(f"Unexpected changes near {i}")
            last = offset + len(data)
            if out[offset:last] != data:
                raise ValueError(f"Patch mismatch at {offset}")


def build():
    import argparse
    import json
    from physics import gameplay
    from sliders import slider_patches, overdrive_patches

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--gravity", type=float, choices=[0.25, 0.5, 0.75, 1], default=1
    )
    parser.add_argument(
        "--bounce",
        type=float,
        choices=[0, 1.25, 1.75, 2.5],
        default=1.75,
        help="0 restores original contact values",
    )
    parser.add_argument("--hoop", type=int, choices=[6, 8, 10, 12, 14], default=10)
    parser.add_argument("--court", type=float, choices=[0.5, 1, 1.5, 2], default=1)
    parser.add_argument("--no-reach", action="store_true")
    parser.add_argument(
        "--classic-rebounds",
        action="store_true",
        help="Use v5 backboard and floor response",
    )
    parser.add_argument(
        "--magnet",
        action="store_true",
        help="Experimental. May trap rebounds in the rim.",
    )
    parser.add_argument("--rim-radius", type=int, choices=[0, 2, 4, 6, 8], default=6)
    parser.add_argument("--falls", action="store_true")
    parser.add_argument("--turbo", action="store_true")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if not source.is_file():
        parser.error(
            "Provide input.iso or set NBA_LIVE_ISO to your original USA disc image."
        )
    if source.resolve() == dest.resolve():
        parser.error("The input must be the original disc, not the generated build.")
    state = root / "arcade-v8-settings.json"
    options = dict(
        lively=not args.classic_rebounds,
        magnet=args.magnet,
        radius=args.rim_radius,
        falls=args.falls,
        turbo=args.turbo,
        gravity=args.gravity,
        bounce=args.bounce,
        reach=not args.no_reach,
        hoop=args.hoop,
        court=args.court,
    )
    with source.open("rb") as f, mmap.mmap(
        f.fileno(), 0, access=mmap.ACCESS_READ
    ) as iso:
        roster = patches(iso, raptors=True, spurs=True, mavericks=True)
        sliders = slider_patches(iso) + overdrive_patches(iso)
        previous = json.loads(state.read_text()) if state.exists() else None
        if dest.exists():
            old = gameplay(iso, **previous) if previous else []
            verify(iso, sorted(old + sliders + roster))
            if args.verify or previous == options:
                print("Verified", dest, previous)
                return
        elif args.verify:
            raise FileNotFoundError(dest)
        changes = sorted(gameplay(iso, **options) + sliders + roster)
        tmp = dest.with_suffix(".building")
        if tmp.exists():
            raise FileExistsError(tmp)
        cloned = (
            sys.platform == "darwin"
            and ctypes.CDLL(None).clonefile(os.fsencode(source), os.fsencode(tmp), 0)
            == 0
        )
        if not cloned:
            with tmp.open("xb") as g:
                shutil.copyfileobj(f, g, 4194304)
        with tmp.open("r+b") as g:
            for offset, data in changes:
                g.seek(offset)
                g.write(data)
        verify(iso, changes, tmp)
        os.replace(tmp, dest)
        state.write_text(json.dumps(options, indent=2) + "\n")
        print("Verified", dest, options)


if __name__ == "__main__":
    build()
