# HERO2LTE (Galaxy S7 Edge SM-G935F, Exynos 8890): progreso

Separate build success, probe evidence, screen observations and iOS runtime
behavior. Hardware plan and assumptions: `docs/hero2lte-bringup.md`.

## 2026-11-28 — branch prepared, no device evidence yet

- Base: `herolte` commit `a6ef04acffac1bad7572f5b50979091c2a2070ac`, copied
  locally into the new `hero2lte` branch. Nothing has been pushed, flashed or
  tested on a phone yet.
- User confirmed: **SM-G935F with an unlocked bootloader and TWRP** is
  available for read-only inventory, probing and later test flashes.
- Added `shim/hero2lte/` (stage-0 probe + XNU loader). Strings now say
  HERO2LTE/SM-G935F; framebuffer base/size and DECON_F block can be overridden
  with `CFLAGS_EXTRA` if the Edge differs from the flat S7.
- Added `tools/mkadt_hero2lte.py`. It adds `samsung,hero2lte` and
  `hero2lte-entry`, but deliberately keeps the kernel's exact lookup names
  (`/herolte-ufs`, `samsung,a5xelte-display`, `a5xelte-fbcon`) because the
  kernel is still built as `MACHINE_CONFIG=HEROLTE`.
- Changed patch `0220` battery design capacity from 3000 mAh (G930F) to
  **3600 mAh (G935F, EB-BG935ABE)**. This is a source-level change only; no
  battery reading from the Edge has been taken.
- Added `docs/hero2lte-howto.md`, `docs/hero2lte-bringup.md` and
  `tools/hero2lte-collect.sh` (read-only TWRP inventory).
- Workflow now accepts pushes to `hero2lte`; `MACHINE_CONFIG` remains HEROLTE
  by design.
- Local validation: `shim/hero2lte` builds both Images with
  `aarch64-linux-gnu-gcc`; `mkadt_hero2lte.py` generates a parseable ADT when
  given a D22AP `/product` donor (a synthetic donor was used only for the local
  syntax test); `tools/validate-repo.py` passes all Python/shell syntax checks.
  Its patch-number check still reports the pre-existing `herolte` gaps at
  0106/0112/0115/0129 (patches moved to `patches-pending` upstream), not a new
  break. **Kernel not built. Probe not run. No boot image flashed.**

## 2026-11-28 — TWRP inventory and BOOT checkpoint (read-only)

- Phone in TWRP: `adb devices` reports `hero2lte` / `Galaxy_S7_Edge` / recovery.
  `getprop` confirms `Galaxy_S7_Edge`, `hero2lte`, bootloader `G935FXXU8EVH3`.
- `sh tools/hero2lte-collect.sh hero2lte-device.txt` completed. The output is
  gitignored and private (serial and full cmdline); **no partition was written**.
- `/proc/cmdline` confirms `s3cfb.bootloaderfb=0xe2a00000`,
  `androidboot.dram_info=01,05,00,4G`, `androidboot.hw_rev=9`,
  `androidboot.hardware=samsungexynos8890`, `bootmode=2` (recovery). It does not
  report panel resolution or MPIDR.
- by-name links: `BOOT=sda5`, `VENDOR=sda16`, `USERDATA=sda18`; sizes: BOOT
  41,943,040 B, VENDOR 590,004,224 B, USERDATA 22,313,934,848 B.
- Pulled the current BOOT to gitignored `boot-stock.img`, sha256
  `2b56e0b00098dd60b341cced6649c771e306abe67cbcdcc9361831178fffcfc3`. It is
  **a Linux/Omarchy BOOT checkpoint, not Samsung Android stock**: arm64 Linux
  kernel 34,765,824 B, cmdline `root=LABEL=omarchy_root rootfstype=ext4 rootwait
  rw console=tty0 console=ttySAC0,115200n8`, ramdisk 933,965 B, DTBH/DTB
  196,608 B. Preserve this file; every candidate is built from a copy.
- Extracted DTB (DTBH v2, chip 8890, hw_rev 8..10) confirms:
  - `memory@80000000` = `0x80000000 + 0x7e400000`; `memory@880000000` =
    `0x880000000 + 0x80000000` (4 GiB total).
  - reserved-memory TIMA at `0xb1000000 + 0x200000`, then ION/media/GPU/camera
    carve-outs; the chosen XNU window `0x90000000 + 0x20000000` ends at
    `0xb0000000`, below TIMA.
  - GIC `0x11001000`, DECON_F `0x13960000`, UFS `0x155a0000` (regs at +0,
    +0x100, +0x1000, +0x2000), chosen initrd `0x82000000..0x820fffff`.
  - `sec,sec_ts` at I2C `0x48` on HSI2C `0x14e10000`, project strings
    `HERO2`/`G935`; power key GPA2 pin 4 active low
    (`gpios=<0x21 0x04 0x0f>`).
- These confirm the hardware rows previously marked assumed in
  `docs/hero2lte-bringup.md`. **Probe text, EL/MPIDR handoff, actual S-Boot FDT
  address, iOS boot and battery reading are still unverified.**
- Packed `probe-boot.img` from `boot-stock.img` plus
  `shim/hero2lte/out/probe.Image`: sha256
  `ee1edb49441b7cb5a49cc3c5a331eb4277a8ad78eb9f01ee071ff41c22ed58c6`,
  1,146,896 B, kernel 10,768 B at `0x10008000`, unchanged ramdisk/DTB.
- Flashed only BOOT with that verified candidate (no EFS/USERDATA/RECOVERY
  writes) and rebooted. The user reports visible probe text and a
  `TWRP EN .. S` countdown; local OCR of the photo confirms the
  `HERO2LTE XNU PROBE 1` header and `16K PAGES: NO`, but screen-photo moiré
  makes the hex digits unreadable. Manual transcription is pending.
- The countdown took longer than the first 180 s ADB wait; the handset is now
  back in TWRP on USB (`988627...`, `recovery`, transport_id 3). No further
  device write has been made.
- Manually transcribed from the first probe photo:
  - `EL = 0x1` — EL1 as expected.
  - `SCTLR = 0x30c5183e` — MMU bit clear, so the handoff is physical-address.
  - `FDT = 0x8a000000` — actual S-Boot FDT pointer on this handset.
  - `IMAGE = 0x800d4000` — runtime `_start` address reported by `adr`; differs
    from the BOOT header's `kernel_addr=0x10008000`, so keep both facts.
  - `MIDR = 0x410fd034` — Cortex-A53 r0p4.
  - `MPIDR = 0x80000100` — boot CPU in the A53 cluster.
  - `MMFR0 = 0x1122` — TGran16=0, matching `16K PAGES: NO`.
- Remaining probe values, transcribed by the user:
  - `PFR0 = 0x2222`
  - `ISAR0 = 0x11120`
  - `CNTFRQ = 0` — same as the flat S7 handoff. The shim uses a 26 MHz fallback
    only for its countdown; the ADT supplies `timebase-frequency=26000000`, so
    this is not a new Edge-specific blocker.
  - `TRIG = 0x12b0` — framebuffer trigger value before `hero_fb_enable()`.
  - `INITRD = 0x89000000`, `INITRD END = 0x890e404d`: length `0xe404d` =
    933,965 B, exactly the BOOT header's ramdisk size. S-Boot relocated the
    initrd from the DTB's original `0x82000000`; the loader's low-window
    check still accepts `0x89000000..0x890e404d` because it is below
    `RAM_BASE`.
  - `16K PAGES: NO` confirmed; countdown line `TWRP EN 24 S` observed.
- BOOT restored from gitignored `boot-stock.img` after the user approved the
  write. SHA-256 readback matched
  `2b56e0b00098dd60b341cced6649c771e306abe67cbcdcc9361831178fffcfc3`.
  The handset stays in TWRP; no EFS/USERDATA/RECOVERY partition was written.

### Remaining next steps

1. Done: wrote `probe-boot.img` to BOOT only, with hash verification, after
   explicit confirmation.
2. Done: transcribed all probe values above; no hex digits were guessed from
   OCR.
3. Done: countdown returned to TWRP, then `boot-stock.img` was restored to BOOT
   with hash verification.
4. Keep using the ADT's 26 MHz `timebase-frequency`; `CNTFRQ = 0` matches the
   flat S7 probe, so do not treat it as an Edge regression.
5. Build the kernel and ADT only after the probe. A real D22AP `/product`
   donor from your IPSW is still required for the ADT.
6. USERDATA flashing remains destructive and needs separate confirmation.

## Local-only path (user choice 2026-11-28)

The user asked to keep everything local. No push, fork, GitHub Actions trigger
or further device write will be made until they change that decision.

Remaining inputs that cannot be produced from this checkout alone:

- `kernel.development.herolte`: the upstream project builds XNU on macOS via
  the `xnu` workflow. There is no macOS XNU toolchain here, so a prebuilt
  artifact or a later CI run is required.
- `d22ap.adt`: the real iPhone X `/product` donor from Apple's IPSW. The local
  ADT syntax test used a synthetic donor only; it is not usable for a payload.
- `root.img.gz.part00..02`: built from Apple's IPSW in a private repository.
- `mesa-ios` artifact: Panfrost/EAGL/helper binaries for the drop zone.
- Wi-Fi firmware from the user's own VENDOR partition and their private
  `network.txt`.

When those inputs exist, the local commands are in
`docs/hero2lte-howto.md` sections 4-7. Nothing in that path writes USERDATA
until the user gives separate confirmation.

## 2026-11-28 — CI builds started (user approved)

- The user authenticated `gh` as `jonte1809` and approved a fork, push and
  workflow triggers. This supersedes the earlier local-only choice.
- Created `https://github.com/jonte1809/ios-a5xelte`, added local remote `mine`
  and pushed `hero2lte` at commit `4608cd1`.
- Changed the fork's default branch from `main` to `hero2lte`:
  `workflow_dispatch` resolves the workflow file from the default branch, and
  upstream `main` has no `xnu.yml`/`mesa-ios.yml`.
- Started `xnu` run `46162321999` (`workflow_dispatch`, `MACHINE_CONFIG=HEROLTE`)
  and `mesa-ios` run `46162323961`. The push also started `xnu` run
  `46162292977`; concurrency on the ref may cancel that duplicate.
