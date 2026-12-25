#!/bin/bash
# SPDX-License-Identifier: MIT
# build-metal.sh SCION_CHECKOUT WORK OUT : Metal for the Galaxy S7's iOS 27.2.1 (Mali-T880, Midgard):
#   OUT/StarbiteMetal.bundle   Scion's frontend (tools/ios27/metal2), with no metal2vulkan and no PanVK (it has no Midgard), and
#                              libmali_metal.dylib: Scion's mali-metal with mali-metal-v5.patch, on Mesa 26.2.6's Panfrost
#                              libraries for arch 5 with mesa26-midgard-metal.patch, over the kernel's HeroGPU (gpu/mesa/herodrm.c)
#   OUT/mmtest                 mali-metal's test program: a clear and a triangle, compared with the picture a processor makes
#   OUT/mtl27test              the same through Metal.framework: the device, a clear, a surface, shaders of the system's own
# Our source, Scion's and Mesa's; the iPhoneOS SDK is linked against, nothing of Apple's is copied.
set -euo pipefail
S0=$(cd "$1" && pwd); W=$(mkdir -p "$2" && cd "$2" && pwd); OUT=$(mkdir -p "$3" && cd "$3" && pwd)
HERE=$(cd "$(dirname "$0")" && pwd); G=$HERE/..; S=$W/scion
: "${DEVELOPER_DIR:?}"; export DEVELOPER_DIR
CC="xcrun --sdk iphoneos clang -arch arm64 -miphoneos-version-min=16.0"
MS=$W/build/mesa; MB=$MS/build-vk26; mkdir -p "$MS" "$W/stage" "$W/sym"
# --- the sources, on a copy
rm -rf "$S"; mkdir -p "$S/tools/ios27" "$S/tools/mesa"
cp -R "$S0"/{mali-metal,native-metal} "$S/"
cp -R "$S0/tools/mesa/air" "$S/tools/mesa/"
mkdir -p "$S/drivers/gpu"; cp -R "$S0/drivers/gpu/mali" "$S/drivers/gpu/"   # (hakios.mali_va.h, the fake GPU's addresses)
cp -R "$S0"/tools/ios27/{metal,metal2,mesa-ios} "$S/tools/ios27/"
(cd "$S" && patch -s -p1 < "$HERE/mali-metal-v5.patch")
# what lists the programs, their environment and the shader cache: where the kernel's drop zone can write
grep -rlE '/var/local/(mtl2-|m2v-)' "$S/tools/ios27/metal2" "$S/tools/ios27/metal" "$S/native-metal" "$S/mali-metal/src" |
	xargs sed -i '' -E 's#(/private)?/var/local/(mtl2-|m2v-)#/private/var/herolte/\2#g'
