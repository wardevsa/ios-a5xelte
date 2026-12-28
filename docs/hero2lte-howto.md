# Trying iOS 16 on the Galaxy S7 Edge (SM-G935F, Exynos 8890)

Experimental adaptation of the `herolte` port. It **erases USERDATA** and
replaces BOOT. Use a flat **SM-G935F (Exynos 8890)** with an unlocked
bootloader and TWRP. TheSnapdragon G9350/G935FD variants and the flat S7 are
different hardware; this branch has not been tested on them.

The kernel is deliberately built as `MACHINE_CONFIG=HEROLTE`; the Exynos 8890
drivers key on that config, and the Edge identity is supplied by the ADT.
Internal names such as `/herolte-ufs` and `/private/var/herolte/` are kept for
kernel compatibility. See [hero2lte-bringup.md](hero2lte-bringup.md) for the
hardware delta and the values still needing verification.

Apple's IPSW, your phone's BOOT/VENDOR partitions, Wi-Fi firmware and network
credentials are private. Do not commit them.

## 0. Inventory and backups (read-only)

With the G935F booted into TWRP and `adb` available:

```sh
sh tools/hero2lte-collect.sh hero2lte-device.txt
```

Check the model, `/proc/cmdline`, the `BOOT`/`USERDATA`/`VENDOR` symlinks and
their sizes. The usual 8890 names are `BOOT=sda5`, `VENDOR=sda16` and
`USERDATA=sda18`, but use what your phone reports. Keep EFS and BOOT backups
on the PC. The inventory script does not write partitions.

On this handset the current BOOT image was a Linux/Omarchy checkpoint, not
Samsung Android stock. Keep the pulled `boot-stock.img` untouched; all
candidates below are built from a copy of that file.

Optional: dump the stock BOOT for repacking (no partition write):

```sh
adb shell dd if=/dev/block/platform/155a0000.ufs/by-name/BOOT of=/tmp/boot-stock.img
adb pull /tmp/boot-stock.img
python3 tools/herolte-pack-boot.py info boot-stock.img
```

## 1. Kernel (public GitHub Actions)

1. Fork this repository and enable Actions.
2. Push this `hero2lte` branch, or run the **xnu** workflow manually with
   `MACHINE_CONFIG=HEROLTE` (the default).
3. Download `xnu-kernel-<runner>`; it contains
   `kernel.development.herolte`. This branch changes the battery design
   capacity to 3600 mAh in patch 0220; no extra boot argument is needed.

## 2. iOS root image (private repository)

Create a **private** repository, push this branch as `ios-root-build`, and run
the `ios-root` workflow. It stages the iPhone X (iPhone10,3) iOS 16.7.16 root
into a 20 GiB HFSX image and publishes `root.img.gz.part00..02`, `d22ap.adt`
and `SHA256SUMS`. Download them; put `d22ap.adt` in the gitignored
`research/ipsw-x/` directory.

## 3. GPU userland (public GitHub Actions)

Run the **mesa-ios** workflow and download its artifact: Mesa Panfrost for the
Mali-T880, the EAGL bridge, the SpringBoard/app helpers, the audio plug-in and
`hero-run`.

## 4. Loader, ADT and payload

Build the stage-0 probe and XNU loader:

```sh
cd shim/hero2lte && CROSS=aarch64-none-elf- sh build.sh && cd ../..
```

If the Edge's S-Boot framebuffer differs from the flat S7's `0xe2a00000`,
rebuild with the verified values from the probe:

```sh
cd shim/hero2lte
CFLAGS_EXTRA='-DHERO_FB_BASE=0x... -DHERO_FB_WIDTH=1440 -DHERO_FB_HEIGHT=2560 -DHERO_DECON_F=0x...' \
  CROSS=aarch64-none-elf- sh build.sh
cd ../..
```

Generate the ADT (uses the Edge identity but keeps the kernel's exact lookup
names):

```sh
python3 tools/mkadt_hero2lte.py hero2lte.adt --bank2 --bank2-mb 2048 --iphone8
# With patches 0326-0329, add RAM from the first bank:
python3 tools/herolte-adt-ram-banks.py hero2lte.adt hero2lte-3g.adt
```

