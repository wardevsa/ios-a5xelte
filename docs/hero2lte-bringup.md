# hero2lte (SM-G935F, Exynos 8890): adaptation notes

This branch starts from `herolte` commit `a6ef04ac` (Galaxy S7 SM-G930F). The
S7 Edge is the same Exynos 8890 family, so the boot path, XNU patches and user
image can be reused. The differences are the Edge panel/board identity, battery
capacity, and values that must be confirmed on the real G935F.

**Evidence status:** no XNU boot has been attempted on the Edge. A read-only
TWRP inventory and inspection of the current BOOT DTB are recorded in
`HERO2LTE_PROGRESS.md`; they confirm the 8890 SoC, 4 GiB RAM, GIC/UFS/DECON
addresses, framebuffer base, partition links and touch/power GPIO from the
table below. The stage-0 probe was flashed to BOOT only, produced visible text
and a countdown back to TWRP, and all S-Boot handoff values are recorded; BOOT
was then restored from the pulled checkpoint with hash verification. The
`mesa-ios` artifact is downloaded and SHA-verified, the XNU build succeeded
with its Cortex-A53/no-LSE check, and the private iOS root build succeeded.
ADTs and payloads were built, the USERDATA root/drop package was written, and
`xnu-boot-3g.img` was flashed to BOOT with hash verification. The first runtime
boot reached usable iOS/SpringBoard according to the user, with significant
GPU/screen artifacts still to diagnose. A boot log was pulled from TWRP: no
panic, two-buffer flip path stayed active, VGR0 scaling exited after three
entries, and there are occasional GPU present failures. The pulled BOOT image
is a Linux/Omarchy checkpoint, not Android stock; preserve it.

## Delta from herolte

| Item | herolte value | hero2lte starting value | Verify by |
| --- | --- | --- | --- |
| Model | SM-G930F | **SM-G935F / `hero2lte`** | confirmed by `getprop`; bootloader `G935FXXU8EVH3` |
| SoC/boot CPU | Exynos 8890, A53 MPIDR `0x100` | Exynos 8890, hw_rev 8..10; probe: MIDR `0x410fd034`, MPIDR `0x80000100`, EL1 | DTB chip 8890, `androidboot.hardware=samsungexynos8890`; probe photo values recorded in progress log |
| GIC / timer | `0x11001000`, INTID 27 | GIC `0x11001000`; probe: `CNTFRQ=0` | DTB confirms GIC; same as flat S7 — ADT supplies 26 MHz `timebase-frequency` |
| S-Boot handoff | flat S7 probe values | probe: EL1, FDT `0x8a000000`, IMAGE `0x800d4000`, initrd `0x89000000..0x890e404d` | values in `HERO2LTE_PROGRESS.md`; payload appended to Image, not initrd |
| RAM banks | `0x80000000+~2 GiB`, `0x880000000+2 GiB` | `0x80000000+0x7e400000`, `0x880000000+0x80000000` | DTB + `dram_info=...,4G`; XNU bank boot still untested |
| S-Boot framebuffer | `0xe2a00000`, 1440x2560 XRGB8888 | base `0xe2a00000` confirmed; size 1440x2560 assumed | cmdline confirms base; probe photo for text/resolution, override with `CFLAGS_EXTRA` |
| DECON_F trigger | `0x13960000 + 0x70` | DECON_F `0x13960000` confirmed | DTB; trigger offset still needs probe |
| UFS | `0x155a0000`; BOOT `sda5`, USERDATA `sda18`, VENDOR `sda16` | confirmed | DTB regs +0/+0x100/+0x1000/+0x2000; by-name links and sizes in progress log |
| Touch / keys | `sec_ts` HSI2C `0x14e10000`; Power GPA2-4 | confirmed in DTB | `sec,sec_ts` @0x48, project `HERO2`/`G935`; XNU driver still untested |
| Battery design | 3000 mAh (EB-BG930ABE) | **3600 mAh (EB-BG935ABE)** | patch 0220 changed on this branch |
| Kernel config | `HEROLTE` | **still `HEROLTE`** | see below |
| ADT identity | `samsung,herolte`, `herolte-entry` | adds `samsung,hero2lte`, `hero2lte-entry` | `mkadt_hero2lte.py` |

