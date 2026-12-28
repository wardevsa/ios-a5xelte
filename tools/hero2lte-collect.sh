#!/bin/sh
# Read-only inventory of a Galaxy S7 Edge in TWRP for the hero2lte branch.
# Never writes a partition. Optional BOOT_OUT=FILE pulls the stock BOOT for
# later repacking; that reads the partition and writes only FILE on the PC.
set -eu

: "${ADB:=adb}"
OUT=${1:-hero2lte-device.txt}
command -v "$ADB" >/dev/null 2>&1 || { echo "no adb: set ADB=/path/to/adb" >&2; exit 1; }

run() {
    label=$1
    shift
    printf '\n== %s ==\n' "$label"
    "$ADB" shell "$@" 2>&1 || true
}

{
    printf 'hero2lte inventory: %s\n' "$(date -u '+%Y-%m-%dT%H:%M:%SZ')"
    "$ADB" get-state
    run model 'getprop ro.product.model; getprop ro.product.device; getprop ro.bootloader'
    run cmdline 'cat /proc/cmdline'
    run by-name 'ls -l /dev/block/platform/*/by-name/ 2>/dev/null | head -60'
    run key-partitions 'for n in BOOT VENDOR USERDATA; do ls -l /dev/block/platform/*/by-name/$n 2>/dev/null || true; done'
    run sizes 'for p in /dev/block/platform/*/by-name/BOOT /dev/block/platform/*/by-name/VENDOR /dev/block/platform/*/by-name/USERDATA; do [ -e "$p" ] && echo "$p $(blockdev --getsize64 "$p" 2>/dev/null)"; done'
    run partitions 'grep -E "sda(5|16|18) " /proc/partitions 2>/dev/null || true'
    run uptime 'cat /proc/uptime'
} > "$OUT" 2>&1

if [ -n "${BOOT_OUT:-}" ]; then
    "$ADB" shell dd if=/dev/block/platform/155a0000.ufs/by-name/BOOT of=/tmp/hero2lte-boot.img
    "$ADB" pull /tmp/hero2lte-boot.img "$BOOT_OUT"
    "$ADB" shell rm -f /tmp/hero2lte-boot.img
    printf 'stock BOOT copied to %s\n' "$BOOT_OUT"
fi

printf 'wrote %s (no partitions were written)\n' "$OUT"
