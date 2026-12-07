# Building the whole `herolte` port on Linux

`docs/herolte-howto.md` is the authoritative guide. Step 2 there builds the
iOS root in a **private** repository with the macOS `ios-root` workflow. This
page does the same work **locally on Linux**, start to finish, and records the
differences found on a real SM-G930F (`G930FXXU8EVG3` bootloader). No macOS and
no private repository are needed.

Everything below was run on Fedora 45 x86_64. The commands use Fedora's
package names; the same packages on Debian/Ubuntu, Arch and openSUSE are
listed next to them.

## Why this page exists: the private-repo workflow

Step 2 of `docs/herolte-howto.md` uses the `ios-root` GitHub Actions workflow.
It has three traps that cost time:

- It refuses to run unless the repository is **private** (`if:
  github.event.repository.private == true`), because its artifact is Apple's
  userland.
- On the **GitHub Free** plan, private repositories bill macOS runner minutes
  at 10× the Linux rate, and the workflow stages a 20 GiB image.
- `workflow_dispatch` only shows the **Run workflow** button on the
  repository's **default branch**. The `herolte` port lives on a branch while
  the fork's default is `main`, so the button is missing. Either set the
  default branch to `herolte` (Settings → General → Default branch) or push
  anything under `gpu/` to trigger the `mesa-ios` workflow.

Building locally on Linux avoids all three, and it is the only way to see the
intermediate output when something goes wrong. The same applies to the
`mesa-ios` artifact: it is produced by CI, but it is a small, public artifact
and can be downloaded from any run of the workflow.

### Where each piece comes from

| Piece | Source | Published? |
| --- | --- | --- |
| `kernel.development.herolte` | `xnu` workflow, `xnu-kernel-macos-15-intel` artifact | artifact |
| `xnu_boot.Image` | `shim/herolte/build.sh`, local aarch64 GCC | source in repo |
| `d22ap.adt` | your IPSW's `DeviceTree.d22ap.im4p` | **no**, gitignored |
| `herolte.adt`, `herolte-3g.adt` | `tools/mkadt_herolte.py`, `tools/herolte-adt-ram-banks.py` | generated |
| `mesa-ios` | `mesa-ios` workflow | public artifact |
| `root.img.gz.part*` | step 5 below | **no**, Apple's userland |
| `fw.bin`, `nvram.txt` | your phone's SYSTEM/VENDOR | **no**, per-device |
| `boot-stock.img` | your phone's BOOT | **no**, per-device |

| Need | Why |
| --- | --- |
| ~60 GiB free disk | 20 GiB `root.img`, its 5.9 GB gzip, the IPSW members |
| root (sudo) | the APFS-FUSE and HFS+ loop mounts |
| `apfs-fuse` with LZBITMAP | the packaged `apfs-fuse` (2020) cannot decode iOS 16 volumes (reads fail with `EIO`); build it in step 2 |
| `hfsprogs`, `rsync`, `gzip` | root image (Fedora calls it `hfsplus-tools`) |
| `android-tools` | TWRP |
| `gcc-aarch64-linux-gnu` | the loader |
| `libheif` + HEVC plugin | the stock wallpapers are HEIC |

Fedora (the distribution this page was tested on):

```sh
sudo dnf install hfsplus-tools android-tools gcc-aarch64-linux-gnu \
    libheif-tools cmake gcc-c++ fuse3-devel openssl-devel bzip2-devel zlib-devel \
    pkgconf-pkg-config rsync python3 curl git unzip
# RPM Fusion, for the HEVC decoder heif-convert needs:
sudo dnf install libheif-freeworld
# The Fedora apfs-fuse is from 2020 and cannot read iOS 16: build it in step 2.
```

The same packages on the other distributions:

| Need | Debian / Ubuntu | Arch | openSUSE |
| --- | --- | --- | --- |
| HFS+ tools | `hfsprogs` | `hfsprogs` (AUR) | **not packaged** |
| adb / fastboot | `adb fastboot` | `android-tools` | `android-tools` |
| aarch64 cross GCC | `gcc-aarch64-linux-gnu` | `aarch64-linux-gnu-gcc` | `cross-aarch64-gcc16` |
| HEIC tools | `libheif-examples` | `libheif` | **not packaged** |
| HEVC decoder | `libheif-plugin-libde265` | `libheif` pulls `libde265` | Packman: `libde265-0`, `libheif` |
| CMake / C++ | `cmake g++` | `cmake gcc` | `cmake gcc-c++` |
| fuse3 headers | `libfuse3-dev` | `fuse3` | `fuse3-devel` |
| OpenSSL headers | `libssl-dev` | `openssl` | `openssl-3-devel` |
| bzip2 headers | `libbz2-dev` | `bzip2` | `libbz2-devel` |
| zlib headers | `zlib1g-dev` | `zlib` | `zlib-devel` |
| pkg-config | `pkg-config` | `pkgconf` | `pkgconf` |
| rsync | `rsync` | `rsync` | `rsync` |
| GitHub CLI | `gh` | `github-cli` | `gh` |
| apfs-fuse | **not packaged** | AUR `apfs-fuse-git` | **not packaged** |