# the driver switch builds its names from NMD_VAR (below: the first build looked for its list in /var/local and had no device); the log
# goes where the compositor may write; and the compositor has a device only while state/metal is there (sbca, below, reads the same)
python3 - "$S/tools/ios27/metal2/HotMetal2.mm" <<'PY'
import sys
p = sys.argv[1]; t = open(p).read()
a = '"/var/local/mtl2.log"'; assert t.count(a) >= 2
t = t.replace(a, '"/private/var/herolte/state/mtl2.log"')
b = '\treturn mtl2_clients_listed('; assert t.count(b) == 1
t = t.replace(b, '\tif (!strcmp(getprogname(), "backboardd") && access("/private/var/herolte/state/metal", F_OK) != 0)\n\t\treturn false;\n' + b)
open(p, 'w').write(t)
PY
# --- Mesa 26.2.6 as the host bench has it, for the phone
SHA=$(sed -n 's/^MESA_SHA256=\([0-9a-f]*\)$/\1/p' "$S/tools/ios27/metal/mk-panvk27.sh")
PATCHES=$(sed -n '/^PATCHES="/,/"$/p' "$S/tools/ios27/metal/mk-panvk27.sh" | sed -e 's/^PATCHES="//' -e 's/"$//' | tr '\n\t' '  ')
T=$MS/mesa-26.2.6.tar.xz; M=$MS/mesa-26.2.6
[ -f "$T" ] || curl -sL --fail -o "$T" https://archive.mesa3d.org/mesa-26.2.6.tar.xz
echo "$SHA  $T" | shasum -a 256 -c -
rm -rf "$M"; tar xJf "$T" -C "$MS"
for p in $PATCHES; do patch -s -p1 -d "$M" < "$S/tools/ios27/mesa-ios/$p.patch"; done
patch -s -p1 -d "$M" < "$HERE/mesa26-midgard-metal.patch"
rm -rf "$M/src/starbite-drm"; cp -R "$S/tools/ios27/mesa-ios/starbite-drm" "$M/src/starbite-drm"
SDK=$(xcrun --sdk iphoneos --show-sdk-path); BIN=$(dirname "$(xcrun --sdk iphoneos -f clang)")
cat > "$MS/ios.ini" <<EOF
[binaries]
c = ['$BIN/clang']
cpp = ['$BIN/clang++']
objc = ['$BIN/clang']
ar = '$BIN/ar'
strip = '$BIN/strip'
[built-in options]
c_args = ['-arch', 'arm64', '-isysroot', '$SDK', '-miphoneos-version-min=16.0', '-I$M/src/starbite-drm']
cpp_args = ['-arch', 'arm64', '-isysroot', '$SDK', '-miphoneos-version-min=16.0', '-I$M/src/starbite-drm']
c_link_args = ['-arch', 'arm64', '-isysroot', '$SDK', '-miphoneos-version-min=16.0']
cpp_link_args = ['-arch', 'arm64', '-isysroot', '$SDK', '-miphoneos-version-min=16.0']
[host_machine]
system = 'darwin'
subsystem = 'ios'
kernel = 'xnu'
cpu_family = 'aarch64'
cpu = 'arm64'
endian = 'little'
EOF
# Mesa's OpenCL tools make shaders of its own for Vulkan and GL drivers, neither built here: stand-ins that fail if anything calls them
mkdir -p "$W/none"; for t in mesa_clc vtn_bindgen2 panfrost_compile; do printf '#!/bin/sh\necho "$0: not here" >&2\nexit 1\n' > "$W/none/$t"; chmod +x "$W/none/$t"; done
export PATH=$W/none:$PATH
# softpipe is configured, never built: without a graphics driver Mesa makes NIR a stub (mali-metal/tools/mesa-host.sh)
meson setup "$MB" "$M" --cross-file "$MS/ios.ini" --buildtype=release -Db_ndebug=true --wrap-mode=nofallback -Dplatforms= \
	-Dgallium-drivers=softpipe -Dvulkan-drivers= -Dglx=disabled -Degl=disabled -Dgbm=disabled -Dopengl=true -Dgles1=disabled \
	-Dgles2=disabled -Dzstd=disabled -Dxmlconfig=disabled -Dexpat=disabled -Dvalgrind=disabled -Dlibunwind=disabled \
	-Dglvnd=disabled -Dvideo-codecs= -Dtools=panfrost -Dbuild-tests=false -Dllvm=disabled -Dshader-cache=disabled -Dlmsensors=disabled \
	-Dprecomp-compiler=system -Dmesa-clc=system
P=src/panfrost
LIBS="$P/lib/libpan-arch-v5.a $P/lib/libpan-arch-v6.a $P/lib/libpan-format-v5.a $P/lib/libpan-format-v6.a $P/lib/libpanfrost_lib.a
$P/compiler/bifrost/libpanfrost_bifrost.a $P/compiler/midgard/libpanfrost_midgard.a $P/compiler/libpanfrost_compiler.a
$P/compiler/bifrost/libpanfrost_bifrost_disasm.a $P/compiler/bifrost/valhall/libpanfrost_valhall_disasm.a
$P/compiler/midgard/libpanfrost_midgard_disasm.a $P/genxml/libpanfrost_decode.a $P/genxml/libpandecode-arch-v5.a
$P/genxml/libpandecode-arch-v6.a $P/model/libpanfrost_model_lib.a $P/shared/libpanfrost_shared.a src/compiler/nir/libnir.a
src/compiler/libcompiler.a src/util/libmesa_util.a src/util/blake3/libblake3.a src/c11/impl/libmesa_util_c11.a"
# shellcheck disable=SC2086
ninja -C "$MB" $LIBS
# --- mali-metal: Scion's own recipe, for arch 5 and our kernel client; its test shaders assembled beforehand (bc/)
python3 - "$S/tools/ios27/metal2/mk-mmtest.sh" "$G/mesa/herodrm.c" <<'PY'
import sys
p, shim = sys.argv[1:]; t = open(p).read()
def r(a, b):
    global t
    assert t.count(a) == 1, (t.count(a), a); t = t.replace(a, b)
