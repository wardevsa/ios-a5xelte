#!/bin/bash
# SPDX-License-Identifier: MIT
# build-gfx.sh SCION_CHECKOUT WORK OUT : the graphics userland of the S7's iOS 27.2.1 (24B156) root, laid out as the root has it:
#   usr/local/starbite/lib/{libOSMesa.8,libglapi.0,libdrm.2}.dylib  Mesa's Panfrost over HeroGPU (gpu/mesa/build-mesa.sh)
#   usr/local/starbite/lib/libsbgl.dylib   Scion's EAGL bridge with eagl-s7.py's edits, over gl_hero.c
#   usr/lib/sbca.dylib, s.dylib            Scion's CoreAnimation hook with the 24B156 table (s.dylib: the kernel's built-in name)
#   usr/lib/{sbmtlc,m,b}.dylib             Scion's wallpaper stand-in and brightness slider
# Our source and Scion's only; the iPhoneOS SDK is linked against, nothing of Apple's is copied.
set -euo pipefail
S=$(cd "$1" && pwd); W=$(mkdir -p "$2" && cd "$2" && pwd); O=$(mkdir -p "$3" && cd "$3" && pwd)
HERE=$(cd "$(dirname "$0")" && pwd); G=$HERE/..
L=/usr/local/starbite/lib; D=$O$L; BUILD=24B156
mkdir -p "$D" "$O/usr/lib" "$W/gen"
# Mesa first, for the one edit AIR=0 leaves out: the disk cache's name (build-mesa.sh takes a tree that is there)
mkdir -p "$W/mesa"
[ -d "$W/mesa/mesa" ] || git clone -q --depth 1 --branch mesa-25.0.7 https://gitlab.freedesktop.org/mesa/mesa.git "$W/mesa/mesa"
P=$W/mesa/mesa/src/gallium/drivers/panfrost
cp "$HERE/hero_build_id.h" "$P/"
python3 - "$P/pan_disk_cache.c" <<'PY'
import re, sys
t = open(sys.argv[1]).read()
if 'hero_build_id.h' not in t:
    assert 'build_id_find_nhdr_for_addr' in t
    t, n = re.subn(r'^#include "util/', '#include "hero_build_id.h"\n#include "util/', t, count=1, flags=re.M)
    assert n == 1
    open(sys.argv[1], 'w').write(t)