- Awaiting artifacts. No kernel/root/payload result yet and no device write.

## 2026-11-28 — mesa-ios artifact downloaded

- Run `46162323961` completed successfully in 8m29s. Downloaded the `mesa-ios`
  artifact (7,046,196 B compressed) into gitignored `artifacts/mesa-ios/`.
- The extracted tree has 22 payload files (28,885,900 B including
  `SHA256SUMS`): Panfrost/OSMesa, EAGL/GL/Metal helpers, `hero-run`,
  `HakiosAudio`, and the test apps. Its `SHA256SUMS` uses `out/`-prefixed paths;
  a local `out -> .` symlink was created inside the gitignored artifact
  directory so `sha256sum -c SHA256SUMS` verifies cleanly.
- These files are ready to be copied into `drop/` when the payload stage
  starts. The XNU build run `46162321999` is still pending; no root image,
  payload, USERDATA write or other device write has been made.

## 2026-11-28 — private iOS root repo created

- The user approved a private root build. Created
  `https://github.com/jonte1809/ios-a5xelte-root` and added local remote
  `root`. Pushed `hero2lte` as `ios-root-build`.
- `gh workflow run ios-root.yml` initially returned 404 because GitHub had not
  indexed workflows on the branch that was first set as default. Pushed the
  same commit as `main` and restored `main` as the default branch; the workflow
  index then appeared. Workflow dispatch now resolves workflows from `main`
  while running on `--ref ios-root-build`.
- Started `ios-root` run `46163378010` (`iPhone10,3`, iOS `16.7.16`, 20,480 MiB
  HFSX). The earlier push also started duplicate run `46163368681`; that
  duplicate was cancelled. No device write.

## 2026-11-28 — XNU build succeeded

- Run `46162321999` completed successfully in 15m5s. Build, packaging, KDK
  library inspection, artifact upload and the `Check Cortex-A53 compatibility
  (no ARMv8.1 LSE atomics)` step all passed. Only the Node.js 20 deprecation
  annotation was reported.
- Downloaded both artifacts into gitignored `artifacts/`:
  `xnu-kernel-macos-15-intel` (62,776,590 B compressed) and
  `xnu-buildtree-macos-15-intel` (23,510,598 B compressed).
- `kernel.development.herolte` is a Mach-O 64-bit arm64 executable
  (17,356,976 B), SHA-256
  `714cedc6b7bc9a79c0183a5389764bb4b21523c4af567df3d5d4036bff2d7910`;
  the artifact's `SHA256SUMS` verifies. Copied to gitignored
  `xnu/out/kernel.development.herolte` for `mkpayload.py`.
- The build tree tgz is kept for local single-file compile replay. No payload,
  ADT donor/root image or device write had been produced at that point.

## 2026-11-28 — root assets, ADTs, payloads and boot candidates

- Private `ios-root` run `46163378010` completed successfully in 29m39s.
  Release `ios-root-16.7.16-46163378010` in
  `jonte1809/ios-a5xelte-root` published `d22ap.adt`,
  `root.img.gz.part00..03`, `walls.tar.gz` and `SHA256SUMS`.
- Downloaded all release assets into gitignored `artifacts/ios-root/`
  (5.7 GiB total); `sha256sum -c SHA256SUMS` passes for every asset. The real
  D22AP donor is `artifacts/ios-root/d22ap.adt` (186,084 B).
- Generated ADTs with that donor:
  - `hero2lte.adt`: `--bank2 --bank2-mb 2048 --iphone8`.
  - `hero2lte-3g.adt`: `tools/herolte-adt-ram-banks.py`; 8 banks, boot
    0x880000000 + 2048 MiB plus 1266 MiB of first-bank pieces = 3314 MiB.
  - `hero2lte-1536.adt`: conservative 1536 MiB second-bank fallback.
- Fixed the boot line in `docs/hero2lte-howto.md`: the upstream 614-character
  value would be silently truncated at 607 by `mkpayload.py`, so the optional
  `sweetsample=-` process-sampler switch was omitted (600 characters).
- Built payloads with `xnu/out/kernel.development.herolte`:
  - `payload-3g.bin`, 16,813,856 B, SHA-256
    `7b74777f0a4698260eeaa15b554bfc1c32e1061dc5265b14017ead5494262db6`.
  - `payload-1536.bin`, 16,813,696 B, SHA-256
    `26fbb7bc9a331e59e7817509f1bdfb9be176ee755dc922d3c0535a1cd5249490`.
- Packed local BOOT candidates from `boot-stock.img` with the unchanged
  loader `shim/hero2lte/out/xnu_boot.Image` and `--append`:
  - `xnu-boot-3g.img`, 17,965,072 B, SHA-256
    `97c55a543755d28f2f3b7c852673bcb41e67ed069f18dd9bc4d1095b6951ec6a`.
  - `xnu-boot-1536.img`, 17,965,072 B, SHA-256
    `5f5bfb028455d7b12e3ac6fb8f023902b8c298672f43a196100befb0ee9dd83e`.
  Both are candidates only; neither has been flashed.
- Wi-Fi firmware was pulled read-only from the handset's VENDOR partition into
  gitignored `drop/wifi/`, and the small `drop/` settings files were created.
  `drop/wifi/network.txt` is absent; the user chose to proceed without it.
- The user explicitly approved the destructive trial with the 3 GiB candidate:
  write all four root parts and the drop package to USERDATA (erasing Android
  data), then flash `xnu-boot-3g.img` to BOOT with hash verification. EFS,
  modem, persist, RECOVERY and the bootloader remain untouched.
- Trial result: completed successfully while the phone stayed in TWRP.
  - USERDATA root: 20,480 MiB image, 193 chunks written over USB, 127 zero
    chunks cleared on-device, 0 resumed chunks. Decompressed image SHA-256
    `4dcfa4e91347f73d2fe090a1a2652833041ab21bb4f436193bdfad43ac86e0e1`.
  - USERDATA drop package: 18,010,112 bytes at block 5,413,945, read back and
    verified. It includes `hero-run`, the test app, GL/test env files,
    disabled.list, wallpaper/gestures flags, Mesa/EAGL/audio libraries and the
    three VENDOR Wi-Fi firmware files. `network.txt` was intentionally absent.
  - BOOT: `xnu-boot-3g.img` written only to
    `/dev/block/platform/155a0000.ufs/by-name/BOOT`; readback SHA-256 matched
    `97c55a543755d28f2f3b7c852673bcb41e67ed069f18dd9bc4d1095b6951ec6a`.
  - No EFS, modem, persist, RECOVERY or bootloader write.

## 2026-11-28 — first iOS runtime boot

- The user approved a reboot from TWRP; `adb reboot` was sent. The handset is
  no longer in recovery and the user reports an **iOS boot / Apple logo**.
- This only confirms that the XNU payload started far enough to show Apple
  boot UI. Lock screen/SpringBoard arrival, Wi-Fi/GPU behavior and panic logs
  were still unverified at that point.
- User follow-up: the handset **boots into usable iOS/SpringBoard as expected**,
  but there are many GPU/screen artifacts. This is the first successful Edge
  runtime boot; it is not a clean display result yet. No panic log has been
  pulled and no further device write was made. Wi-Fi is not expected to
  connect because `network.txt` was intentionally omitted from the drop.
- User characterization: tearing/flicker, lines/noise/corruption and
  ghosting/stale frames. They chose to keep testing iOS first, so no log pull
  or boot-argument change has been made yet.
- Follow-up observations: artifacts appear everywhere, are mixed on idle/static
  screens and worsen with movement, and sleep/wake clears them temporarily.
  This points at the display/scanout pipeline rather than a single app's GPU
  rendering.

## 2026-11-28 — boot log pulled from TWRP

