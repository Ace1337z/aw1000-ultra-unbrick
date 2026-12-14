#!/usr/bin/env python3
"""Build or decode the 16-byte MediaTek A/B slot record at misc+0x800.

Layout:
    +0x00  magic    4 bytes  00 41 42 30 ("AB0\\0")
    +0x04  reserved 4 bytes  zero
    +0x08  slot A   4 bytes  priority, tries, success, unused
    +0x0C  slot B   4 bytes  priority, tries, success, unused

Examples:
    # force slot B (vendor fallback; A demoted)
    ./slot_record.py --a 0,0,0,1 --b 15,3,1,1
    # arm slot A as a trial (one failed boot falls back to B)
    ./slot_record.py --a 15,1,0,1 --b 14,0,1,1
    # commit slot A
    ./slot_record.py --a 15,0,1,1 --b 14,0,1,1
    # decode an existing record
    ./slot_record.py --decode /tmp/rec16.bin
"""
import argparse

MAGIC = b"\x00AB0"
NAMES = ("priority", "tries", "success", "unused")


def parse_slot(text):
    parts = [int(p, 0) for p in text.split(",")]
    if len(parts) != 4:
        raise argparse.ArgumentTypeError("expected priority,tries,success,unused")
    for p in parts:
        if not 0 <= p <= 255:
            raise argparse.ArgumentTypeError("values must be 0-255")
    return bytes(parts)


def decode(raw):
    if len(raw) != 16 or raw[:4] != MAGIC:
        raise SystemExit("not a 16-byte AB0 record")
    for slot, off in (("A", 8), ("B", 12)):
        vals = dict(zip(NAMES, raw[off:off + 4]))
        print("slot " + slot + ": " + " ".join(k + "=" + str(v) for k, v in vals.items()))


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--a", type=parse_slot, help="slot A: priority,tries,success,unused")
    ap.add_argument("--b", type=parse_slot, help="slot B: priority,tries,success,unused")
    ap.add_argument("-o", "--out", help="write the 16 raw bytes to this file")
    ap.add_argument("--decode", metavar="FILE", help="decode a 16-byte record file")
    args = ap.parse_args()

    if args.decode:
        with open(args.decode, "rb") as f:
            decode(f.read())
        return
    if args.a is None or args.b is None:
        ap.error("need --a and --b (or --decode)")

    rec = MAGIC + b"\x00" * 4 + args.a + args.b
    print("hex: " + rec.hex())
    if args.out:
        with open(args.out, "wb") as f:
            f.write(rec)
        print("wrote " + args.out + " (16 bytes)")


if __name__ == "__main__":
    main()
