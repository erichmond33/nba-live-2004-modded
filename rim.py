"""SLUS 207.55: replace the horizontal part of the near-hoop predicate."""
import struct
import hashlib

START = 0x295504
END = 0x295598


def magnet(stock):
    if (
        hashlib.sha256(stock).hexdigest()
        != "2ad6671bb95abf52cca660bfe06e355974c3a25fb5dcaa4399cdc1634939eda4"
    ):
        raise ValueError("Unrecognized hoop bounds routine")
    # Entry: v0 = ball. The original vertical checks have already passed.
    # Use positive float magnitudes as unsigned integers. Fail returns at 54fc.
    words = [
        0x8C480000,  # lw t0,x(v0)
        0x8C490008,  # lw t1,z(v0)
        0x8C4A0010,  # lw t2,vy(v0)
        0x00084040,
        0x00094840,  # strip signs via left then logical right
        0x00084042,
        0x00094842,
        0x05410010,  # bgez t2, stock (word 24)
        0x3C0B4100,  # 8 ft
        0x012B582B,  # sltu t3,t1,t3
        0x1160FFF3,  # beqz t3,fail
        0x3C0B4204,  # 33 ft
        0x010B582B,  # sltu t3,t0,t3
        0x1560FFF0,  # bnez t3,fail
        0x3C0B4248,  # 50 ft
        0x010B582B,
        0x1160FFED,  # beqz t3,fail
        0x8C4C0024,  # signed hoop X
        0xAC400008,  # center Z
        0xAC4C0000,  # center X
        0xAC40000C,  # clear horizontal velocity
        0xAC400014,  # clear vz
        0x03E00008,  # jr ra
        0x24020001,  # return true
        0x3C0B4058,  # stock |z| <= 3.375
        0x0169582B,
        0x1560FFE3,
        0x3C0B4222,
        0x356B277A,  # stock min |x|
        0x010B582B,
        0x1560FFDF,
        0x3C0B422E,
        0x356B8000,  # stock max |x|
        0x0168102B,
        0x00000000,
        0x03E00008,
        0x38420001,
    ]
    return struct.pack("<37I", *words)