Do not rename `/herolte-ufs`, `samsung,a5xelte-display` or `a5xelte-fbcon` in
the generated ADT; the HEROLTE-configured kernel looks for them by name.

Build the payload (boot line must stay under 608 characters):

```sh
CMDLINE="heroaudio=3 heroquantum=500 debug=0xc keepsyms=1 -noprogress rd=ufsroot0 \
ufsroot=USERDATA ufsrw=1 rootrw=1 cs_enforcement_disable=1 unentitled_ios_sim_launch=1 \
ignition_level=1 launchd_unsecure_cache=1 wdt=-1 -wdt_no_pmu wdt_test=no_user_checkin \
a5fb_keep_on=1 a5fb_perf=1 a5fb_hz=60 sweetfb_native=1 sweetfb_scale=1 \
sweetfb_lw=750 sweetfb_lh=1334 sweetfb_gpu=1 cpus=8 herogl=1 sweettop=1 \
vm_compression_limit=98304 vm_compressor=2 \
heronoexec=vmd,searchd,ReportCrash,aggregated,analyticsd,cloudd,homed,driverkitd \
glsb3=1 herocpu_mhz=1976 herosb=1 herowidgetcap=10 notefe_bl=1 herovgr=0 \
herogpu_mhz=390"

python3 tools/mkpayload.py kernel.development.herolte hero2lte-3g.adt payload.bin \
  --cmdline "$CMDLINE"
```

Keep `-noprogress`: a line without it panicked early on the flat S7. The
upstream line with `sweetsample=-` is 614 characters; `mkpayload.py` silently
truncates at 607, so the Edge command omits that optional process-sampler
switch. This value is 601 characters. `herobrightmin=64` is omitted because 64
is the compiled default in patch `0347`; brightness is unchanged. The inert
`herocap=coreduetd:20` was replaced by `herowidgetcap=10` (patch `0324`), which
saves 4 characters and lowers the WidgetKit cap from 30% to 10% of one core.

This is the current preferred 60 Hz line. Keep `herovgr=0`: it leaves scaling on
the GPU and reduced the top status-bar artifacts. `herogpu_mhz=390` was tested
with `herovgr=0`: it is faster than the 338 MHz step and the bootloader's 260 MHz
default, with no artifact regression; brightness, fast charging and 60 Hz still
work. It does **not** remove the remaining top status-bar band, which is visible
at both 338 and 390 MHz. `herowidgetcap=10` reduced measured boot time to a
usable Home Screen from about 96 s to about 60-80 s with no other regression.
Do not re-add `herogpu_mhz=650`, which caused widespread corruption. Without
`herovgr=0`, 338 MHz left the top-band artifacts, so the two arguments should be
kept together. The 2288 MHz CPU setting was not retested with this GPU clock;
1976 MHz is the verified value.

