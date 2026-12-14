# Prompt: unbrick an AW1000 Ultra (panic loop on slot A)

Copy the block below into an AI agent that has terminal access. Fill the `<...>` placeholders with your own files and paths first.

---

You are helping me unbrick an AW1000 Ultra (Telstra 5G Modem 2, MediaTek MT6890/T750, eMMC, A/B slots, LK bootloader). Follow the procedure below precisely. Do not improvise writes to partitions not listed here.

**Symptom**
- Router boots the kernel, then panics: `/dev/root: Can't lookup blockdev`, `VFS: Unable to mount root fs on unknown-block(0,0)`, watchdog resets every ~40 s.
- UART (921600 8N1) shows LK keeps selecting the broken slot: `[AB] ab_suffix: _a, ab_retry: 0, ab_boot_success: 1`. `ab_boot_success: 1` means no automatic fallback to slot B.
- Slot B (vendor firmware) is intact and was never written.

**What does NOT work (do not waste time)**
- UART shell commands: LK ignores console input; there is no OS.
- LK fastboot: only reachable via the USB "enter fastboot" event / GPIO178 button, not UART.
- `mtk.py --loader <DA>`: the client ignores `--loader` in preloader mode and uploads its bundled DA.
- DA write of `boot_a`: security-denied by design.

**Hardware needed**
- USB data cable from the router's device port to the PC. USB is the only data path for the DA step.
- Optional: UART adapter at 921600 8N1 for observation only.

**Prerequisites (ask me for these; stop if any is missing)**
- `mtkclient` (bkerler) installed with `pyusb`, `pycryptodomex`, `colorama`, `pyserial`.
- The vendor eMMC DA for this unit: `<DA_vendor_992_full.bin>`. The bundled `MTK_DA_V6.bin` is a NAND DA and fails with `Load is NAND project ... All storage init fail`.
- The unit's factory `misc` or a known-good 16-byte slot record: `<misc_factory_512k.bin or record>`.
- A verified boot image for slot A: `<boot-a.img>` and its expected sha256: `<expected boot sha256>`.

**Required DA workaround (patch mtkclient once)**
In `mtkclient/Library/DA/mtk_daloader.py`, force the DA after the normal handshake:

```python
import os as _os
_ld = _os.environ.get("MTK_DA_OVERRIDE") or self.mtk.config.loader
self.daconfig = DAconfig(mtk=self.mtk, loader=_ld,
                         preloader=self.mtk.config.preloader, loglevel=loglevel)
```

Then export `MTK_DA_OVERRIDE=<DA_vendor_992_full.bin>` for every command.

**Procedure (in order; verify each step before the next)**

1. Catch the preloader. The device enumerates as `0e8d:2000` only in the first seconds after reset. Start the command first, then power-cycle the router (unplug ~5 s, plug in, no buttons):
   ```
   cd mtkclient
   MTK_DA_OVERRIDE=<DA> python3 mtk.py printgpt
   ```
   Success: `Using custom loader: ...`, `DAXML - Successfully booted to stage 2`, full GPT printed. If the NAND error appears, the override is not applied. If nothing enumerates, retry the power-cycle timing.

2. From the GPT, confirm `misc`: `Offset 0x0000000000008000, Length 0x0000000000080000`. If it differs, stop and report the actual offset.

3. Dump and keep a backup of `misc` before writing anything:
   ```
   MTK_DA_OVERRIDE=<DA> python3 mtk.py r misc misc.before.bin
   ```
   Save it and report its sha256.

4. Write the 16-byte slot record at `misc + 0x800` = `0x8800`, selecting slot B (A prio 0 / success 0, B prio 15 / success 1):
   ```
   printf '\x00\x41\x42\x30\x00\x00\x00\x00\x00\x00\x00\x01\x0f\x03\x01\x01' > /tmp/rec16.bin
   MTK_DA_OVERRIDE=<DA> python3 mtk.py wo 0x8800 16 /tmp/rec16.bin
   ```
   Expected: `Wrote /tmp/rec16.bin to offset 0x8800 with length 0x10.`

5. Power-cycle. LK should pick slot B; vendor OpenWrt comes up at `192.168.0.1` (console prompt `root@5G_modem_Gen2`). Confirm on UART: `bootslot=b`.

6. From slot B, repair slot A. Never write slot B partitions. Either re-run the verified installer (preferred; it writes only the A partitions and verifies read-back), or manually:
   ```
   dd if=<boot-a.img> of=/dev/mmcblk0p26 bs=1M conv=fsync
   sync
   sha256sum /dev/mmcblk0p26   # must equal <expected boot sha256>
   ```
   Do not re-arm slot A unless the checksum matches.

7. Re-arm slot A as a trial, not a commit (one failed boot then falls back to B):
   ```
   # A prio 15, tries 1, success 0 ; B prio 14, tries 0, success 1
   printf '\x00\x41\x42\x30\x00\x00\x00\x00\x0f\x01\x00\x01\x0e\x00\x01\x01' \
     | dd of=/dev/mmcblk0p1 bs=1 seek=2048 conv=notrunc,fsync
   ```
   Reboot, confirm `bootslot=a` and a mounted squashfs root. Commit only after a clean boot:
   ```
   # A prio 15, tries 0, success 1 ; B prio 14, tries 0, success 1
   printf '\x00\x41\x42\x30\x00\x00\x00\x00\x0f\x00\x01\x01\x0e\x00\x01\x01' \
     | dd of=/dev/mmcblk0p1 bs=1 seek=2048 conv=notrunc,fsync
   ```

**Safety rules (non-negotiable)**
- Never write `nvdata`, `proinfo`, `nvram`, `para`, `fibo_para`, `board_data*`, `cert*`, `rootfs_sig*` - they hold identity/calibration or LK-checked signatures.
- The DA cannot write `boot_a`; flash boot only from a running good slot.
- Always keep one bootable slot. Prefer trial records over commit records.
- Verify with sha256 after every write, before any re-arm.
- If any command's output does not match the expected output, stop and report it; do not continue to the next step.