Debian / Ubuntu:

```sh
sudo apt update
sudo apt install hfsprogs adb fastboot gcc-aarch64-linux-gnu \
    libheif-examples libheif-plugin-libde265 cmake g++ libfuse3-dev \
    libssl-dev libbz2-dev zlib1g-dev pkg-config rsync python3 curl git unzip
# gh is in Debian 12+ / Ubuntu 23.04+; otherwise add GitHub's apt repo first:
sudo apt install gh
# apfs-fuse is not packaged: build it in step 2.
```

On Ubuntu 22.04 and older there is no `libheif-plugin-libde265`; `libheif1`
already uses `libde265-0`, so install `libde265-0` if `heif-convert` cannot
read a HEIC. `gh` is only in Ubuntu 23.04+ / Debian 12+; older releases need
GitHub's apt repository (`cli.github.com`).

Arch:

```sh
sudo pacman -S --needed android-tools aarch64-linux-gnu-gcc \
    libheif cmake gcc fuse3 openssl bzip2 zlib pkgconf rsync python curl git unzip github-cli
# hfsprogs and apfs-fuse are in the AUR:
yay -S hfsprogs apfs-fuse-git
```

openSUSE:

```sh
sudo zypper install android-tools cross-aarch64-gcc16 \
    libheif1 cmake gcc-c++ fuse3-devel openssl-3-devel \
    libbz2-devel zlib-devel pkgconf rsync python3 curl git unzip gh
# HEVC decode and heif-convert are patent-encumbered and not in OSS:
# add Packman for libde265-0/libheif, or skip the wallpaper with wallpaper.off.
# apfs-fuse and hfsprogs are not packaged: build apfs-fuse in step 2;
# for the HFS+ image use a Fedora/Debian container (mkfs.hfsplus, fsck.hfsplus).
```

Tumbleweed ships `cross-aarch64-gcc16`; Leap 15.6 has `cross-aarch64-gcc12`.
OSS's `hfsfuse` and `hfsutils` are read-only/classic-HFS and cannot create the
journaled HFSX image, so the HFS+ step really does need `hfsprogs` from a
container or a source build.

## 1. Kernel

Same as step 1 of `docs/herolte-howto.md`: push this branch to your fork, let
the **xnu** workflow run (macOS runner, free on public repositories), and
download the `xnu-kernel-macos-15-intel` artifact. It contains
`kernel.development.herolte`.

```sh
mkdir -p work/artifacts && cd work/artifacts
gh run download RUN_ID -R YOU/ios-a5xelte -n xnu-kernel-macos-15-intel
ls kernel.development.herolte    # Mach-O 64-bit arm64
```

## 2. Build `apfs-fuse` with LZBITMAP

```sh
git clone --depth 1 https://github.com/sgan81/apfs-fuse
cd apfs-fuse && mkdir build && cd build
# CMake 4 rejects the project's cmake_minimum_required, and GCC 15+ needs <cstdint>:
cmake .. -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
         -DCMAKE_CXX_FLAGS="-include cstdint"
make -j"$(nproc)"
```

Test it before trusting it:

```sh
./apfs-fuse /path/to/os.dmg /tmp/os && ls /tmp/os/sbin/launchd && fusermount3 -u /tmp/os
```

## 3. IPSW members and the Apple device tree

Download the iPhone X (iPhone10,3) iOS 16.7.16 (20H392) members — the same
ones the private workflow uses. The member names in the URL are in the IPSW's
`BuildManifest.plist`.

```sh
mkdir -p work/ipsw && cd work/ipsw
IPSW=https://updates.cdn-apple.com/2025FallFCS/fullrestores/122-77006/\
1158E502-D76D-4226-AA06-ED5E30CD1111/iPhone10,3,iPhone10,6_16.7.16_20H392_Restore.ipsw
RZ=(python3 ../../repo/tools/remotezip.py "$IPSW")
"${RZ[@]}" 087-86698-044.dmg os.dmg
"${RZ[@]}" 087-86593-047.dmg systemos.dmg
"${RZ[@]}" 087-86715-047.dmg appos.dmg
"${RZ[@]}" Firmware/all_flash/DeviceTree.d22ap.im4p devicetree.im4p
```

