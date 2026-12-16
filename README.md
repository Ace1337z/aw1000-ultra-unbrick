# AW1000 Ultra Unbrick Guide

Recovery notes for an AW1000 Ultra (Telstra 5G Modem 2, MediaTek MT6890/T750, eMMC, A/B slots, LK bootloader) that no longer boots its OS but still enumerates USB.

Typical failure this guide covers: slot A was flashed with a bad image, LK keeps selecting A (`ab_boot_success: 1` means no automatic fallback), and the kernel panics with `VFS: Unable to mount root fs on unknown-block(0,0)`. Slot B (vendor firmware) is normally intact.

Recovery outline: force the slot selector to B over USB with MediaTek's Download Agent (DA), boot the vendor slot, then repair slot A from there.

## Documents

- [docs/UNBRICK-AGENT-PROMPT.md](docs/UNBRICK-AGENT-PROMPT.md) - a precise, copy-paste prompt for an AI agent that will walk through the recovery.
- [docs/SLOT-RECORDS.md](docs/SLOT-RECORDS.md) - the 16-byte `misc` slot records (force B, arm A as trial, commit A).
- [tools/slot_record.py](tools/slot_record.py) - builds or decodes those records.

## Not included, on purpose

- **Vendor DA binaries.** These are proprietary MediaTek blobs. Use the eMMC DA extracted from your own unit's firmware; a generic NAND DA fails with `Load is NAND project ... All storage init fail`.
- **Partition images or `misc` backups.** They contain per-device identity, calibration data, IMEI and MAC addresses. Keep them private.

## Warning

Writing the wrong partition or offset can permanently destroy modem calibration or leave the unit unbootable. Back up `misc` before writing anything, and read the guide fully first.


## Website

AW1000 Ultra firmware, compatibility, pricing and recovery notes: [https://aw1000ultra.cv/](https://aw1000ultra.cv/)
