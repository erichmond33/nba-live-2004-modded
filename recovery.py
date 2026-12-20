"""Rebuild from stock, allowing only player height and weight changes."""
import ctypes, mmap, os, shutil, sys
from combined import patches, verify
from roster import root, source, start, end, packed

target = root / "Live 04 - Arcade Recovery.iso"


def build():
    with source.open("rb") as f, mmap.mmap(
        f.fileno(), 0, access=mmap.ACCESS_READ
    ) as iso:
        data = dict(patches(iso))[start]
        if len(data) != end - start:
            raise ValueError("Roster length changed")
        allowed = {88: 0xF8, 89: 0x1F, 100: 0xF8, 101: 0x1F}
        for i, (a, b) in enumerate(zip(iso[start:end], data)):
            if (a ^ b) & ~allowed.get(i % 434, 0):
                raise ValueError(f"Unexpected field at {i}")
        if (
            max(
                packed(data[i : i + 434], 100, 3, 1023)
                for i in range(0, len(data), 434)
            )
            != 120
        ):
            raise ValueError("Unexpected height cap")
        changes = [(start, data)]
        if target.exists():
            verify(iso, changes, target)
        else:
            tmp = target.with_suffix(".building")
            if tmp.exists():
                raise FileExistsError(tmp)
            if (
                sys.platform != "darwin"
                or ctypes.CDLL(None).clonefile(os.fsencode(source), os.fsencode(tmp), 0)
                != 0
            ):
                with tmp.open("xb") as out:
                    shutil.copyfileobj(f, out, 4194304)
            with tmp.open("r+b") as out:
                out.seek(start)
                out.write(data)
            verify(iso, changes, tmp)
            os.replace(tmp, target)
        print("Verified", target)


if __name__ == "__main__":
    build()
