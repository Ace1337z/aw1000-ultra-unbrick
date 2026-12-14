# A/B slot records in `misc`

LK (the bootloader) picks the boot slot from a 16-byte record at offset `0x800` inside the `misc` partition.

## Layout

```
+0x00  magic     4 bytes   00 41 42 30  ("AB0\0")
+0x04  reserved  4 bytes   zero
+0x08  slot A    4 bytes   priority, tries, success, unused
+0x0C  slot B    4 bytes   priority, tries, success, unused
```

Higher priority wins. `tries > 0` with `success == 0` is a trial boot: one failed boot falls back to the other slot. `success == 1` with `tries == 0` is a committed slot and removes the automatic fallback.

## Records

| Purpose | 16 bytes (hex) | Meaning |
|---|---|---|
| Force slot B (vendor fallback) | `0041423000000000000000010f030101` | A prio 0 tries 0 success 0; B prio 15 tries 3 success 1 |
| Arm slot A as trial | `0041423000000000 0f010001 0e000101` | A prio 15 tries 1 success 0; B prio 14 tries 0 success 1 |
| Commit slot A | `0041423000000000 0f000101 0e000101` | A prio 15 tries 0 success 1; B prio 14 tries 0 success 1 |

Generate or decode them with `tools/slot_record.py`.

## Where the record lives

- On eMMC the `misc` partition starts at offset `0x8000`, so the record is at absolute `0x8800` (used with the DA).
- From a running Linux on the unit it is `/dev/mmcblk0p1`, offset `0x800` (2048).

## Commands

Back up the full `misc` first, then read the record:

```sh
dd if=/dev/mmcblk0p1 of=/tmp/misc.before.bin
dd if=/dev/mmcblk0p1 bs=1 skip=2048 count=16 2>/dev/null | hexdump -v -e '1/1 "%02x"'
```

Write a record from a running Linux:

```sh
python3 tools/slot_record.py --a 15,1,0,1 --b 14,0,1,1 -o /tmp/rec16.bin
dd if=/tmp/rec16.bin of=/dev/mmcblk0p1 bs=1 seek=2048 conv=notrunc,fsync
```

Write a record over the DA (mtkclient):

```sh
python3 mtk.py wo 0x8800 16 /tmp/rec16.bin
```

Verify after every write:

```sh
dd if=/dev/mmcblk0p1 bs=1 skip=2048 count=16 2>/dev/null | hexdump -v -e '1/1 "%02x"'
```

## Trial-then-commit

A trial record is the safe way to arm a newly flashed slot: if it does not boot, the bootloader falls back to the other slot by itself. A healthy install can commit the slot from inside the OS after boot (an init script rewrites the record to `success=1`, `tries=0`), so the slot becomes the default only once it has proven it boots. This is why flashing tools should write a trial record, not a committed one.

## Safety

- Back up the whole `misc` partition before writing.
- Prefer trial records over commit records: a bad boot then falls back by itself.
- Never write `nvdata`, `proinfo`, `nvram`, `para`, `fibo_para`, `board_data*`, `cert*` or `rootfs_sig*`.
- The DA cannot write `boot_a` on this unit; repair boot only from a running good slot.