`remotezip.py` fetches only the requested member, so this is ~7 GB instead of
the whole ~5 GB restore (the OS members are stored uncompressed).

Extract `d22ap.adt` and put it where the tools expect it (gitignored):

```sh
python3 -m venv work/venv && work/venv/bin/pip install pyimg4
work/venv/bin/pyimg4 im4p extract devicetree.im4p -o d22ap.adt
mkdir -p repo/research/ipsw-x && cp d22ap.adt repo/research/ipsw-x/
```

## 4. Loader, device tree, payload

```sh
cd repo
(cd shim/herolte && CROSS=aarch64-linux-gnu- sh build.sh)   # out/xnu_boot.Image
python3 tools/mkadt_herolte.py ../work/herolte.adt --bank2 --bank2-mb 2048 --iphone8
python3 tools/herolte-adt-ram-banks.py ../work/herolte.adt ../work/herolte-3g.adt
```

`herolte-3g.adt` is the one to use: with patches 0326-0329 it adds the first
DRAM bank's unreserved pieces (about 1 GiB more RAM).

**The boot line is capped at 608 bytes (`mkpayload.py` truncates to 607).**
The line printed in `docs/herolte-howto.md` is 614 characters, so its last
option is silently cut. Drop the diagnostic `sweetsample=-` (13 characters):

```sh
CMDLINE="heroaudio=3 heroquantum=500 debug=0xc keepsyms=1 -noprogress rd=ufsroot0 \
ufsroot=USERDATA ufsrw=1 rootrw=1 cs_enforcement_disable=1 unentitled_ios_sim_launch=1 \
ignition_level=1 launchd_unsecure_cache=1 wdt=-1 -wdt_no_pmu wdt_test=no_user_checkin \
a5fb_keep_on=1 a5fb_noconsole=1 a5fb_perf=1 a5fb_hz=60 sweetfb_native=1 sweetfb_scale=1 \
sweetfb_lw=750 sweetfb_lh=1334 sweetfb_gpu=1 cpus=8 herogl=1 sweettop=1 \
vm_compression_limit=98304 vm_compressor=2 \
heronoexec=vmd,searchd,ReportCrash,aggregated,analyticsd,cloudd,homed,driverkitd \
glsb3=1 herogpu_mhz=650 herocpu_mhz=2288 herosb=1 herocap=coreduetd:20"

python3 tools/mkpayload.py ../work/artifacts/kernel.development.herolte \
    ../work/herolte-3g.adt ../work/payload-gpu.bin --cmdline "$CMDLINE"
```

Check what actually landed in the container (it must be under 607 bytes and
end with a complete option):

```sh
python3 - <<'PY'
b = open('../work/payload-gpu.bin','rb').read()
print(b[:8], len(b), b[0x48:0x48+608].split(b'\0',1)[0].decode()[-60:])
PY
```

`payload-gpu.bin` needs the GPU libraries in the drop zone (step 8). Without
them use the same command minus `sweetfb_gpu=1`/`herogl=1`/`glsb3=1` — the CPU
framebuffer still shows the lock screen.

## 5. Root image

The APFS-FUSE build (step 2) and `rsync -aH` do the work; the staging script
is the same one the workflow calls, now portable (it uses `stat -c` on Linux
and skips `rsync -X`, since the Linux HFS+ driver has no xattrs).

```sh
sudo APFS_FUSE=$PWD/work/apfs-fuse/build/apfs-fuse \
    repo/tools/herolte-linux-build-root.sh work/ipsw work 20H392
```

It creates the 20 GiB case-sensitive journaled HFSX volume, stages the OS,
SystemOS and AppOS cryptexes plus all system apps, applies
`tools/herolte-tune-ios-root.sh` for build `20H392`, converts the HEIC
wallpapers to padded PNG, checks the volume, then writes
`root.img.gz.part*` and `SHA256SUMS`.

What good output looks like: staging prints `system app: …` per app (175
apps), `HEROLTE root tuning complete for build 20H392`, and the wallpaper line
`wallpaper pictures made PNG: N, kept: M`. The image ends up with about 12 GB
used.