### Why the kernel is still `HEROLTE`

Nearly every 8890 driver in `xnu/patches/` is guarded by
`ARM64_BOARD_CONFIG_HEROLTE`, set by `MACHINE_FLAGS_ARM64_HEROLTE`. The UFS
driver also looks up the ADT node `/herolte-ufs` by exact name, and
`AppleCLCD` matches `samsung,a5xelte-display`. Introducing a separate
`HERO2LTE` config would require retargeting the whole patch series for no
functional gain. This branch therefore keeps those internal compatibility
identifiers and expresses the device identity in the ADT (`compatible`,
`firmware-version`) and in the loader/`docs`. Do not rename
`/herolte-ufs`, `samsung,a5xelte-display` or `a5xelte-fbcon` in the ADT.

## What changed in this branch

- `shim/hero2lte/`: copy of the S7 stage-0 probe and XNU loader, renamed
  strings, framebuffer definitions overridable with
  `CFLAGS_EXTRA='-DHERO_FB_BASE=0x... -DHERO_DECON_F=0x...'`.
- `tools/mkadt_hero2lte.py`: G935F ADT generator. It keeps the kernel's exact
  lookup names and adds `samsung,hero2lte`.
- `xnu/patches/0220-herolte-battery-and-power-key.patch`: battery design
  capacity changed to 3600 mAh for EB-BG935ABE.
- `.github/workflows/xnu.yml`: builds this branch with `MACHINE_CONFIG=HEROLTE`.
- `docs/hero2lte-howto.md`, `HERO2LTE_PROGRESS.md`: procedure and evidence log.
- `tools/hero2lte-collect.sh`: read-only inventory helper for TWRP.

Local validation: the loader builds with `aarch64-linux-gnu-gcc`, the ADT
generator compiles/parses with a donor, and the stage-0 probe has been flashed
to BOOT only and photographed. All probe values are recorded in
`HERO2LTE_PROGRESS.md`. The `mesa-ios` CI artifact was downloaded and
SHA-verified, and `kernel.development.herolte` was built by CI and copied to
`xnu/out/`. No payload boot and no iOS runtime test yet.

## Verification checklist before flashing XNU

1. Done 2026-11-28: ran `sh tools/hero2lte-collect.sh hero2lte-device.txt`
   and checked model, partition links, sizes and `/proc/cmdline`.
2. Done for BOOT: pulled the current Linux checkpoint to gitignored
   `boot-stock.img`. An EFS/TWRP backup is still recommended; keep both off the
   phone and out of git.
3. Done: packed and flashed `probe-boot.img` to BOOT only, photographed the
   visible text, recorded EL1/MMU-off/FDT/MIDR/MPIDR/initrd values and confirmed
   the automatic return to TWRP. BOOT was restored and hash-verified. No
   framebuffer override was needed.
4. Done from the current BOOT DTB: TIMA/ION/media carve-outs leave the chosen
   XNU window free. Re-check after the probe before changing `DRAM_BASE` or
   `BANK2_*` in `tools/mkadt_hero2lte.py` and the matching constants in
   `shim/hero2lte/xnu_boot.c`.
5. Done: `xnu-boot-3g.img` and `xnu-boot-1536.img` were packed from the
   verified BOOT checkpoint, kernel and real D22AP donor. The user separately
   approved the destructive write; USERDATA root/drop was written and
   `xnu-boot-3g.img` was flashed to BOOT and hash-verified. The 1536 MiB
   candidate remains an unflashed fallback.

Keep build success, probe evidence and iOS runtime behavior as separate
claims in `HERO2LTE_PROGRESS.md`.
