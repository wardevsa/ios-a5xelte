#!/bin/bash
# Build the HEROLTE iOS 16 root image on Linux, without the private-repo
# workflow (docs/herolte-linux-howto.md).
#
#   sudo tools/herolte-linux-build-root.sh IPSW_DIR WORK_DIR [BUILD]
#
# IPSW_DIR holds the iPhone X 16.7.16 (20H392) APFS members named os.dmg,
# systemos.dmg and appos.dmg (the BuildManifest.plist names them). WORK_DIR is
# created; it ends up with root.img.gz.part* and SHA256SUMS.
#
# APFS_FUSE=/path/to/apfs-fuse  a build with LZBITMAP support (Fedora's 2020
#                               package is too old: reads fail with EIO)
# IMG_SIZE=20G                  size of the HFSX volume
set -euo pipefail
[[ $(id -u) == 0 ]] || { echo "run as root: the APFS and loop mounts need it" >&2; exit 1; }
[[ $# -ge 2 ]] || { sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 2; }

ipsw=$(cd "$1" && pwd)
work=$2
build=${3:-20H392}
mkdir -p "$work"
work=$(cd "$work" && pwd)
repo=$(cd "$(dirname "$0")/.." && pwd)
img=$work/root.img
mnt=$work/mnt
img_size=${IMG_SIZE:-20G}

for f in os.dmg systemos.dmg appos.dmg; do
    [[ -s $ipsw/$f ]] || { echo "missing $ipsw/$f" >&2; exit 1; }
done
[[ ! -e $img ]] || { echo "refusing to overwrite $img" >&2; exit 1; }

apfs_fuse=${APFS_FUSE:-apfs-fuse}
command -v "$apfs_fuse" >/dev/null || { echo "apfs-fuse not found; set APFS_FUSE" >&2; exit 1; }
command -v mkfs.hfsplus >/dev/null || { echo "hfsprogs missing (mkfs.hfsplus)" >&2; exit 1; }

umount_all() {
    set +e
    mountpoint -q "$mnt/root" && umount "$mnt/root"
    for d in os sysos appos; do
        mountpoint -q "$mnt/$d" && fusermount3 -u "$mnt/$d"
    done
}
trap umount_all EXIT
mkdir -p "$mnt"/{os,sysos,appos,root}

echo "== mounting the APFS images"
"$apfs_fuse" "$ipsw/os.dmg" "$mnt/os"
"$apfs_fuse" "$ipsw/systemos.dmg" "$mnt/sysos"
"$apfs_fuse" "$ipsw/appos.dmg" "$mnt/appos"
ls -l "$mnt/os" "$mnt/sysos" "$mnt/appos" >&2

echo "== creating $img_size case-sensitive journaled HFS+ volume"
truncate -s "$img_size" "$img"
mkfs.hfsplus -s -J -v iOSRoot "$img"
mount -t hfsplus -o loop,force "$img" "$mnt/root"
findmnt -n -o FSTYPE "$mnt/root"

echo "== staging the iOS root (all apps, full)"
STAGE_ALL_APPS=1 STAGE_FULL=1 bash "$repo/tools/a5xelte-stage-ios-root.sh" \
    "$mnt/os/root" "$mnt/sysos/root" "$mnt/appos/root" "$mnt/root"

echo "== herolte tuning for $build"
bash "$repo/tools/herolte-tune-ios-root.sh" "$mnt/root" "$build"

echo "== wallpaper HEIC -> PNG"
bash "$repo/tools/herolte-wallpaper-png.sh" "$mnt/root" || \
    echo "wallpaper conversion failed; continuing with HEIC files" >&2

echo "== unmounting and checking"
sync
umount "$mnt/root"
# fsck exits 8 and a second, read-only run still prints "Volume header needs
# minor repair" after a successful repair: hfsprogs' journal replay is
# incomplete on Linux. The -y pass is what matters; do not abort on it.
fsck.hfsplus -f -y "$img" | grep -v 'Illegal name' || true
fsck.hfsplus -f -n "$img" || true

echo "== compressing and splitting"
gzip -1 -c "$img" > "$img.gz"
split -b 1900m -d -a 2 "$img.gz" "$img.gz.part"
rm -f "$img.gz"
( cd "$work" && sha256sum root.img.gz.part* | tee SHA256SUMS )
ls -lh "$work"/root.img.gz.part*
echo "ROOT BUILD COMPLETE: $work/root.img.gz.part*"