`fsck.hfsplus` quirk: the `-y` pass repairs the volume, then a second `-n`
pass still prints `Volume header needs minor repair` and exits 8. hfsprogs'
journal replay is incomplete on Linux; the volume mounts and boots anyway.
Do not take that message as a failed build. To verify independently:

```sh
sudo mount -t hfsplus -o loop,ro,force work/root.img /mnt/iosroot
ls -l /mnt/iosroot/sbin/launchd /mnt/iosroot/usr/lib/dyld \
      /mnt/iosroot/System/Library/CoreServices/SpringBoard.app/SpringBoard
ls /mnt/iosroot/Applications | wc -l
sudo umount /mnt/iosroot
```

## 6. BOOT image

In TWRP, pull the stock BOOT (keep it; it is the way back to Android) and pack
the loader plus the payload. The packer keeps Samsung's header, ramdisk and
DTBs and appends `SEANDROIDENFORCE`.

```sh
adb shell dd if=/dev/block/sda5 of=/tmp/boot-stock.img
adb pull /tmp/boot-stock.img work/boot-stock.img

python3 repo/tools/herolte-pack-boot.py pack work/boot-stock.img \
    repo/shim/herolte/out/xnu_boot.Image work/xnu-boot.img \
    --append work/payload-gpu.bin --partition-size 41943040
```

Verify that the payload sits at the loader's 4 KiB-aligned `_image_end`
(16 KiB here) and carries the whole boot line:

```sh
python3 - <<'PY'
b = open('work/xnu-boot.img','rb').read()
off = 0x800 + 16384                       # page + aligned loader
print(b[off:off+8])                       # b'SWEETXNU'
print(b[off+0x48:off+0x48+608].split(b'\0',1)[0].decode()[-60:])
PY
```

## 7. Flash (TWRP)

Unmount `/data` in TWRP first. Check the partition names on your phone
(`ls -l /dev/block/platform/155a0000.ufs/by-name/`); on the tested phone BOOT
is `sda5` and USERDATA `sda18` (25.1 GiB, so the 20 GiB image fits).

```sh
python3 repo/tools/herolte-flash-root.py adb \
    work/root.img.gz.part00 work/root.img.gz.part01 \
    work/root.img.gz.part02 work/root.img.gz.part03 \
    --state work/flash.state
```

20 GiB decompressed is four 1.9 GB parts here, not the three the howto
mentions; pass every part. The tool writes 64 MiB chunks, verifies each by
SHA-256 readback, and resumes from `--state` after an interruption. About
15-20 MiB/s on USB 2, so 20-30 minutes. Do not unplug; keep the battery above
about 30% and TWRP's screen on.

**TWRP's `dd` has `conv=fsync` compiled out** (`dd: conv option disabled`), so
`herolte-flash-root.py` and `herolte-drop.py` must run the `sync` separately.
The versions on this branch do; on an older checkout replace `conv=fsync` with
`; sync`.

Then BOOT, checked before rebooting:

```sh
adb push work/xnu-boot.img /tmp/boot.img
adb shell "dd if=/tmp/boot.img of=/dev/block/sda5 bs=1048576; sync"
S=$(stat -c %s work/xnu-boot.img)
adb shell "head -c $S /dev/block/sda5 | sha256sum"; sha256sum work/xnu-boot.img
adb reboot
```

## 8. Drop zone: GPU, audio, Wi-Fi

Same as step 5 of `docs/herolte-howto.md`, with one difference found on
`G930FXXU8EVG3`: the Wi-Fi blobs are **not** in the VENDOR partition. They are
in the SYSTEM partition's `/vendor/etc/wifi`, named differently:

```sh
adb shell "mkdir -p /mnt/sys && mount -t ext4 -o ro /dev/block/sda14 /mnt/sys"
adb pull /mnt/sys/vendor/etc/wifi/bcmdhd_sta.bin_c0  drop/wifi/fw.bin
adb pull /mnt/sys/vendor/etc/wifi/nvram_net.txt_c0   drop/wifi/nvram.txt
adb shell "umount /mnt/sys"
```