- The handset was back in TWRP; `tools/herolte-log-pull.py adb
  artifacts/ios-root/boot.txt` succeeded (flush #279, 2,452,476 bytes kept).
  The decoded log and its 4.1 MiB raw ring (`artifacts/ios-root/boot.bin`) are
  gitignored. No panic is present; the log ends in a clean launchd shutdown
  and `CPU halted`.
- Two-buffer scanout initialized as expected: `HEROLTE FB2: two buffers,
  0xe2a00000 and 0x91000000 ... on IDMA G1`. There is no `one buffer from now
  on`, IDMA read error or `flip not taken` line; flips continued past 15,000.
  The double-buffer fallback did **not** happen.
- VGR0 hardware scaling entered only three times (`window 0 on VGR0 (1..3)`,
  750x1334 scaled to 1440x2560) and each time left again on a CPU write or
  display-off; after the third leave there were no further entries. The
  persistent artifacts therefore are not explained by VGR0 scaling alone.
- CPU-copy telemetry is mostly clean (`overwritten=0`, avg copy ~1.5 ms), but
  many windows show only 50 frames in 5 s (~10 fps) with `vbl` near 200, and
  some windows show `missed`/`overwritten` counts. There are occasional GPU
  present failures (`js_status=0x8`, frames 12703/12711/14000), later GPU
  faults (`gpu_fault=0xff0388@...`) and 162 repeated `MESA: error: export
  failed` lines around small IOSurface pixel reads.
- Interpretation: the boot is stable; the remaining problem is the
  CPU/GPU/panel handoff (two buffers plus fallback copies), with intermittent
  GPU job failures as a possible contributor. This is still a hypothesis.
- Two **unflashed** diagnostic candidates were built from the same verified
  kernel/ADT/boot checkpoint:
  - `xnu-boot-cpu.img`, SHA-256
    `781fd48ea2d675d8c1e3532f8f5a505e805a0358459380f6481e3bc3188ef13b`;
    only `sweetfb_gpu=0` changed from the flagged image (600-character line).
    It removes GPU present, VGR0 and buffer flips; CPU copies write the one
    buffer the panel reads.
  - `xnu-boot-fb2off.img`, SHA-256
    `ac80573812f45dd667daa3dcea5cf0beff89cfd34e24be6f785eb5d3dcb03a6f`;
    `herofb2=0` added and the optional `herocap=coreduetd:20` removed
    (589-character line). GPU present stays on but draws into the single
    panel buffer.
  BOOT initially still contained `xnu-boot-3g.img`.
- The user chose the single-buffer candidate. `xnu-boot-fb2off.img` was written
  only to `/dev/block/platform/155a0000.ufs/by-name/BOOT` from TWRP; readback
  SHA-256 matched `ac80573812f45dd667daa3dcea5cf0beff89cfd34e24be6f785eb5d3dcb03a6f`.
  USERDATA, EFS, modem, persist, RECOVERY and the bootloader were untouched.
  The CPU-only candidate remains unflashed.
- User follow-up: the single-buffer candidate was tested and shows **the same
  artifacting**. The two-buffer flip path is therefore not the cause. The
  handset was temporarily not visible to `adb` (running iOS).
- The user approved the CPU-only test and returned the handset to TWRP.
  `xnu-boot-cpu.img` was written only to
  `/dev/block/platform/155a0000.ufs/by-name/BOOT`; readback SHA-256 matched
  `781fd48ea2d675d8c1e3532f8f5a505e805a0358459380f6481e3bc3188ef13b`.
  USERDATA, EFS, modem, persist, RECOVERY and the bootloader were untouched.
- User follow-up after reboot: the CPU-only candidate shows **the same
  artifacting**. With both `herofb2=0` and `sweetfb_gpu=0` making no difference,
  the two-buffer flip path and GPU present are ruled out. The remaining common
  paths are the CPU copy itself (including its 3 parallel helper threads), the
  DECON/panel timing, or the composited surface data. Sleep/wake temporarily
  clearing the artifacts still favors a panel/copy-timing issue.
- Two more **unflashed** candidates target the remaining common paths. Both
  start from the 3 GiB cmdline with optional `glsb3=1` and
  `herocap=coreduetd:20` removed (571 characters):
  - `xnu-boot-copy1.img`, SHA-256
    `82c9774a8095fffa1c6bad074e50fa49c8742e869be40c9a253582ed0b43d020`;
    adds `sweetfb_copythreads=0` (593 characters) to disable the three parallel
    copy helpers.
  - `xnu-boot-nosync.img`, SHA-256
    `c8e7d87d83732120694d0d57d6e59439c6d8d7aef04d7688102e55cdce77addf`;
    adds `sweetfb_nosync=1` (588 characters) so the copy no longer waits on
    DECON's line counter.
  BOOT initially still contained `xnu-boot-cpu.img`.
- The user chose the single-threaded copy candidate and the handset was in
  TWRP. `xnu-boot-copy1.img` was written only to
  `/dev/block/platform/155a0000.ufs/by-name/BOOT`; readback SHA-256 matched
  `82c9774a8095fffa1c6bad074e50fa49c8742e869be40c9a253582ed0b43d020`.
  USERDATA, EFS, modem, persist, RECOVERY and the bootloader were untouched.
  The DECON-sync candidate remains unflashed.
- User follow-up after reboot, then correction after further observation: the
  artifacts are **still present** with `sweetfb_copythreads=0`. The earlier
  "gone / much cleaner" report was mistaken. The parallel copy helpers from
  patch `0224` are therefore not the cause, and there is still no visually
  clean runtime result.
- The currently flashed `xnu-boot-copy1.img` cmdline is 593 characters: it
  keeps `sweetfb_gpu=1` and the two-buffer path but omits the optional
  `glsb3=1` and `herocap=coreduetd:20` to make room for
  `sweetfb_copythreads=0`. No log has been pulled from this boot yet. The
  unflashed `xnu-boot-nosync.img` (`sweetfb_nosync=1`) remains the next
  prepared test for the DECON line-counter sync path.
- The user also asked to see the boot log on screen rather than only the early
  `XNU MMU START` line. `a5fb_noconsole=1` (patch `0067`) mutes the on-screen
  console from the first GUI swap; removing it keeps kernel text over the GUI.
- Built `xnu-boot-nosync-console.img`, SHA-256
  `d3afb3f4ee631d86ee5d4a62545ea3f9a28abb0477d25e07f124318b8561c9aa`, from
  the original 3 GiB cmdline with `a5fb_noconsole=1` replaced by
  `sweetfb_nosync=1` (still 600 characters, so `glsb3=1` and
  `herocap=coreduetd:20` are retained). This combines the DECON-sync test with
  a visible on-screen kernel console.
- The handset was in TWRP. `xnu-boot-nosync-console.img` was written only to
  `/dev/block/platform/155a0000.ufs/by-name/BOOT`; readback SHA-256 matched
  `d3afb3f4ee631d86ee5d4a62545ea3f9a28abb0477d25e07f124318b8561c9aa`.
  USERDATA, EFS, modem, persist, RECOVERY and the bootloader were untouched.
- User follow-up: artifacts are **still present** with `sweetfb_nosync=1` and
  the on-screen console enabled. DECON's line-counter blanking wait is not the
  cause either. Every isolated boot-path change so far (double buffer, GPU
  present, parallel copy, DECON sync) has left the artifacts unchanged, which
  points to something common to all of them: the panel/scanout hardware state,
  framebuffer geometry/stride, or the composited surface data itself.
- A fresh log was pulled from that boot into gitignored
  `artifacts/ios-root/boot-nosync.txt` (flush #24, 452,314 bytes). It confirms
  the boot line contained `sweetfb_nosync=1` and no `a5fb_noconsole`, but copy
  metrics are essentially unchanged from the first session (avg copy ~1.6 ms,
  `overwritten=0` in most windows, ~10 fps idle windows, VGR0 entered twice,
  no panic). The user asked to leave the on-screen console as it is; it still
  only showed the early `XNU MMU START` line, likely because GUI copies
  overwrite console text each frame.
- Two more **unflashed** candidates were built from the original 600-character
  cmdline:
  - `xnu-boot-lowclk.img`, SHA-256
    `0b237e08f9a017fecf9c836e85f369f9198d171992478cd429a37aef25db0d60`;
    `herogpu_mhz=338 herocpu_mhz=1976` instead of 650/2288, testing whether
    the overclocked GPU/CPU causes the corruption and GPU faults.
  - `xnu-boot-hz30.img`, SHA-256
    `17d6bd49b1b975e7dba8fd4ea9d48a88120a51211f2674b29f819e1ba27d65d0`;
    `a5fb_hz=30` instead of 60, testing whether the copy cadence matters.
  BOOT still contains `xnu-boot-nosync-console.img`.
- Rebuilt both above as console-enabled variants by dropping
  `a5fb_noconsole=1` (583 characters), since the user asked to keep the boot
  console on screen:
  - `xnu-boot-lowclk-console.img`, SHA-256
    `06a64eaf6ca8c2e9ef9447c1917df50ba58c77b261ca0f4b2068ca8622733424`.
  - `xnu-boot-hz30-console.img`, SHA-256
    `b358b669d1d9efb5514e8db29b1e04222a72ea6db591e4ee5dcaf9b5d426595d`.
  These are the preferred next candidates; the earlier muted variants remain
  local and unflashed.
- The user chose the lower-clock candidate and the handset was in TWRP.
  `xnu-boot-lowclk-console.img` was written only to
  `/dev/block/platform/155a0000.ufs/by-name/BOOT`; readback SHA-256 matched
  `06a64eaf6ca8c2e9ef9447c1917df50ba58c77b261ca0f4b2068ca8622733424`.
  USERDATA, EFS, modem, persist, RECOVERY and the bootloader were untouched.
  The 30 Hz candidate remains unflashed.
- User follow-up after reboot: with `herogpu_mhz=338 herocpu_mhz=1976`, the
  artifacts are **much reduced**: they now appear only at the top of the
  screen around the status bar. This is the first meaningful improvement and
  implicates the previous 650 MHz GPU / 2288 MHz CPU settings. The remaining
  top-band corruption still matches the copy overrunning the start of the
  panel's read (patch `0298` describes exactly this failure mode).
- Built `xnu-boot-lowclk-hz30-console.img`, SHA-256
  `a7471a5ca2b5a1b884961ceddd630f012013c74f72e80ddbe1c706f8b42d3caa`, with
  `herogpu_mhz=338 herocpu_mhz=1976 a5fb_hz=30` and the console enabled (583
  characters). It targets the remaining top-band corruption by halving the
  copy cadence while keeping the clocks that gave the improvement. Not
  flashed yet; BOOT still contains `xnu-boot-lowclk-console.img`.
- The user rejected 30 Hz, so all further candidates stay at 60 Hz. Built
  `xnu-boot-gpudefault-console.img`, SHA-256
  `543530eb41b6213777082c9bd1620dd71109c15132ac09302c68690c09547bcb`: the
  `herogpu_mhz` argument is removed (bootloader's 260 MHz GPU), CPU stays at
  1976 MHz, console enabled (567 characters). This isolates the last GPU
  clock step without changing the 60 Hz cadence. Not flashed yet.
- Built `xnu-boot-alldefault-console.img`, SHA-256
  `8b278358cdc52deaed727764beb2638a413cbcf332d0f7bfc02c01b854e1f549`: both
  `herogpu_mhz` and `herocpu_mhz` removed (bootloader defaults: 260 MHz GPU,
  936 MHz CPU), 60 Hz, console enabled (550 characters). This is the fallback
  if removing only the GPU clock leaves the top-band artifacts.
- The user chose the GPU-default candidate and returned the handset to TWRP.
  `xnu-boot-gpudefault-console.img` was written only to
  `/dev/block/platform/155a0000.ufs/by-name/BOOT`; readback SHA-256 matched
  `543530eb41b6213777082c9bd1620dd71109c15132ac09302c68690c09547bcb`.
  USERDATA, EFS, modem, persist, RECOVERY and the bootloader were untouched.
  The all-default fallback remains unflashed.
- User follow-up after reboot: with `herogpu_mhz` removed (bootloader's
  260 MHz GPU) and `herocpu_mhz=1976`, at 60 Hz, the artifacts were reported as
  **gone / clean**. Current BOOT was `xnu-boot-gpudefault-console.img`; USERDATA
  remained the original root/drop write.
- **Correction from the user on 2026-11-29:** the artifacts never actually went
  away. That earlier "gone / clean" report was inaccurate. The relative
  observation still stands — 650 MHz caused widespread corruption and 338 MHz
  left corruption in the status-bar band — but the bootloader-default GPU
  clock is not artifact-free. Do not treat this as a solved display issue.

## 2026-11-28 — charger/fuel-gauge state patch

- User asked for real charging status: the current build reports battery
  percentage/voltage/current, but `IsCharging`, `ExternalConnected` and
  `ExternalChargeCapable` are only inferred from a positive gauge current
  (`ma > 20`). That also never clears the MAX77854 charger watchdog that
  S-Boot leaves enabled, so charging can stop about 80 s after iOS starts.
- Added `xnu/patches/0346-herolte-charger-state.patch`. It gives
  `herolte_battery.c` a read/write path to charger slave `0x69` on the same
  HSI2C1 bus, reads `CHGIN_DTLS` / `CHG_DTLS`, clears `CHG_CNFG_06 WDTCLR`
  while the battery is under 60 C, and raises the input current limit to
  1500 mA while a valid input is present. `herochgwdt=0` makes it read-only;
  `herochgma=N` changes the limit (capped at 2000 mA). `SweetBattery::poll()`
  now publishes the charger's own cable/charging/full state, falling back to
  the gauge-current heuristic if the charger does not answer. The old
  `0342-notefe-merge.patch` contained this code but was skipped by CI because
  its context still expected the flat-S7 3000 mAh design capacity; this
  standalone patch is against the live 3600 mAh source.
- The patch dry-applies cleanly to the downloaded CI build tree;
  `tools/validate-repo.py` still reports only the same four pre-existing
  upstream numbering gaps. Committed as `4eab7fa`, then refined as `83cf054`
  to use the fresh battery thermistor reading with a named 60 C limit and to
  log the charger's bypass/boost byte and battery temperature. The first CI
  run `46196193887` was cancelled by the push. CI run `46196258404` succeeded
  but its log showed `0346` was skipped because the diff paths had an extra
  `xnu/` prefix (`xnu/bsd/dev/herolte_battery.c: No such file or directory`);
  its kernel is therefore unchanged. The patch was regenerated with CI-relative
  paths (`a/bsd/dev/...`, `a/iokit/...`) and dry-applies from the `xnu/` build
  root. CI run `46197402091` applied it but the build failed in
  `SweetBattery.cpp`: the new `bool full` collided with the gauge's existing
  `unsigned full`, so the `herolte_chg_poll()` call had no matching overload.
  The charger state is now named `chg_full`; the gauge's `full` remains only
  for the mAh log. CI run `46198326315` then succeeded, with the log showing
  `Applying patch: .../0346-herolte-charger-state.patch` and no skip for it.
  The new kernel is `xnu/out/kernel.development.herolte`, SHA-256
  `c2e6b589dd1f83c177d28178de28d8103b1b98b395bf1cd1cb8fed24b12d54b5`; the
  previous visually clean kernel is preserved as
  `xnu/out/kernel.development.herolte.clean-display`.
- Built `xnu-boot-charger-console.img`, SHA-256
  `0b39f62c19054223bd9a70f857b7cad213b5b51f3cd6cc745f32d9ae4caabcec` (17,967,120
  bytes), from `payload-charger-console.bin` SHA-256
  `488638c60eaf732d5e3397b62bb017c45947f27ecec0846d795fad94ff379527`. It uses
  the verified clean 60 Hz / GPU-default / CPU 1976 MHz boot line (567
  characters, console enabled) with the charger-state kernel.
- The user approved a BOOT write and the handset was in TWRP.
  `xnu-boot-charger-console.img` was written only to
  `/dev/block/platform/155a0000.ufs/by-name/BOOT`; readback SHA-256 matched
  `0b39f62c19054223bd9a70f857b7cad213b5b51f3cd6cc745f32d9ae4caabcec`.
  USERDATA, EFS, modem, persist, RECOVERY and the bootloader were untouched.
  User follow-up after reboot: charging/cable state **works**, but detection
  takes a long time. This matches the unchanged 30-second `SweetBattery`
  timer: the charger registers are read on that cadence. Patch `0346` was
  extended to use a 5-second poll on HEROLTE (the SWEET branch keeps 30 s),
  so plug/unplug and the watchdog clear are refreshed 6x faster. Kernel
  rebuild pending; the currently flashed image still uses 30 s.
- CI run `46199857503` compiled the 5 s kernel and applied `0346`, but the
  job ended as a failure because the *build-tree* artifact upload hit a GitHub
  `CreateArtifact` request timeout after 5 attempts. The **kernel** artifact
  uploaded successfully, so it was downloaded and used: kernel SHA-256
  `85fb0fa7971d1e2fe925ea5f86876807874f2e066b5c49d73ae0e18c06d921ab`.
  The skipped CI LSE check was repeated locally with the same workflow script:
  `LSE instructions in code: 0`, so Cortex-A53 compatibility still holds.
- Built `xnu-boot-charger-fast-console.img`, SHA-256
  `c41b17efc665ad3f1aab1b9ab0762c518f2f33d212235aa7187c40ba6d43e654` (17,967,120
  bytes), from `payload-charger-fast-console.bin` SHA-256
  `9cb87c13d15b87d7fa683b1c456e20f3f5bbbe455f75572e3948b7eb58c705d1`, using
  the same 567-character clean 60 Hz / GPU-default / CPU 1976 boot line. Not
  flashed yet; BOOT still contains the working 30 s charger image
  `xnu-boot-charger-console.img`.
- The user approved a BOOT write, returned the handset to TWRP, and
  `xnu-boot-charger-fast-console.img` was written only to
  `/dev/block/platform/155a0000.ufs/by-name/BOOT`; readback SHA-256 matched
  `c41b17efc665ad3f1aab1b9ab0762c518f2f33d212235aa7187c40ba6d43e654`.
  USERDATA, EFS, modem, persist, RECOVERY and the bootloader were untouched.
  User follow-up after reboot: charging/cable detection is **much faster /
  good** with the 5 s poll, and the display artifacts remain gone. This is now
  the preferred daily BOOT: charger state works, detection is fast, GPU is at
  the bootloader default, CPU is 1976 MHz, and the panel runs at 60 Hz.

## 2026-11-29 — screen brightness control

- User asked to make screen brightness work. Investigation found that the
  README's `0343` brightness claim was stale: CI skipped `0342`, `0343` and
  `0344`. `0342` still expects the flat-S7 3000 mAh `SweetBattery.cpp` context,
  while the live Edge source has 3600 mAh; `0343` and `0344` depend on Note FE
  functions from that unapplied patch. The live kernel has no backlight sysctl,
  no `AppleARMBacklight` child and no brightness boot-arg parser, so
  `herobrightmin=64` was inert. The PWM found on this board (`0x136c0000`) is
  the haptic motor, not an LCD backlight.
- Ported only the brightness subset of `0342` into a standalone patch,
  `xnu/patches/0347-hero2lte-brightness-control.patch`, generated against the
  CI build tree from run `46198326315` (post-`0346`) with CI-relative paths
  (`a/bsd/...`, `a/iokit/...`). It does not include the camera, Bluetooth,
  charger, load-governor, GPU-IRQ or zero-copy hunks that made `0342`
  unapplicable or risky. It adds:
  - `kern.notefe_brightness` (0-255) in `herolte_gl.c`;
  - an `AppleARMBacklight` child of the display with `IODisplayParameters`
    and `backlight-control`, so CoreBrightness has a normal backlight to
    drive (`notefe_bl=0` disables it, default on);
  - GPU present-copy dimming in `herolte_gpu.c`: blend `A + B*C` with
    `C = level/255`, leaving the exact previous blend state at 255;
  - `herobrightmin=N` (default 64, clamped to 12..255) so iOS's missing light
    sensor cannot ask for 1 and leave the panel black.
- The patch dry-applies cleanly from the `xnu/` build root. It does not overlap
  `0346`, so it also applies to the current 5 s charger source.
  `tools/validate-repo.py` reports only the same four pre-existing numbering
  gaps. No kernel build, BOOT write or runtime test has been done yet.
- CI run `46202410816` succeeded, including the Cortex-A53/no-LSE check. The
  full log shows `Applying patch: .../0347-hero2lte-brightness-control.patch`
  and no skip for it; the expected skips are still only `0342`, `0343`, `0344`
  and the pre-existing third-party patches. The new kernel is
  `xnu/out/kernel.development.herolte`, SHA-256
  `d0a2910532b06e1fdfbe563ef20f4b9d3638012228715324ece30e69645ec7b1`;
  its strings include `HEROLTE BRIGHT`, `notefe_brightness` and the
  `AppleARMBacklight` log messages. The verified 5 s charger kernel is
  preserved as `xnu/out/kernel.development.herolte.charger-fast`.
- Built `xnu-boot-brightness-console.img`, SHA-256
  `84f3b7269e2d96ff1433ec117d4adb8d65df76ab64ab17ec5e468b2f3e489f77` (17,971,216
  bytes), from `payload-brightness-console.bin` SHA-256
  `5fc2c03aaa6fbc2beb7ae0530a37e56e6bfa7eef5e58a505b9e66511df6710df`. It keeps
  the 60 Hz / GPU-default / CPU 1976 MHz boot line, adds `herobrightmin=64`
  and `notefe_bl=1`, and is 596 characters, under the 607-character limit.
  Not flashed yet; BOOT still contains the working 5 s charger image
  `xnu-boot-charger-fast-console.img`.
- The user approved a BOOT write and the handset was in TWRP.
  `xnu-boot-brightness-console.img` was written only to
  `/dev/block/platform/155a0000.ufs/by-name/BOOT`; readback SHA-256 matched
  `84f3b7269e2d96ff1433ec117d4adb8d65df76ab64ab17ec5e468b2f3e489f77`.
  USERDATA, EFS, modem, persist, RECOVERY and the bootloader were untouched.
  User follow-up after reboot: the brightness slider **works**. In the same
  reply the user corrected the earlier display report: visual artifacts had
  never actually gone away. Brightness is therefore a working feature, but the
  display artifact issue remains open and must not be described as solved.
  When asked to characterize it, the user selected **top status-bar band**:
  the remaining corruption is mainly a strip near the status bar / top of the
  screen, not whole-screen speckles, scroll tearing or brightness-dependent
  changes.

## 2026-11-29 — top-band artifact isolation: VGR0 boot-arg candidate

- A read-only source/log review was done after the user's correction. It did not
  change source, build images or touch the device. Prior runtime tests recorded
  here showed no artifact change from `herofb2=0`, `sweetfb_gpu=0`,
  `sweetfb_copythreads=0` or `sweetfb_nosync=1`. The remaining top/status-bar
  band is therefore still unexplained. A plausible hypothesis, not a confirmed
  cause, is a scanout/copy handoff at the start of the panel read or the
  VGR0→G1 mux handoff in `0338`; patch `0298` itself documents that a copy
  overrun would corrupt only the top of the next read. The old boot logs predate
  the current brightness image, so they cannot prove the current cause.
- Built a host-only, boot-arg-only diagnostic candidate from the current
  verified kernel (`d0a2910532b06e1fdfbe563ef20f4b9d3638012228715324ece30e69645ec7b1`)
  and the current 596-character brightness command line plus `herovgr=0`.
  `0338` then keeps scaling on the GPU instead of VGR0. This preserves the
  working brightness and charger code, 60 Hz, console, GPU-default clock and
  CPU 1976 MHz; it does not reintroduce `0342`/`0343`/`0344`, 30 Hz or
  `herogpu_mhz`.
- The embedded command line was read back from the payload and is exactly 606
  characters, one below the 607-character truncation limit. It contains exactly
  one `herovgr=0`. `payload-brightness-vgr0.bin` SHA-256 is
  `96f03fc2746479665f233dc27d21d6d8649c463e6134e47e02a137b795ec1c63`;
  `xnu-boot-brightness-vgr0.img` SHA-256 is
  `ba407ec587c2af35166ce2c09dba5aaf2d42a3c84a5094299a46ae73f13fb6ed`
  (17,971,216 bytes). The previously flashed brightness BOOT image file
  `xnu-boot-brightness-console.img` was not overwritten and remains SHA-256
  `84f3b7269e2d96ff1433ec117d4adb8d65df76ab64ab17ec5e468b2f3e489f77`.
- `adb get-state` reported no device attached when the candidate was built, so
  it has **not** been flashed or boot-tested. Device write requires explicit
  approval. If tested, the expected kernel log line is
  `HEROLTE VGR0 PRESENT: herovgr=0; scaling stays on the GPU`.
- The user approved the BOOT write and returned the handset to TWRP. Before the
  write, BOOT still read back as the working brightness image SHA-256
  `84f3b7269e2d96ff1433ec117d4adb8d65df76ab64ab17ec5e468b2f3e489f77`.
  `xnu-boot-brightness-vgr0.img` was written only to
  `/dev/block/platform/155a0000.ufs/by-name/BOOT`; readback SHA-256 matched
  `ba407ec587c2af35166ce2c09dba5aaf2d42a3c84a5094299a46ae73f13fb6ed`.
  USERDATA, EFS, modem, persist, RECOVERY and the bootloader were untouched.
- User follow-up after reboot with `herovgr=0`: the top status-bar artifacts are
  **reduced** compared with the previous brightness image, and brightness and
  charging/cable detection **both still work**. This makes VGR0 a contributing
  factor, not the sole cause; the remaining top band is still open. This image
  is now the current flashed BOOT, but no decision has yet been made about
  keeping it long-term versus further isolation.

## 2026-11-29 — boot optimization survey: loader/payload findings

- User asked to try bringing up the M1 cores and to optimize the boot process.
  Four read-only investigations were launched: M1 topology, loader/payload,
  kernel init stalls, and userspace startup. The loader/payload report is in;
  the others were still running when this was recorded. No source, build or
  device state was changed by the investigations.
- Loader/payload code facts: the current BOOT image is 17,971,216 B, with a
  12,304 B loader padded to 16,384 B and a 16,818,384 B flat payload appended;
  there is no decompression. `shim/hero2lte/xnu_boot.c:57-70` copies ~16.80 MB
  of kernel segments and zeroes ~5.53 MB of BSS one byte at a time, plus ADT
  and boot args. `clean_bytes()` cache maintenance at `:72-80` is unchanged by
  any proposed loop change. The six loader status lines cause ~2 MB of
  uncached framebuffer row writes. The 60 s probe countdown and 30 s loader
  failure delay are not on the current successful path. S-Boot handoff has
  `CNTFRQ=0`, so raw counter cycles must be reported rather than converted to
  milliseconds.
- Safest proposed loader experiment (not built or flashed): replace the byte
  loops with 16-byte `ldp/stp`-style paths with a byte tail, add a raw
  `LOAD CYCLES` counter readout after the copy but before the extra framebuffer
  text, and reuse byte-identical `payload-brightness-vgr0.bin` so kernel, ADT
  and cmdline stay unchanged. This would need its own host-only build and a
  separate explicitly approved BOOT write before any A/B device measurement.
  Expected gain is unmeasured: fewer stores, but UFS read may dominate.
- Boot-arg space: current embedded line is 606/607 chars. `notefe_bl=1` and
  `herobrightmin=64` are compiled defaults in `0347` and together waste 29
  characters; removing both gives 577 chars, optionally also removing
  `a5fb_perf=1` gives 565. These are cleanup options, not proven boot-time
  improvements. Do not remove root/security, watchdog, display/UI, CPU/RAM or
  `herovgr=0` args as part of a loader optimization.
- Preserve: `boot-stock.img` SHA-256
  `2b56e0b00098dd60b341cced6649c771e306abe67cbcdcc9361831178fffcfc3`; never
  write EFS, modem, persist, RECOVERY or the bootloader; USERDATA needs separate
  approval. Current fallback images remain
  `xnu-boot-brightness-vgr0.img` (`ba407ec5…`) and
  `xnu-boot-brightness-console.img` (`84f3b726…`).

## 2026-11-29 — M1/Mongoose cores already online (current runtime proof)

- The M1-core investigation found no missing bring-up patch. The real path is
  `0218` (logical 4..7 → Mongoose MPIDR `0..3`), `0208` (GICv2 IPI), `0219`
  (MIDR/timer diagnostics) and `0223` (sub-4 GiB trampoline), followed by
  `SweetCPU.cpp` `processor_start()`/`CPU_ON`. Patches `0274`, `0321` and
  `0331` only affect scheduler placement and thermal clocks; they do not power
  cores on. `herocpu_mhz=1976` focuses on the Mongoose clock/voltage, while
  `cpus=8` selects all eight ADT CPUs.
- The user returned the handset to TWRP and approved a read-only log pull.
  `python3 tools/herolte-log-pull.py adb artifacts/ios-root/boot-brightness-vgr0.txt`
  decoded flush #59 (596,067 bytes kept). The pulled log is gitignored; its
  SHA-256 is `74331bd86b7964e9fb48892b8766bf8647182cf36dd288b22b0c9ec949bccedd`.
- This is a log from the current image, not an old experiment: line 256 has the
  exact 606-char boot line ending `herobrightmin=64 notefe_bl=1 herovgr=0`;
  line 1682 has `HEROLTE VGR0 PRESENT: herovgr=0; scaling stays on the GPU`;
  line 112 has `AppleARMBacklight published under the display`, and lines
  3933-3983 show live `HEROLTE BRIGHT` changes from the slider.
- Current-runtime CPU proof from that log:
  - `:79` `A5XELTE CPU: requested=8 selected=8 (limit=8)`;
  - `:104-117` CPU4 `CPU_ON target=0x0`, `PSCI CPU_ON rc=0`,
    `mpidr=0x0 came alive; SGI1 OK`, `midr=0x531f0011`;
  - `:119-133` CPU5-7 `target=0x1/0x2/0x3`, all `came alive; SGI1 OK`, all
    `midr=0x531f0011` (Mongoose);
  - `:134` `8/8 CPUs initialized, SGI1 verified`;
  - `:140-155` per-CPU timer sleeps/woke on CPU0-7;
  - `:829` `HEROLTE CPU: Mongoose at 1976 MHz`;
  - `:4399`/`:4402` benchmark loops on CPU4 (Mongoose) at about 1952/1948 MHz
    versus CPU0 (A53) at about 1041/1038 MHz.
- Conclusion: the four M1 cores are already online and running at the intended
  clock on the current working image. No M1 patch or boot-arg change is needed.
  An optional A/B diagnostic would replace `cpus=8` with same-length `cpus=4`
  for an A53-only baseline, then restore the current image; it has not been
  built or requested. No partition write was made for this log pull.

## 2026-11-29 — GPU clock 338 MHz candidate

- User asked to raise the GPU clock. Accepted values in patch `0267` are
  338/390/419/546/600/650 MHz; 650 previously caused widespread corruption and
  338 previously left only the top-band artifacts. User chose the safest step,
  338 MHz.
- Built a host-only, boot-arg-only candidate from the same verified kernel and
  ADT as the current image. To stay under the 607-character limit, the explicit
  `herobrightmin=64` was removed: patch `0347` already defaults the floor to 64,
  so brightness behavior is unchanged. `notefe_bl=1`, `herovgr=0`, 60 Hz,
  console, GPU present, CPU 1976 MHz and all root/watchdog args are preserved.
- The embedded command line was read back from the payload and is exactly 605
  characters, with one `herogpu_mhz=338` and no `herobrightmin`. Payload
  `payload-brightness-gpu338-vgr0.bin` SHA-256 is
  `9a8b572d1aec21f7d63c0bd1096b1a90aa49970fba74c55aa34d3f0194737edc`;
  `xnu-boot-brightness-gpu338-vgr0.img` SHA-256 is
  `195ea5542c1d33e169a1928111ce9c5a88eb5fac3536a57effca90b9ddcd44c2`
  (17,971,216 bytes). No kernel rebuild and no device write were performed.
- Current flashed BOOT remains `xnu-boot-brightness-vgr0.img` SHA-256
  `ba407ec587c2af35166ce2c09dba5aaf2d42a3c84a5094299a46ae73f13fb6ed`. This
  candidate is not flashed yet; a BOOT write requires explicit approval.

## 2026-11-29 — boot optimization survey: userspace findings

- Userspace report was read-only; no source, USERDATA or device change was made.
  There is no hero2lte timing proof that launchd plist parsing is the boot
  bottleneck. The stronger evidence points to DataMigration (already bypassed
  by the tuned root) and hero-run's LaunchServices migration, including a 60 s
  sleep and a past ~3-minute `lsd` rebuild with SpringBoard waiting.
- No-op cmdline cleanup candidates: `herocap=coreduetd:20` (21 chars) appears to
  be inert here because its parser only exists in skipped `0342`; a `strings`
  check of the current kernel found no standalone `herocap` parser.
  `herobrightmin=64` (17 chars) and `notefe_bl=1` (12 chars) are compiled
  defaults in `0347`. Removing all three gives 556 chars. These are cleanup
  options, not measured speedups. `glsb3=1` and `sweettop=1` should not be
  treated as disposable: `glsb3` supplies a CoreAnimation shadow-blur path and
  `sweettop` drives telemetry plus the widget CPU cap.
- Root/drop alternatives (direct `launchd.plist` replacement or the iOS 18 job
  removal set) are not available/applicable on this iOS 16 root; a skipped
  patch tried the former, and the latter is guarded by build prefix >=22.
  `disabled.plist` edits are unreliable on iOS 16 because of
  `disabled.migrated`. Any root/drop change requires a separate USERDATA write
  approval.
- Zero-write timing baseline: with the current BOOT, time from the TWRP reboot
  to `exec SpringBoard`, `libherosb` insertion, first stable frame and usable
  lock screen. This remains the safest way to decide whether any cleanup is
  worth a BOOT write. A first measurement is recorded at the end of this file.
- The user approved the GPU-clock BOOT write and the handset was in TWRP. Before
  the write, BOOT read back as the working 260 MHz image SHA-256
  `ba407ec587c2af35166ce2c09dba5aaf2d42a3c84a5094299a46ae73f13fb6ed`.
  `xnu-boot-brightness-gpu338-vgr0.img` was written only to
  `/dev/block/platform/155a0000.ufs/by-name/BOOT`; readback SHA-256 matched
  `195ea5542c1d33e169a1928111ce9c5a88eb5fac3536a57effca90b9ddcd44c2`.
  USERDATA, EFS, modem, persist, RECOVERY and the bootloader were untouched.
- User follow-up after reboot at 338 MHz: compared with the 260 MHz
  `herovgr=0` image, the top status-bar artifacts are **still reduced** (no
  regression), brightness and charging/cable detection **both still work**, and
  the UI feels **slightly faster**. This makes 338 MHz the preferred GPU clock
  on the current runtime: it gives a small speed gain without returning the
  old widespread corruption from 650 MHz. The explicit `herobrightmin=64` is
  unnecessary because 64 is the compiled default; brightness remains verified.

## 2026-11-29 — boot optimization survey: kernel-init findings

- Kernel-init report was read-only; no source, build, CI or device change was
  made. In the current log (`boot-brightness-vgr0.txt`) the blocking pre-launchd
  path is short: CPU/watchdog registration, UFS takeover/wake/TUR retries,
  partition lookup, BSD root, HFS journal replay/root mount, network stand-in,
  then `exec launchd` (`:79-201`). The many `timer test`, touch, GPU, DECON,
  persistent-log, `TOP 5s` and frame-copy messages are detached/steady-state
  telemetry, not boot waits. Charger 5 s polling is also steady-state and
  required for fast detection.
- The real variable-cost items are UFS setup and HFS journal replay. `ufswait=1`
  is the only proposed functional boot-arg knob, but it affects UFS waits only
  after `su.ready`, so it would not change the early W-LUN TUR failures. It is
  unmeasured and may add latency; do not append it to the current 605-char
  GPU-candidate line without first removing redundant args.
- Safest next kernel experiment, if boot speed is still being pursued: a
  high-number, host-only timing patch (`0348`) that brackets
  `herolte_ufs_rootdev()`, `vfs_mountroot()` and optionally the UFS substeps with
  `mach_absolute_time()` deltas printed as raw cycles (`CNTFRQ=0` from S-Boot).
  It would change no driver behavior, no display/charger path and no cmdline.
  It has not been written or built.
- Do not disable `herotouch`, `herowifi`, `herodrop`, `herogpu`, `sweettop`,
  `herolog`, console, watchdog, root/security or display args as a generic
  "boot optimization"; those remove working features or only remove telemetry.

## 2026-11-29 — timed boot baseline on the current 338 MHz image

- The handset was connected in TWRP. BOOT was read back before the test and
  matched `xnu-boot-brightness-gpu338-vgr0.img` SHA-256
  `195ea5542c1d33e169a1928111ce9c5a88eb5fac3536a57effca90b9ddcd44c2`. There is
  no "Start iOS" button in TWRP; the boot is a normal **Reboot → System** (BOOT
  already holds XNU). The user performed that reboot and reported **about 1.6
  minutes (~96 s) from the reboot to a usable Home Screen**. No build, source
  change or partition write was made for this baseline.
- After the boot the device was back in TWRP. A read-only
  `python3 tools/herolte-log-pull.py adb artifacts/ios-root/boot-gpu338-timed.txt`
  decoded flush #26 (736,877 bytes kept, 11,727 lines), SHA-256
  `d1c69f5bebb95caa7a73a930c1df11d8c66ed6b45595df8499e6db80bedf4cbe`. The file
  and its `.bin` side file are gitignored.
- This log is from the flashed 338 MHz runtime: `:258` has the exact 605-char
  cmdline ending `herovgr=0 herogpu_mhz=338` with no `herobrightmin`; `:793-794`
  reports the GPU at 338 MHz; `:829` Mongoose at 1976 MHz; `:1582`
  `HEROLTE VGR0 PRESENT: herovgr=0; scaling stays on the GPU`.
- Boot-relative markers (the RTC is unset, so launchd's `1969-12-31 16:00:NN`
  values are effectively seconds since the clock started): `exec launchd` at
  `:203`; boot-args at `30.895760 s` (`:258`); `Early boot complete` at
  `33.088518 s` (`:537`); `HEROLTE GL: SpringBoard launch 1 ... libherosb
  inserted` at `:572`; `exec SpringBoard` at `:578`; backboardd shim at `:710`
  and `exec backboardd` at `:715`, with its first timestamped lines at ~42 s.
  So kernel + early launchd complete in ~33 s and roughly the other ~63 s of
  the user's ~96 s is spent after early boot, in userspace/SpringBoard startup.
- This shifts priority away from loader and kernel-init micro-optimization: the
  measured headroom is mostly userspace. It agrees with the earlier userspace
  survey (DataMigration/LaunchServices), not with launchd plist parsing.
- Detail on the LaunchServices path: `hero-run` forks the census child
  (`gpu/eagl/test/hero-run.c:1260-1264`), which unconditionally `sleep(60)` then
  runs the LS migrator (`:316-320`). The current log reports
  `LS migrator: performMigration 1, 166 s` at `:3840`. Because it is forked, it
  is **not a hard UI gate**, but it competes for CPU during early UI (e.g.
  `TOP 5s: SpringBoard 295% ...` at `:2029`). Removing or shortening that sleep
  has not been tested and must not be treated as a proven speedup.
- A late M1-core follow-up confirmed the extra `/cpus` reference in
  `SweetPlatformExpert.cpp` only publishes CPU nubs from the ADT; it does not
  change the earlier conclusion that all eight CPUs are already started via
  `cpus=8` and PSCI `CPU_ON`. No change was made.

## 2026-11-29 — pinpointing the ~63 s userspace gap

- Read-only analysis of `artifacts/ios-root/boot-gpu338-timed.txt`; no source,
  build or device change. The log has two independent periodic markers that can
  be cross-checked: `TOP 5s` samples and the `HEROLTE LOG: alive N s` heartbeat
  (every sixth 10 s tick, patch `0207`). Each 60 s heartbeat falls exactly 12
  `TOP 5s` samples later (hearts at lines 3535/5560/8334/11072 follow TOP
  samples 10/22/34/46), confirming a 5 s TOP cadence and no dropped heartbeat.
- Anchoring TOP sample 1 just after backboardd's ~42-44 s timestamped lines
  (`:1491-1675`) gives an approximate absolute map: TOP sample k is at about
  `45 + 5*(k-1)` s from boot. The kernel heartbeat counter starts at about 30 s,
  consistent with `herolte_log_start()` running during UFS init just before
  `exec launchd`. The user's ~96 s usable Home Screen therefore lands near TOP
  samples 11-12 (lines 3651/3964).
- Mapped timeline: kernel/UFS/root mount to `exec launchd` ~30 s; boot-args at
  `30.895760 s` (`:258`); `Early boot complete` at `33.088518 s` (`:537`);
  SpringBoard shim at `:572` and `exec SpringBoard` at `:578`, then backboardd
  at `:710-715`, all in roughly 33-44 s. The remaining ~50 s to usable UI has
  **no single blocking stall** in the log: every `TOP 5s` sample reports the
  machine near or above its 800% eight-core budget (824%, 1366%, 807%, 627%,
  822%, 989%, 1086%, 916%, 649%, 430%, 592%). The work merely moves between
  processes.
- Dominant consumers by window: 45 s launchd 151%, SpringBoard 102%,
  mediaserverd 78%; 50 s locationd 219%, UserEventAgent 144%; 55 s PosterBoard
  178%; 60 s mobileassetd 88%, PosterBoard 76%; 65 s SpringBoard 295%,
  PosterBoard 187%; 70 s SpringBoard 488%; 75 s backboardd 190%, duetexpertd
  111%, dasd 96%; 80-100 s backboardd plus multiple widgets at ~60% each.
- Conclusion: the ~63 s is **aggregate CPU contention during the full userspace
  daemon/widget startup storm**, not loader time, UFS/HFS init, launchd plist
  parsing, or one waiting call. This is consistent with the slight gain from
  more GPU/CPU clock and explains why a byte-copy or single-stall fix is unlikely
  to give a large improvement. Candidate optimizations would have to reduce the
  amount of concurrent startup work (for example widget/daemon policy), not
  speed up one path.
- No code change was made from this analysis. The forked LS census child still
  sleeps 60 s and its migration took 166 s, but it is not in the hard UI path;
  do not shorten it without a controlled A/B. Any USERDATA/root/drop change for
  such an A/B needs separate explicit approval.

## 2026-11-29 — widget-cap 10% A/B candidate (host-only)

- Based on the CPU-contention finding, built a boot-arg-only candidate that
  replaces the inert `herocap=coreduetd:20` with `herowidgetcap=10`. Patch `0324`
  accepts `herowidgetcap=N` (percent of one core, default 30, 0 off), so this
  lowers the WidgetKit cap from 30% to 10% without adding any new parser or
  kernel change. Rationale: several widgets are shown near 60% each during the
  slow window; freeing CPU should help SpringBoard, but this is a hypothesis,
  not a measured speedup. Widgets may render more slowly afterwards.
- Same verified kernel (`d0a29105…`), same ADT (`4a64a40e…`), same loader
  (`6d7290bf…`) and same preserved stock BOOT (`2b56e0b0…`) as the current
  runtime. Embedded cmdline is 601 characters and keeps `herovgr=0`,
  `herogpu_mhz=338`, `notefe_bl=1`, 60 Hz, console, CPU 1976 MHz, all eight CPUs
  and every root/security/watchdog argument. `herobrightmin` remains absent
  because 64 is the compiled default.
- Byte comparison against `payload-brightness-gpu338-vgr0.bin`: only 53 bytes
  differ, all inside the cmdline region (`0x26f..0x2a4`, within `0x48..0x2a7`).
  Payload `payload-widgetcap10.bin` SHA-256
  `e9c629b32cf93b3a376e0402a6328c593f7f16fe157fa3c237da336372192b2e`;
  `xnu-boot-widgetcap10.img` SHA-256
  `f5151655003fe9cf711e96de26cf7a7bfea0ba1698a57908f7ef9ac8c37e95fc`
  (17,971,216 bytes), packed with `--partition-size 41943040`.
- Not flashed and not boot-tested. Current flashed BOOT is still
  `xnu-boot-brightness-gpu338-vgr0.img` SHA-256
  `195ea5542c1d33e169a1928111ce9c5a88eb5fac3536a57effca90b9ddcd44c2`.
  A BOOT write needs explicit approval, and a reboot needs separate approval.
  Fallback after a bad result is that current image; `boot-stock.img` remains
  untouched.
- The user approved the BOOT write and the handset was in TWRP. Before the
  write, BOOT read back as the current 338 MHz image SHA-256
  `195ea5542c1d33e169a1928111ce9c5a88eb5fac3536a57effca90b9ddcd44c2`.
  `xnu-boot-widgetcap10.img` was written only to
  `/dev/block/platform/155a0000.ufs/by-name/BOOT`; readback SHA-256 matched
  `f5151655003fe9cf711e96de26cf7a7bfea0ba1698a57908f7ef9ac8c37e95fc`.
  USERDATA, EFS, modem, persist, RECOVERY and the bootloader were untouched.
- User follow-up after reboot with `herowidgetcap=10`: boot to a usable Home
  Screen was **faster, about 60-80 s**, versus the ~96 s baseline measured with
  the 30% default cap. Nothing regressed (brightness, charging, 60 Hz, console
  and general UI all fine). The remaining top status-bar artifact is **still
  present but unchanged**, so the widget cap is a boot-time improvement, not a
  display fix. This makes `herowidgetcap=10` the preferred setting. The A/B was
  boot-arg-only: same kernel, ADT, loader and USERDATA as the 96 s baseline.
  Confirming this boot with a read-only log pull (embedded cmdline and
  `HEROLTE CAP: ... limited to 10%` lines) was deferred by the user to the next
  session; the handset was disconnected at stop. No further device action is
  pending until then.
- Next-session confirmation completed read-only: the handset was in TWRP with
  USB attached, BOOT read back as `xnu-boot-widgetcap10.img` SHA-256
  `f5151655003fe9cf711e96de26cf7a7bfea0ba1698a57908f7ef9ac8c37e95fc`, and
  `python3 tools/herolte-log-pull.py adb artifacts/ios-root/boot-widgetcap10.txt`
  decoded flush #3720 (3,209,645 bytes kept, 45,834 lines), SHA-256
  `ddb4feeb9da13af2e7833f3e9164c69fb89abe591a1951e7937db812acbf1a29`. The
  `.txt` and `.bin` are gitignored. No partition was written.
- Runtime confirmation from that log: `:257` has the exact 601-character cmdline
  with one `herowidgetcap=10`, no `herocap=`, and `herovgr=0 herogpu_mhz=338`
  intact. `:2151-2154`, `:2882`, `:3012-3013` and later lines show
  `HEROLTE CAP: <widget> limited to 10% of a core: 0`, i.e. the cap applied
  successfully. `Early boot complete` at `:545` is `33.299803 s`, essentially
  identical to the 30%-cap baseline's `33.088518 s`, confirming the kernel and
  launchd path is unchanged and only userspace behavior moved.
- Quantitative check of the user's faster result: counting `TOP 5s` samples to
  the first sample at or below 200% of the eight-core budget, the 30% baseline
  needed 19 samples (line 4854) while the 10% boot needed 10 samples (line 3435).
  At the verified 5 s cadence that is about 45 s less CPU contention, the same
  direction as the user's 96 s → 60-80 s stopwatch result. This is a proxy for
  first-stable-UI, not a replacement for the user's measurement.

## 2026-11-30 — top-band artifact: 390 MHz GPU A/B candidate

- Read-only artifact review concluded the remaining top band is **not** a VGR0
  scaling artifact: with `herovgr=0` the runtime has exactly one
  `HEROLTE VGR0 PRESENT: herovgr=0; scaling stays on the GPU` line
  (`boot-widgetcap10.txt:1590`), so VGR0 is never entered and `hfb_idma` stays on
  G1. DECON scanout is healthy (`:2096` 12 frames/200 ms, period 16598 us,
  reading 11302 us, top line 2560; `:2137` similar at 30 s), so the remaining
  hypothesis is the GPU/Mali render plus CPU-to-panel copy overlapping the
  panel read at the top of the framebuffer. Previous clock history still fits:
  650 MHz caused widespread corruption, 338 MHz left only the top band, and
  `herovgr=0` reduced it further.
- User chose to test the next accepted GPU clock step rather than only compare
  logs. Patch `0267` accepts 338/390/419/546/600/650 MHz. Built a boot-arg-only
  candidate changing `herogpu_mhz=338` to `herogpu_mhz=390` (same length, so the
  cmdline stays 601 characters). `herowidgetcap=10`, `herovgr=0`, `notefe_bl=1`,
  60 Hz, console, CPU 1976 MHz, all eight CPUs and every root/security/watchdog
  argument are unchanged. Same verified kernel, ADT, loader and stock BOOT.
- Byte comparison against `payload-widgetcap10.bin`: only 2 bytes differ
  (`0x29f..0x2a0`, the two clock digits), all inside the cmdline region.
  Payload `payload-widgetcap-gpu390.bin` SHA-256
  `906410899e5f0fa327587791e3a817b16069b83b7a2b85d646fc8c90d4d27d09`;
  `xnu-boot-widgetcap-gpu390.img` SHA-256
  `36f07d056ccf11ebe610075dcc3f4546d9d01a849590919cefcae2334b9787fb`
  (17,971,216 bytes), packed with `--partition-size 41943040`.
- Not flashed and not boot-tested. Current flashed BOOT is still
  `xnu-boot-widgetcap10.img` SHA-256
  `f5151655003fe9cf711e96de26cf7a7bfea0ba1698a57908f7ef9ac8c37e95fc`.
  A BOOT write needs explicit approval and a reboot needs separate approval.
  Fallback is that current image; `boot-stock.img` remains untouched.
- The user approved the BOOT write and the handset was in TWRP. Before the
  write, BOOT read back as the current 338 MHz image SHA-256
  `f5151655003fe9cf711e96de26cf7a7bfea0ba1698a57908f7ef9ac8c37e95fc`.
  `xnu-boot-widgetcap-gpu390.img` was written only to
  `/dev/block/platform/155a0000.ufs/by-name/BOOT`; readback SHA-256 matched
  `36f07d056ccf11ebe610075dcc3f4546d9d01a849590919cefcae2334b9787fb`.
  USERDATA, EFS, modem, persist, RECOVERY and the bootloader were untouched.
- User follow-up after reboot at 390 MHz: the top status-bar band is **the same
  as at 338 MHz** (still visible, no improvement from the higher clock), while
  brightness, charging and 60 Hz **all still work** and the UI feels **faster**.
  So 390 MHz is a free speed gain with no artifact regression and is now the
  preferred GPU clock. It does not fix the remaining top-band artifact; the
  clock/overlap hypothesis remains unproven for that band. Fallback remains
  `xnu-boot-widgetcap10.img` SHA-256
  `f5151655003fe9cf711e96de26cf7a7bfea0ba1698a57908f7ef9ac8c37e95fc`.
- Runtime confirmation completed read-only: the handset was in TWRP with USB
  attached, BOOT read back as `xnu-boot-widgetcap-gpu390.img` SHA-256
  `36f07d056ccf11ebe610075dcc3f4546d9d01a849590919cefcae2334b9787fb`, and
  `python3 tools/herolte-log-pull.py adb artifacts/ios-root/boot-widgetcap-gpu390.txt`
  decoded flush #13 (417,837 bytes, 6,014 lines), SHA-256
  `d4cb47830b5a66f134ca2612a62972be7de0fb8c1b0e8ec7739e3de9edbf9207`. The
  `.txt` and `.bin` are gitignored. No partition was written.
- Confirmed in that log: `:255` has the exact 601-character cmdline with one
  `herogpu_mhz=390`, one `herowidgetcap=10`, one `herovgr=0` and no
  `herobrightmin` or `herocap=`. `:773` shows `G3D_PLL` locked for 390 MHz and
  `:778` measures `7842370 GPU cycles in 20108 us -> 390 MHz`, so the boot arg
  really produced the intended clock. `:1583` is the single
  `HEROLTE VGR0 PRESENT: herovgr=0; scaling stays on the GPU` line, and
  `:1939-1940`, `:2609`, `:3038-3039`, `:3345-3346` and later lines show
  `HEROLTE CAP: <widget> limited to 10% of a core: 0`. DECON remains unchanged
  from the 338 MHz boot (`:1948` 13 frames/200 ms, period 16602 us, reading
  11302 us, top line 2560; `:1987` similar at 30 s), confirming the higher clock
  neither changes scanout timing nor fixes the top band.
- Read-only comparison of every `A5XELTE FB: frames=` telemetry window in the six
  persistent logs. The copy metrics do **not** separate the good/bad display
  states. The old widespread-artifact boots (`boot.txt`, `boot-nosync.txt`) had
  median average copies of 2196 us and 1716 us, while the current
  top-band-only boots (`boot-brightness-vgr0.txt`, `boot-gpu338-timed.txt`,
  `boot-widgetcap10.txt`, `boot-widgetcap-gpu390.txt`) had medians of 4124 us,
  2949 us, 4009 us and 2878 us. Total `overwritten` never exceeded 174 of
  15,685 swaps in `boot.txt` and was zero in the 390 MHz log. The severe 650 MHz
  boot therefore had faster, not slower, copies than today's reduced artifact.
  This substantially weakens the earlier "CPU copy overruns the top of the
  panel read" hypothesis and leaves the discriminators on the GPU/userland
  composition path: lowering GPU/CPU clock and `herovgr=0` improved the image,
  while copy thread count and DECON sync made no difference.
- Source review found two boot-arg-controlled status-bar/UI composition hooks
  still active in every test so far. `gpu/eagl/src/herosb.c:107-129` and
  `:153-167` replace UIKit's status-bar fallback with
  `_UIStatusBarVisualProvider_Phone` and force home-gesture settings;
  `gpu/hakios-gl/src/ca_hooks.c:97-139` supplies CoreAnimation function 40,
  a four-sample shadow blur, only when `glsb3=1`. The current log confirms
  `libherosb` is inserted (`:569`) and SpringBoard's frame-rate caps are raised
  (`:865`), but a status-bar-round log line was not captured in the pulled
  window. These are now the leading read-only suspects for a band localized to
  the status bar; neither is a proven cause.

## 2026-11-30 — herosb=0 status-bar hook A/B candidate (host-only)

- User chose `herosb=0` as the next diagnostic. Built a boot-arg-only candidate
  from the current 390 MHz runtime by replacing `herosb=1` with `herosb=0`;
  the embedded cmdline remains exactly 601 characters. Every other argument is
  unchanged: 390 MHz GPU, 1976 MHz CPU, eight CPUs, `herowidgetcap=10`,
  `herovgr=0`, `notefe_bl=1`, `glsb3=1`, 60 Hz and console.
- Byte comparison against `payload-widgetcap-gpu390.bin`: exactly one byte
  differs (`0x269`, the final digit of `herosb`). Payload
  `payload-widgetcap-gpu390-herosb0.bin` SHA-256
  `21797db18efda88b6acb7ff8e8e21a0a3bca9759937254a9092b760cb1161612`;
  `xnu-boot-widgetcap-gpu390-herosb0.img` SHA-256
  `9467218a9720bbfe2ff87edd4c859a80d258cd9c3665b2323e41900da11f6361`
  (17,971,216 bytes), packed from the preserved stock checkpoint with
  `--partition-size 41943040`.
- Not flashed and not boot-tested. Current flashed BOOT remains
  `xnu-boot-widgetcap-gpu390.img` SHA-256
  `36f07d056ccf11ebe610075dcc3f4546d9d01a849590919cefcae2334b9787fb`.
  A BOOT write needs explicit approval and a reboot needs separate approval.
  Fallback remains that current 390 MHz image; `boot-stock.img` is untouched.
  Expected diagnostic effect: no `libherosb` insertion in SpringBoard, no
  `_UIStatusBarVisualProvider_Phone` replacement and no SpringBoard frame-rate
  cap raise. This may restore the red/fallback status bar and remove wallpaper
  injection or 60 fps animation caps, so it is an isolation test, not a
  proposed final runtime.
- The user approved the BOOT write and the handset was in TWRP. Before the
  write, BOOT read back as the current 390 MHz image SHA-256
  `36f07d056ccf11ebe610075dcc3f4546d9d01a849590919cefcae2334b9787fb`.
  `xnu-boot-widgetcap-gpu390-herosb0.img` was written only to
  `/dev/block/platform/155a0000.ufs/by-name/BOOT`; readback SHA-256 matched
  `9467218a9720bbfe2ff87edd4c859a80d258cd9c3665b2323e41900da11f6361`.
  USERDATA, EFS, modem, persist, RECOVERY and the bootloader were untouched.
- User follow-up after reboot with `herosb=0`: the top status-bar band is
  **the same as with herosb=1**. The status bar itself still looks **normal**;
  wallpaper was not reported changed, but **animations are slower**, which is
  consistent with losing the SpringBoard frame-rate cap raise in libherosb and
  confirms the boot-arg change took effect. This rules out the libherosb
  status-bar/gesture path as the cause of the remaining band and makes
  `herosb=1` still preferred for smoothness. Restore target remains
  `xnu-boot-widgetcap-gpu390.img` SHA-256
  `36f07d056ccf11ebe610075dcc3f4546d9d01a849590919cefcae2334b9787fb`.

## 2026-11-30 — glsb3=0 shadow-blur A/B candidate (host-only)

- Because `herosb=0` left the top band unchanged, the user chose the remaining
  boot-arg diagnostic. Built from the preferred 390 MHz / `herosb=1` runtime by
  replacing `glsb3=1` with `glsb3=0`; the embedded cmdline stays exactly 601
  characters. GPU 390 MHz, CPU 1976 MHz, eight CPUs, `herowidgetcap=10`,
  `herovgr=0`, `herosb=1`, `notefe_bl=1`, 60 Hz and console are unchanged.
- Byte comparison against `payload-widgetcap-gpu390.bin`: exactly one byte
  differs (`0x24f`, the final digit of `glsb3`). Payload
  `payload-widgetcap-gpu390-glsb30.bin` SHA-256
  `7bde55b2342e4f6470f5da8cae2dbee0d37a051159c93edbec2207f5aee1ef15`;
  `xnu-boot-widgetcap-gpu390-glsb30.img` SHA-256
  `29fcdf2f5a70d061aab31758452351438d082695b9cd1aaa81c385ea919335f9`
  (17,971,216 bytes), packed from the preserved stock checkpoint with
  `--partition-size 41943040`.
- Not flashed and not boot-tested. The handset currently still contains the
  `herosb=0` diagnostic BOOT SHA-256
  `9467218a9720bbfe2ff87edd4c859a80d258cd9c3665b2323e41900da11f6361`, but the
  restore/fallback target remains `xnu-boot-widgetcap-gpu390.img` SHA-256
  `36f07d056ccf11ebe610075dcc3f4546d9d01a849590919cefcae2334b9787fb`.
  A BOOT write needs explicit approval and a reboot needs separate approval.
  Expected diagnostic effect: CoreAnimation function 40 is left unsupported, so
  whatever uses that small four-sample shadow blur is not drawn. This is an
  isolation test, not a proposed final runtime.
- The user approved the BOOT write and the handset was in TWRP. Before the
  write, BOOT read back as the `herosb=0` diagnostic SHA-256
  `9467218a9720bbfe2ff87edd4c859a80d258cd9c3665b2323e41900da11f6361`.
  `xnu-boot-widgetcap-gpu390-glsb30.img` was written only to
  `/dev/block/platform/155a0000.ufs/by-name/BOOT`; readback SHA-256 matched
  `29fcdf2f5a70d061aab31758452351438d082695b9cd1aaa81c385ea919335f9`.
  USERDATA, EFS, modem, persist, RECOVERY and the bootloader were untouched.
- User follow-up after reboot with `glsb3=0`: the top status-bar band is
  **the same as with glsb3=1**. Removing the injected CoreAnimation small
  shadow-blur shader caused **no obvious UI appearance change**, and
  brightness, charging and 60 Hz smoothness **all still work**. Together with
  the `herosb=0` result, this rules out both host-arg-controlled status-bar/UI
  composition hooks as causes. `glsb3=1` and `herosb=1` remain preferred in the
  final runtime because they are the validated settings; neither explains the
  remaining band. Restore target remains `xnu-boot-widgetcap-gpu390.img`
  SHA-256 `36f07d056ccf11ebe610075dcc3f4546d9d01a849590919cefcae2334b9787fb`.

## 2026-11-30 — restore preferred 390 MHz runtime

- After both negative A/B results, the user approved restoring the preferred
  runtime and returned the handset to TWRP. Before the write, BOOT read back as
  the `glsb3=0` diagnostic SHA-256
  `29fcdf2f5a70d061aab31758452351438d082695b9cd1aaa81c385ea919335f9`.
  `xnu-boot-widgetcap-gpu390.img` was written only to
  `/dev/block/platform/155a0000.ufs/by-name/BOOT`; readback SHA-256 matched
  `36f07d056ccf11ebe610075dcc3f4546d9d01a849590919cefcae2334b9787fb`.
  USERDATA, EFS, modem, persist, RECOVERY and the bootloader were untouched.
- Current BOOT is again the validated runtime: GPU 390 MHz, CPU 1976 MHz,
  eight CPUs, `herosb=1`, `glsb3=1`, `herowidgetcap=10`, `herovgr=0`,
  `notefe_bl=1`, 60 Hz and console. The remaining top status-bar band is
  unchanged by the `herosb=0`, `glsb3=0` and 390 MHz A/Bs; its cause remains
  open and should not be described as solved. Reboot after the restore has not
  been requested yet.