r('-Wall -Werror -Wno-unused-function -DPAN_ARCH=6 ', '-Wall -Wno-unused-function -DPAN_ARCH=5 -DMM_HERODRM ')
r('src/panfrost/lib/libpan-arch-v6.a src/panfrost/lib/libpan-format-v6.a', 'src/panfrost/lib/libpan-arch-v5.a src/panfrost/lib/libpan-format-v5.a src/panfrost/lib/libpan-format-v6.a')
r('src/panfrost/genxml/libpandecode-arch-v6.a', 'src/panfrost/genxml/libpandecode-arch-v5.a src/panfrost/genxml/libpandecode-arch-v6.a')
r('for f in starbite_drm starbite_diag; do\n', 'for f in herodrm; do\n')
r('compile "$DRM/$f.c" "$O/$f.o" -O2 -g -Wall -I$DRM $MESA_CFLAGS', 'compile "%s" "$O/$f.o" -O2 -g -Wall -I$DRM $MESA_CFLAGS' % shim)
open(p, 'w').write(t)
PY
printf '#!/bin/sh\nexec cp "%s/bc/$(basename "$1" .ll).bc" "$3"\n' "$HERE" > "$W/llvm-as"; chmod +x "$W/llvm-as"
W=$W SB=$S LLVM_AS=$W/llvm-as TARGETS="mmtest dylib" sh "$S/tools/ios27/metal2/mk-mmtest.sh"
# --- the frontend, as mk-bundle27.sh makes it for a bundle with a native driver only
M2=$S/tools/ios27/metal2; B=$W/stage/StarbiteMetal.bundle; rm -rf "$B"; mkdir -p "$B"
for x in TurnShaders:sweet_turn_metallib YCbCrProbe:sweet_ycc_probe_metallib FetchProbe:sweet_fetch_probe_metallib; do
	n=${x%%:*}
	# (turned screens and two probes, none of which the S7 needs yet: empty where this Xcode has no Metal compiler, as the S8+'s build)
	if xcrun -sdk iphoneos metal -mios-version-min=16.0 -c "$M2/$n.metal" -o "$W/$n.air" && xcrun -sdk iphoneos metallib "$W/$n.air" -o "$W/$n.metallib"; then
		{ echo "static const unsigned char ${x##*:}[] = {"; xxd -i < "$W/$n.metallib"; echo "};"; } > "$M2/$n.inc"
	else
		echo "build-metal: no Metal compiler: $n is empty"; echo "static const unsigned char ${x##*:}[] = { 0 };" > "$M2/$n.inc"
	fi
done
(cd "$S" && python3 tools/ios27/metal/gen-native-dispatch.py "$M2/bridge/NativeMetalObjects.h" "$M2"
 python3 tools/ios27/metal/gen-no-bridge.py "$M2/bridge/NativeMetalObjects.h" "$W/no-bridge.c")
$CC -std=c11 -O2 -Wall -DNMD_VAR='"/private/var/herolte"' -DNMD_LIBRARY_NAME='"libmali_metal.dylib"' -I"$M2" -c "$M2/NativeMetalDispatch.c" -o "$W/nmd.o"
$CC -std=c11 -O2 -Wall -I"$M2/bridge" -c "$W/no-bridge.c" -o "$W/no-bridge.o"
$CC -x objective-c++ -std=c++17 -fobjc-arc -O2 -Wall -Wno-deprecated-declarations -Wno-unused-function -bundle -o "$B/StarbiteMetal" \
	"$M2/HotMetal2.mm" "$M2/NativeBridgeMetalFrontend.mm" -x none "$W/nmd.o" "$W/no-bridge.o" -Wl,-dead_strip -lc++ \
	-framework Foundation -framework Metal -framework IOSurface -framework IOKit -framework CoreFoundation