Charger state is read from the MAX77854 charger slave `0x69` by patch `0346`.
HEROLTE battery/charger polling is every 5 s, so cable and charging changes
are visible quickly and the watchdog is cleared often. Optional boot arguments:
`herochgwdt=0` makes it read-only, and `herochgma=N` sets the input current
limit (default 1500 mA, maximum 2000; `0` keeps S-Boot's limit).

Brightness is provided by patch `0347`. An `AppleARMBacklight` child under the
display exposes `IODisplayParameters` to CoreBrightness; its value is mapped to
`kern.notefe_brightness` (0-255) and `herolte_gpu.c` scales the GPU's present
copy by `level/255`. This needs the GPU path (`herogl=1`, present in the clean
line above). Optional boot arguments: `herobrightmin=N` sets the dimmest level
(default 64, clamped to 12..255) and `notefe_bl=0` disables the backlight child.
`sysctl kern.notefe_brightness=128` can test the panel path without the slider.

## 5. Probe first (recommended)

Pack the stage-0 probe into a copy of the stock BOOT and flash only BOOT:

```sh
python3 tools/herolte-pack-boot.py pack boot-stock.img \
  shim/hero2lte/out/probe.Image probe-boot.img --partition-size 41943040
```

Install as Boot in TWRP and reboot. Expected: white text over the Samsung logo
with EL/SCTLR/FDT/IMAGE/MIDR/MPIDR/CNTFRQ/initrd values, then a countdown back
to TWRP. Photograph it and add the values to `HERO2LTE_PROGRESS.md`. If there
is no text, rebuild the loader with the framebuffer override above. Restore
`boot-stock.img` to Boot before continuing.

## 6. Boot image and drop zone

```sh
python3 tools/herolte-pack-boot.py pack boot-stock.img \
  shim/hero2lte/out/xnu_boot.Image xnu-boot.img \
  --append payload.bin --partition-size 41943040
```

S-Boot leaves little room between initrd and FDT, so `--append` puts the
payload after the loader Image. The `herolte-pack-boot.py` host tool is shared
and works for the Edge BOOT header.

Prepare `drop/` exactly as in the flat S7 howto: GPU libraries from the
`mesa-ios` artifact, Wi-Fi firmware from **your** VENDOR partition, and your
`wifi/network.txt` (gitignored). The kernel still installs these under
`/private/var/herolte/`:

```sh
adb shell "mkdir -p /tmp/ven && mount -o ro /dev/block/sda16 /tmp/ven"
adb pull /tmp/ven/etc/wifi/bcmdhd_sta.bin_c0_plus_blob drop/wifi/fw.bin
adb pull /tmp/ven/etc/wifi/bcmdhd_clm.blob            drop/wifi/clm.blob
adb pull /tmp/ven/etc/wifi/nvram.txt_c0_plus          drop/wifi/nvram.txt
adb shell umount /tmp/ven
python3 tools/herolte-drop.py adb \
  autorun=M/hero-run test=M/eagl_ca_test gl.env=drop/gl.env test.env=drop/test.env \
  disabled.list=drop/disabled.list wallpaper.off=drop/wallpaper.off gestures.off=drop/gestures.off \
  lib/libdrm.2.dylib=M/lib/libdrm.2.dylib lib/libOSMesa.8.dylib=M/lib/libOSMesa.8.dylib \
  lib/libheroeagl.dylib=M/lib/libhakiosgl.dylib lib/libherosb.dylib=M/lib/libherosb.dylib \
  lib/libheroapp.dylib=M/lib/libheroapp.dylib \
  audio/HakiosAudio=M/audio/HakiosAudio audio/Info.plist=M/audio/Info.plist \
  wifi/fw.bin=drop/wifi/fw.bin wifi/clm.blob=drop/wifi/clm.blob \
  wifi/nvram.txt=drop/wifi/nvram.txt wifi/network.txt=drop/wifi/network.txt
```

## 7. Flash (TWRP)

Confirm the by-name links first; do not assume the flat S7 numbers. Unmount
`/data` in TWRP. Writing USERDATA destroys Android data.

```sh
python3 tools/herolte-flash-root.py adb root.img.gz.part00 root.img.gz.part01 \
  root.img.gz.part02 --state flash.state

adb push xnu-boot.img /tmp/boot.img
adb shell "dd if=/tmp/boot.img of=/dev/block/platform/155a0000.ufs/by-name/BOOT bs=1048576 conv=fsync"
adb shell "head -c $(stat -c %s xnu-boot.img) /dev/block/platform/155a0000.ufs/by-name/BOOT | sha256sum"
sha256sum xnu-boot.img
adb reboot
```

The first boot takes several minutes. Start iOS from TWRP, not by rebooting
inside iOS: the touch panel loses power on a warm reboot.

## 8. Logs and recovery

After returning to TWRP:

```sh
python3 tools/herolte-log-pull.py adb boot.txt
```

Attach a screen photo, `boot.txt` and the probe values when reporting an
issue. Logs can contain Wi-Fi network names, though not the passphrase.

To return to Android, write `boot-stock.img` back to BOOT and format Data in
TWRP.