`fw.bin` is the BCM4359 firmware, `nvram.txt` the board parameters (it
contains the phone's MAC address, so never commit it). The kernel only reads
those two files; `bcmdhd_clm.blob` is not used by the current patches.

The rest of the package (from the `mesa-ios` artifact, `M/` below) and your
network go in `drop/` exactly as in the howto, then:

```sh
adb shell umount /data 2>/dev/null || true
python3 repo/tools/herolte-drop.py adb \
  autorun=M/hero-run test=M/eagl_ca_test gl.env=drop/gl.env test.env=drop/test.env \
  disabled.list=drop/disabled.list wallpaper.off=drop/wallpaper.off \
  gestures.off=drop/gestures.off wallpaper.png=drop/wallpaper.png \
  lib/libdrm.2.dylib=M/lib/libdrm.2.dylib lib/libOSMesa.8.dylib=M/lib/libOSMesa.8.dylib \
  lib/libheroeagl.dylib=M/lib/libhakiosgl.dylib lib/libherosb.dylib=M/lib/libherosb.dylib \
  lib/libheroapp.dylib=M/lib/libheroapp.dylib \
  audio/HakiosAudio=M/audio/HakiosAudio audio/Info.plist=M/audio/Info.plist \
  wifi/fw.bin=drop/wifi/fw.bin wifi/nvram.txt=drop/wifi/nvram.txt \
  wifi/network.txt=drop/wifi/network.txt
```

For the stock wallpaper, `heif-convert -q 100` the Clownfish
`Background.HEIC`, pad it with `tools/herolte-png-pad8.py`, and pass it as
`wallpaper.png`; the drop zone's picture overrides iOS's HEIC at runtime.

## 9. First boot and log

```sh
adb reboot
# Apple logo for several minutes, then the lock screen
# back in TWRP: Power + Volume Down, then Power + Volume Up + Home
python3 repo/tools/herolte-log-pull.py adb boot.txt
```

Wi-Fi joins `network.txt` about a minute after the home screen.

## Troubleshooting, in the order these actually happened

| Symptom | Cause | Fix |
| --- | --- | --- |
| **Run workflow** button missing for `xnu`/`mesa-ios` | `workflow_dispatch` only appears on the default branch | set `herolte` as the fork's default branch, or push under `gpu/` |
| `ios-root` workflow refuses to run | it exits on public repositories | build locally (this page) or use a private repo |
| staging: thousands of `Input/output error (5)` | the 2020 `apfs-fuse` package cannot decode LZBITMAP | build upstream `apfs-fuse` (step 2) |
| staging says `destination must be a mounted HFSX volume` | Linux `findmnt` reports `hfsplus`, macOS `hfs` | portable script accepts both |
| `rsync: extended attributes: Operation not supported` | Linux HFS+ driver has no xattrs | omit `rsync -X` on Linux |
| `refusing to overwrite …/root.img` | a previous build left a root-owned image | `sudo rm work/root.img`, rerun |
| `dd: conv option disabled` | TWRP's toybox `dd` | `dd …; sync` |
| flash tool says `/data is mounted` | TWRP mounted Data at boot | unmount it in TWRP's Mount menu, retry (the `--state` file resumes) |
| phone dies or USB stalls during the write | low battery, screen off | charge to ≥30% first; rerun the same command, it resumes from `--state` |
| boot line's last option missing in `payload.bin` | 614-char line, 607-byte field | drop `sweetsample=-`; `mkpayload.py` now warns |
| `Volume header needs minor repair` after `fsck -y` | hfsprogs journal replay | ignore; the volume mounts |
| `heif-convert: No decoding plugin for HEVC` | the distribution splits HEVC out | Fedora: `libheif-freeworld` (RPM Fusion); Debian/Ubuntu: `libheif-plugin-libde265`; Arch: `libde265`; openSUSE: Packman `libde265-0` |
| wallpaper stays HEIC / black wallpaper | old `heif-convert` call used a `.tmp` suffix | use the fixed `tools/herolte-wallpaper-png.sh` |
| Wi-Fi never joins | firmware path differs by build | use SYSTEM's `/vendor/etc/wifi` (step 8) |
| `d22ap.adt` missing | it is gitignored, not in the clone | extract it from the IPSW (step 3) |

Rough timings on USB 2 and one spinning disk: staging 15–25 min, gzip ~5 min,
flash 20–30 min, first boot **5–15+ min**: at 60 s `hero-run` starts the
LaunchServices database rebuild (`lsd` at 125–130 %, SpringBoard waits on it),
and that only finishes if the phone is left alone. Interrupting it (a reboot, a
long press) leaves `database2.done` unwritten and the rebuild restarts on the
next boot — this is why a first boot can look stuck at ~3 minutes. TWRP charges
slowly; a 34% battery was enough for the whole write, but start above 30% and
keep the screen on.

## What is not published

`root.img.gz.part*` contains Apple's iOS 16 userland, `fw.bin`/`nvram.txt` come
from your own phone: all three stay out of git (see `AGENTS.md`). The build
above reproduces the image from Apple's IPSW; `SHA256SUMS` lets you compare
builds.