xcrun strip -x "$B/StarbiteMetal"
cp "$M2/Info.plist" "$B/"; cp "$W/stage/libmali_metal.dylib" "$B/"
# the test program: our kernel's GPU, and the bundle where the drop zone puts it
sed -i '' -e 's#"StarbiteMali"#"HeroGPU"#g' -e 's#"/System/Library/Extensions/StarbiteMetal.bundle/#"/private/var/herolte/StarbiteMetal.bundle/#' "$S/tools/ios27/metal/mtl27test.m"
grep -c 'herolte/StarbiteMetal.bundle/StarbiteMetal' "$S/tools/ios27/metal/mtl27test.m"
# an init sent through a cast objc_msgSend is no init to ARC: the object was released twice (signal 11 on the phone)
python3 - "$S/tools/ios27/metal/mtl27test.m" <<'PY'
import re, sys
p = sys.argv[1]; t = open(p).read()
t, n = re.subn(r'\(\(id \(\*\)\(id, SEL, mach_port_t\)\)objc_msgSend\)\(\[cls alloc\], sel_registerName\("initWithAcceleratorPort:"\),\s*accel\)',
               '[(NSObject *)[cls alloc] initWithAcceleratorPort:accel]', t); assert n == 1
i = t.index('\nint main('); t = t[:i] + '\n@interface NSObject (HeroInit)\n- (id)initWithAcceleratorPort:(mach_port_t)port;\n@end\n' + t[i:]
open(p, 'w').write(t)
PY
$CC -O2 -Wall -o "$W/stage/autorun" "$HERE/autorun.c"
$CC -O2 -Wall -c "$HERE/crash.c" -o "$W/crash.o"
$CC -fobjc-arc -O2 -Wall -Wno-deprecated-declarations -o "$W/stage/mtl27test" "$S/tools/ios27/metal/mtl27test.m" "$W/crash.o" -framework Foundation \
	-framework Metal -framework IOSurface -framework IOKit -framework CoreFoundation
# --- backboardd's hook (gpu/ios27/build-gfx.sh's s.dylib for the drop zone), which leaves CoreAnimation its Metal renderer while state/metal is there
python3 "$HERE/sbca-metal.py" "$S0/userland/src/sbca.c" "$W/sbca-metal.c"
$CC -O2 -Wall -Wno-unused-function -dynamiclib -install_name /usr/lib/sbca.dylib -lobjc -framework IOSurface -framework CoreFoundation \
	-I"$S0/userland/src" -DSBCA_QC_TABLE='"sbca-qc/24B156.h"' "$W/sbca-metal.c" -o "$W/stage/s.dylib"
codesign -f -s - "$W/stage/s.dylib"
codesign -f -s - "$B/libmali_metal.dylib" "$W/stage/mtl27test" "$W/stage/mmtest" "$W/stage/autorun"; codesign -f -s - "$B"
# --- what must be true of it
for f in "$B/StarbiteMetal" "$B/libmali_metal.dylib" "$W/stage/mmtest" "$W/stage/mtl27test"; do
	test "$(lipo -archs "$f")" = arm64
	otool -L "$f" | awk 'NR > 1 { print $1 }' | grep -vE '^(/System/|/usr/lib/|@loader_path/)' && { echo "$f needs more than the system" >&2; exit 1; } || true
done
strings - "$B/libmali_metal.dylib" | grep -x HeroGPU > /dev/null
for x in mtl2-clients mtl2-native mtl2-native-stay state/metal state/mtl2.log; do strings - "$B/StarbiteMetal" | grep -x "/private/var/herolte/$x" > /dev/null; done
strings - "$B/StarbiteMetal" | grep -E '^(/private)?/var/local/(mtl2|m2v)' && { echo "a list is still looked for in /var/local" >&2; exit 1; } || true
for x in state/metal lib/libsbgl.dylib; do strings - "$W/stage/s.dylib" | grep -x "/private/var/herolte/$x" > /dev/null; done
rm -rf "$OUT/StarbiteMetal.bundle"; cp -R "$B" "$OUT/"; cp "$W"/stage/{mmtest,mtl27test,autorun} "$OUT/"; mkdir -p "$OUT/lib"; cp "$W/stage/s.dylib" "$OUT/lib/"
(cd "$OUT" && find . -type f ! -name SHA256SUMS | sort | xargs shasum -a 256 > SHA256SUMS && cat SHA256SUMS)