PY
AIR=0 bash "$G/mesa/build-mesa.sh" "$W/mesa" "$W/mesa-out"
cp "$W"/mesa-out/lib/{libOSMesa.8,libdrm.2}.dylib "$D/"
[ ! -f "$W/mesa-out/lib/libglapi.0.dylib" ] || cp "$W/mesa-out/lib/libglapi.0.dylib" "$D/"
for f in "$D"/*.dylib; do                       # absolute names: backboardd has no rpath for them
	install_name_tool -id "$L/$(basename "$f")" "$f"
	for d in $(otool -L "$f" | awk 'NR > 1 && $1 ~ /^@rpath\// { print $1 }'); do
		install_name_tool -change "$d" "$L/$(basename "$d")" "$f"
	done
done
M=$W/mesa/mesa; H=$S/tools/ios27/ca-gpu/hakios
CC="xcrun --sdk iphoneos clang -arch arm64 -miphoneos-version-min=16.0 -O2 -Wall"
nm -gU "$D/libOSMesa.8.dylib" | awk '$3 ~ /^_gl/ { print substr($3, 2) }' > "$W/gen/exported-gl.txt"
test "$(wc -l < "$W/gen/exported-gl.txt")" -gt 300
python3 "$HERE/eagl-s7.py" "$H" "$W/gen"
python3 "$H/mkeagl.py" "$H/eagl_slots.txt" "$M/src/mapi/glapi/registry/gl.xml" "$W/gen/exported-gl.txt" "$W/gen/eagl.c" > "$W/gen/eagl_gen.h"
$CC -Wno-frame-address -Wno-unused-but-set-variable -dynamiclib -install_name $L/libsbgl.dylib \
	-I"$W/gen" -I"$S/userland/src" -I"$G/hakios-gl/include" -I"$M/include" -framework CoreFoundation -framework IOKit -framework IOSurface -lobjc \
	"$D/libOSMesa.8.dylib" "$W/gen/eagl.c" "$G/hakios-gl/src/gl_hero.c" -o "$D/libsbgl.dylib"
$CC -Wno-unused-function -dynamiclib -install_name /usr/lib/sbca.dylib -lobjc -framework IOSurface -framework CoreFoundation \
	-DSBCA_QC_TABLE="\"sbca-qc/$BUILD.h\"" "$S/userland/src/sbca.c" -o "$O/usr/lib/sbca.dylib"
cp "$O/usr/lib/sbca.dylib" "$O/usr/lib/s.dylib"
# the wallpaper where the kernel's drop zone can put it (bsd/dev/herolte_drop.c); Scion's checkout stays as it is
mkdir -p "$W/small/tools/ios27"
cp -R "$S"/tools/ios27/{metal,brightness,s9} "$W/small/tools/ios27/"
ln -sfn "$S/userland" "$W/small/userland"
python3 - "$W/small/tools/ios27/metal/sbwall.m" <<'PY'
import sys
p = sys.argv[1]; t = open(p).read(); a = '"/private/var/local/sbwallpaper.png"'
assert t.count(a) == 1
t = t.replace(a, '"/private/var/herolte/wallpaper.png"')
b = 'if (strcmp(getprogname(), "SpringBoard") != 0 || access(WALL_PNG, R_OK) != 0)\n\t\treturn;'
assert t.count(b) == 1
t = t.replace(b, 'if (strcmp(getprogname(), "SpringBoard") != 0)\n\t\treturn;\n\tif (access(WALL_PNG, R_OK) != 0) {\n\t\twall_say(@"no " WALL_PNG " to read");\n\t\treturn;\n\t}')
open(p, 'w').write(t)
PY
bash "$W/small/tools/ios27/s9/build-small-libs.sh" "$O"
# the same libraries for the drop zone, whose s.dylib takes the libsbgl beside it
X=/private/var/herolte/lib; mkdir -p "$O$X"
python3 - "$S/userland/src/sbca.c" "$W/gen/sbca-drop.c" "$X" <<'PY'
import sys
t = open(sys.argv[1]).read(); a = '#define SBGL "/usr/local/starbite/lib/libsbgl.dylib"'
assert t.count(a) == 1
open(sys.argv[2], 'w').write(t.replace(a, '#define SBGL "%s/libsbgl.dylib"' % sys.argv[3]))
PY
$CC -Wno-unused-function -dynamiclib -install_name /usr/lib/sbca.dylib -lobjc -framework IOSurface -framework CoreFoundation \
	-I"$S/userland/src" -DSBCA_QC_TABLE="\"sbca-qc/$BUILD.h\"" "$W/gen/sbca-drop.c" -o "$O$X/s.dylib"
cp "$O"/usr/lib/{m,b}.dylib "$D/libsbgl.dylib" "$O$X/"
codesign -f -s - "$O$X/s.dylib"
for f in "$D"/*.dylib "$O"/usr/lib/{sbca,s}.dylib "$O$X"/libsbgl.dylib; do codesign -f -s - "$f"; done
# every library a file needs is the system's or beside it; the user client is the S7's
for f in "$D"/*.dylib "$O"/usr/lib/*.dylib "$O$X"/*.dylib; do
	lipo -archs "$f" | grep -qx arm64
	for d in $(otool -L "$f" | awk 'NR > 1 { print $1 }'); do
		case $d in /System/*|/usr/lib/*) ;; $L/*) test -f "$O$d" ;; *) echo "$f needs $d" >&2; exit 1 ;; esac
	done
done
strings - "$D/libdrm.2.dylib" | grep -qx HeroGPU
strings - "$O$X/s.dylib" | grep -qx "$X/libsbgl.dylib"
strings - "$O$X/m.dylib" | grep -qx /private/var/herolte/wallpaper.png
nm -u "$D/libsbgl.dylib" | grep -q OSMesaSweetDirectSync
(cd "$O" && find . -type f ! -name SHA256SUMS | sort | xargs shasum -a 256 > SHA256SUMS && cat SHA256SUMS)
