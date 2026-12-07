#!/bin/bash
# HEROLTE: the stock wallpapers' pictures are HEIC (HEVC), and this phone has no HEVC decoder: ImageIO opens
# them and draws nothing (CollectionsPoster, boot-heic: 0 of 2500560 pixels). Each .HEIC under the root's
# /Library/Wallpaper is made PNG in place, keeping its name: the .ca packages name their assets by file name,
# and ImageIO knows a PNG by its first bytes. Run as root with the HFSX root mounted read-write, on macOS
# (sips) or Linux (heif-convert; on Fedora install libheif-freeworld for HEVC).
#
#   herolte-wallpaper-png.sh ROOT [OUT]
#
# With OUT, the converted pictures of the wallpapers this screen uses (375w-812h, given our screen class by
# herolte-tune-ios-root.sh) are also copied to OUT/walls/N with OUT/walls/list ("N /Library/Wallpaper/..."),
# for the drop zone: hero-run puts them over the HEIC files of a root made before this script.
set -euo pipefail
root=$1 out=${2:-}
[ -d "$root/Library/Wallpaper" ] || { echo "no $root/Library/Wallpaper"; exit 1; }
if [ -n "$out" ]; then
    mkdir -p "$out/walls"
    : > "$out/walls/list"
fi
made=0 kept=0 n=0
# macOS has sips; Linux has heif-convert (libheif, with libheif-freeworld for HEVC).
python=$(command -v python3 || echo /usr/bin/python3)
if [[ $(uname -s) == Darwin ]]; then
    heic2png() { /usr/bin/sips -s format png "$1" --out "$2"; }
else
    heic2png() { heif-convert -q 100 "$1" "$2.png" >/dev/null && mv -f "$2.png" "$2"; }
fi
while IFS= read -r -d '' heic; do
    tmp="$heic.png.tmp"
    # (2026-11-14) widths padded to a multiple of 8 pixels: CoreAnimation reads image rows rounded to 32 bytes, and a
    # 1105-pixel picture with tight rows took backboardd down reading past its end (boot-walls)
    if heic2png "$heic" "$tmp" >/dev/null 2>&1 && [ -s "$tmp" ] &&
       "$python" "$(dirname "$0")/herolte-png-pad8.py" --file "$tmp" "$tmp.8" >/dev/null && [ -s "$tmp.8" ]; then
        rm -f "$tmp"
        mv -f "$tmp.8" "$heic"
        chmod 644 "$heic"
        made=$((made + 1))
        rel=${heic#"$root"}
        if [ -n "$out" ] && [[ "$rel" == *375w-812h* ]]; then
            n=$((n + 1))
            cp "$heic" "$out/walls/$n"
            echo "$n $rel" >> "$out/walls/list"
        fi
    else
        rm -f "$tmp" "$tmp.8"
        kept=$((kept + 1))
        echo "kept as HEIC: ${heic#"$root"}"
    fi
done < <(find "$root/Library/Wallpaper" -iname '*.heic' -print0)
echo "wallpaper pictures made PNG: $made, kept: $kept, for the drop zone: $n"
if [ -n "$out" ]; then
    du -sh "$out/walls"
fi
