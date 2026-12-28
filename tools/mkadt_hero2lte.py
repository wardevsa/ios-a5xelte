#!/usr/bin/env python3
"""Build the hero2lte (SM-G935F, Exynos 8890) ADT for this port.

Derived from mkadt_herolte.py. Addresses come from exynos8890.dtsi and the
flat S7's BOOT DTB; they are starting assumptions for the Edge and must be
checked against the G935F's own BOOT/probe (docs/hero2lte-bringup.md).
The kernel is still built with MACHINE_CONFIG=HEROLTE: its drivers match the
HEROLTE compatibility strings and look up /herolte-ufs by name, so those
internal identifiers are deliberately kept here. Device identity is added
through 'samsung,hero2lte' and 'hero2lte-entry'.
"""
import argparse
import os
from pathlib import Path

import adt
import mkadt

DRAM_BASE = 0x90000000      # isolated XNU window, free in the hero2lte DTB
DRAM_SIZE = 0x20000000      # 512 MiB, ends below TIMA at 0xb1000000
# --bank2: the second DRAM bank (DTB memory@880000000), 2 GiB with no
# reserved-memory node in it; needs the bank-aware shim/hero2lte loader.
BANK2_BASE, BANK2_SIZE = 0x880000000, 0x80000000
SOC_BASE = 0x10000000       # arm-io ranges base; child regs are relative
FB_BASE, FB_WIDTH, FB_HEIGHT = 0xe2a00000, 1440, 2560


def set_prop(node, name, value):
    for i, (key, flags, _) in enumerate(node.props):
        if key == name:
            node.props[i] = (key, flags, value)
            return
    node.props.append((name, 0, value))


def add_haptics(root):
    """/product/haptics as the iPhone X's DeviceTree.d22ap has it (16.7.16): with
    closed-loop, MobileGestalt's DeviceSupportsClosedLoopHaptics, Darwin plays its
    vibrations and feedbacks as waveforms on the audio plug-in's "Actuator"
    (gpu/hakios-audio), whose samples go to the motor (/dev/hakios-haptic).
    Without it Darwin looks for an IOKit vibrator the iPhone X has not and stays
    still. Idempotent."""
    product = child(root, 'product')
    if any(c.prop('name') == mkadt.cstr('haptics') for c in product.children):
        return
    def phandles(n):
        yield int.from_bytes(n.prop('AAPL,phandle') or b'\0\0\0\0', 'little')
        for c in n.children:
            yield from phandles(c)
    handle = max(phandles(root)) + 1
    product.children.append(mkadt.node('haptics', [
        ('AAPL,phandle', mkadt.u32(handle)),
        ('closed-loop', mkadt.u32(1)),
        ('supports-3rd-party-haptics', mkadt.u32(1)),
    ]))


def add_bluetooth_isp(root):
    """From the Note FE port (its mkadt_gracerlte.py, 0435/0458): the iPhone X's Bluetooth node
    (D22AP /arm-io/uart1/bluetooth's properties, bluetooth,n88), directly under /arm-io so the platform
    expert makes it a nub (bluetoothd: "no bluetooth service in device tree" without it; boot-0344bt:
    bluetoothd exited 0 again and again), and the S9 ports' camera node /arm-io/isp, where MobileGestalt
    looks for cameras (no compatible, no device_type: no driver matches it). Idempotent."""
    arm_io = child(root, 'arm-io')
    names = {c.prop('name') for c in arm_io.children}
    if mkadt.cstr('bluetooth') not in names:
        arm_io.children.append(mkadt.node('bluetooth', [
            ('device_type', mkadt.cstr('bluetooth')),
            ('compatible', mkadt.cstr('bluetooth,n88')),
            ('transport-speed', mkadt.u32(3000000)),
            ('transport-encoding', mkadt.u32(3)),
            ('vendor-id', mkadt.u32(0x05ac)),
            ('product-id', mkadt.u32(0x12a0)),
            ('coex', mkadt.u32(2)),
            ('local-mac-address', bytes((0x02, 0x48, 0x45, 0x52, 0x4f, 0x02))),
        ]))
    if mkadt.cstr('isp') not in names:
        arm_io.children.append(mkadt.node('isp', [
            ('camera-rear', mkadt.u32(1)),
            ('camera-front', mkadt.u32(1)),
        ]))


def child(node, name):
    for candidate in node.children:
        if candidate.prop('name') == mkadt.cstr(name):
            return candidate
    raise ValueError(f'missing donor ADT node {name}')


def build(canvas=(FB_WIDTH, FB_HEIGHT), dram=(DRAM_BASE, DRAM_SIZE), scale=3, ios26=False, donor=None):
    # xnu-12377 (iOS 26) wants 4 x SHA-512 of seed from the bootloader: 256 bytes ("Expected 256 seed bytes from
    # bootloader, but got 64", Bergamota's first iOS 26 boot); xnu-11215 takes 64.
    root = mkadt.build(seed=os.urandom(256 if ios26 else 64), qemu=True, donor=donor)
    if scale == 2:
        # --scale2 (as syncmodz/ios-s9): a whole iPhone XR screen, 414x896
        # points at @2x (828x1792), 2.5x fewer pixels than the panel for
        # CoreAnimation's CPU renderer. UIKit picks the status bar layout by
        # native pixel width and notch, and the notch comes from points,
        # scale and artwork-device-subtype; any other @2x size gets the red
        # rdar:45025538 bar. The kernel scales it to the panel
        # (sweetfb_scale=1 sweetfb_lw=828 sweetfb_lh=1792 sweetfb_gpu=1).
        set_prop(child(root, 'chosen'), 'display-scale', mkadt.u32(2))
        product = child(root, 'product')
        set_prop(product, 'artwork-device-subtype', mkadt.u32(1792))
        set_prop(product, 'artwork-scale-factor', mkadt.u32(2))
        canvas = (828, 1792)
    if scale == 8:
        # --iphone8: 375x667 points at @2x, the panel's 16:9, 72% fewer pixels. With a home button (below) UIKit has a
        # status bar for it; type 2 gets the red rdar:45025538 one. Boot args: sweetfb_scale=1 sweetfb_lw=750
        # sweetfb_lh=1334 sweetfb_gpu=1.
        set_prop(child(root, 'chosen'), 'display-scale', mkadt.u32(2))
        product = child(root, 'product')
        set_prop(product, 'artwork-device-subtype', mkadt.u32(1334))
        set_prop(product, 'artwork-scale-factor', mkadt.u32(2))
        set_prop(child(root, 'buttons'), 'home-button-type', mkadt.u32(1))
        canvas = (750, 1334)
    if canvas == (1242, 2208):
        # --canvas 1242x2208: an iPhone 8 Plus screen, 414x736 points at @3x,
        # the panel's 16:9 with no bars. The kernel scales it to the panel
        # (sweetfb_scale=1 sweetfb_lw=1242 sweetfb_lh=2208 sweetfb_gpu=1).
        product = child(root, 'product')
        set_prop(product, 'artwork-device-subtype', mkadt.u32(2208))
        set_prop(product, 'artwork-scale-factor', mkadt.u32(3))
    # The userland is the iPhone X IPSW (iPhone10,3 / D22AP), like the donor:
    # compatible[0] is hw.model/hw.target, model is hw.machine. The donor's
    # /buttons stays (home-button-type 2: gesture navigation, no Home key).
    # 'samsung,a5xelte' keeps the shared SweetPlatformExpert IONameMatch;
    # 'samsung,hero2lte' identifies the Edge to anything that reads compatible.
    # --ios26: iOS 26 dropped the iPhone X and XR; the userland is the iPhone 11's (iPhone12,1 / N104AP, A13, 23G90),
    # as Bergamota's iOS 26 port. Same 828x1792 @2x screen class as the XR (use with --scale2); /product comes from
    # DeviceTree.n104ap (--donor).
    board, machine, target = ('N104AP', 'iPhone12,1', 'N104') if ios26 else ('D22AP', 'iPhone10,3', 'D22')
    set_prop(root, 'compatible', mkadt.cstr(board) + mkadt.cstr(machine) +
             mkadt.cstr('samsung,a5xelte') + mkadt.cstr('samsung,hero2lte') +
             mkadt.cstr('samsung,exynos8890') + mkadt.cstr('AppleARM'))
    set_prop(root, 'model', mkadt.cstr(machine))
    set_prop(root, 'target-type', mkadt.cstr(target))
    set_prop(root, 'target-sub-type', mkadt.cstr(board))
    chosen = child(root, 'chosen')
    if ios26:
        set_prop(chosen, 'chip-id', mkadt.u32(0x8030))      # A13
        # xnu-12377 asserts _unsafe_kernel_text_initialized unless iBoot says whether it will lock kernel text
        # (machine_routines.c); 1 = read-only text, the 11215 default (Bergamota's first iOS 26 boot).
        set_prop(chosen, 'kernel-ctrr-to-be-enabled', mkadt.u32(1))
    set_prop(chosen, 'dram-base', mkadt.u64(dram[0]))
    set_prop(chosen, 'dram-size', mkadt.u64(dram[1]))
    set_prop(chosen, 'firmware-version', mkadt.cstr('hero2lte-entry'))
    set_prop(chosen, 'system-firmware-version', mkadt.cstr('hero2lte-entry'))
    # MobileGestalt derives the UDID from these; without them it waits for a
    # Bluetooth/Wi-Fi driver forever, and LaunchServices never finishes seeding
    # the app database (SpringBoard stays on the boot logo). Synthetic,
    # locally administered addresses, not the phone's.
    for name, last in (('wifi0', 1), ('bluetooth0', 2), ('ethernet0', 3)):
        set_prop(chosen, f'mac-address-{name}', bytes((0x02, 0x48, 0x45, 0x52, 0x4f, last)))
    # An sRGB screen, not the iPhone X's P3: with "P3" WebKit and PosterBoard draw
    # into 10-bit 'w30r'/'b3a8' surfaces, which CoreAnimation over our OpenGL ES
    # never shows (Safari's pages and the stock wallpapers black, boot-0317).
    set_prop(child(root, 'product'), 'artwork-display-gamut', mkadt.cstr('sRGB'))
    add_haptics(root)
    add_bluetooth_isp(root)
    cpus = child(root, 'cpus')
    cpu0 = child(cpus, 'cpu0')
    # S-Boot starts on the Cortex-A53 "Apollo" cluster: MPIDR 0x100..0x103
    # (logical 0..3); the Mongoose cluster, MPIDR 0..3, is logical 4..7.
    # One XNU cluster (homogeneous SMP); separate L2 ids. cpus=4 keeps the
    # A53s only.
    set_prop(cpu0, 'compatible', mkadt.cstr('arm,cortex-a53') + mkadt.cstr('ARM,v8'))
    set_prop(cpu0, 'reg', mkadt.u32(0x100))
    set_prop(cpu0, 'timebase-frequency', mkadt.u32(26000000))
    for logical in range(1, 8):
        mongoose = logical >= 4
        core = logical - 4 if mongoose else logical
        cpus.children.append(mkadt.node(f'cpu{logical}', [
            ('device_type', mkadt.cstr('cpu')),
            # SweetCPU matches IONameMatch 'arm,cortex-a53' (KernelConfigTables).
            ('compatible', (mkadt.cstr('samsung,mongoose') if mongoose else b'') +
                           mkadt.cstr('arm,cortex-a53') + mkadt.cstr('ARM,v8')),
            ('reg', mkadt.u32(core if mongoose else 0x100 | core)),
            ('cpu-id', mkadt.u32(logical)),
            ('cluster-id', mkadt.u32(0)),
            ('cluster-type', mkadt.u32(0)),
            ('die-cluster-id', mkadt.u32(0)),
            ('cluster-core-id', mkadt.u32(logical)),
            ('l2-cache-id', mkadt.u32(1 if mongoose else 0)),
            ('l3-cache-id', mkadt.u32(0)),
            ('state', mkadt.cstr('stopped')),
            ('timebase-frequency', mkadt.u32(26000000)),
            ('clock-frequency', mkadt.u32(2600000000 if mongoose else 1586000000)),
            ('bus-frequency', mkadt.u32(100000000)),
            ('memory-frequency', mkadt.u32(1794000000)),
            ('peripheral-frequency', mkadt.u32(26000000)),
            ('fixed-frequency', mkadt.u32(26000000)),
        ]))
    arm_io = child(root, 'arm-io')
    set_prop(arm_io, 'device_type', mkadt.cstr('hero2lte-io'))
    set_prop(arm_io, 'compatible', mkadt.cstr('samsung,exynos8890-io') +
             mkadt.cstr('arm-io'))
    set_prop(arm_io, 'ranges', mkadt.u64(0, SOC_BASE, 0xf0000000))
    arm_io.children = [n for n in arm_io.children if n.prop('name') == mkadt.cstr('wdt')]
    # GIC-400: distributor 0x11001000, CPU interface 0x11002000.
    arm_io.children.append(mkadt.node('gic', [
        ('compatible', mkadt.cstr('arm,cortex-a15-gic')),
        ('interrupt-controller', mkadt.cstr('master')),
        ('virtual-timer-intid', mkadt.u32(27)),
        ('reg', mkadt.u64(0x11001000 - SOC_BASE, 0x1000, 0x11002000 - SOC_BASE, 0x1000)),
    ]))
    arm_io.children.append(mkadt.node('disp0', [
        ('device_type', mkadt.cstr('display-subsystem')),
        # AppleCLCD (SweetFramebuffer.cpp) matches 'samsung,a5xelte-display'
        # in KernelConfigTables.cpp; without it SpringBoard sees no main display.
        ('compatible', mkadt.cstr('samsung,a5xelte-display') +
         mkadt.cstr('samsung,hero2lte-display')),
        # MobileGestalt's main-screen size: backboardd sizes its surfaces
        # from it, not from the framebuffer's GetDisplaySize. With
        # sweetfb_scale=1 it must be the scaled 960x1706 (--canvas).
        ('canvas-width', mkadt.u32(canvas[0])),
        ('canvas-height', mkadt.u32(canvas[1])),
    ]))
    # launchd starts com.apple.wifid only if the device tree has a node named
    # "wlan" (its _LimitLoadToDeviceTree); without wifid there is no Wi-Fi in
    # Settings or the status bar. As apollo's mkadt.py (its boot 53).
    arm_io.children.append(mkadt.node('wlan', [
        ('device_type', mkadt.cstr('wlan')),
        ('compatible', mkadt.cstr('hero2lte,bcm4359')),
    ]))
    root.children = [n for n in root.children if n.prop('name') not in
                     (mkadt.cstr('sweet-fbcon'), mkadt.cstr('sweet-ufs'))]
    # Exynos 8890 UFSHCI (exynos8890.dtsi ufs@0x155A0000): standard HCI at
    # +0, vendor HCI +0x100, UNIPRO +0x1000, UFS protector +0x2000. Absolute
    # address. The node name must stay /herolte-ufs: bsd/dev/herolte_ufs.c
    # (built as MACHINE_CONFIG=HEROLTE) looks it up by that exact name.
    root.children.append(mkadt.node('herolte-ufs', [
        ('reg', mkadt.u64(0x155A0000, 0x3000)),
    ]))
    # pe_serial.c looks this node up by name for the kprintf console.
    root.children.append(mkadt.node('a5xelte-fbcon', [
        ('reg', mkadt.u64(FB_BASE, FB_WIDTH * FB_HEIGHT * 4)),
        ('width', mkadt.u32(FB_WIDTH)),
        ('height', mkadt.u32(FB_HEIGHT)),
        ('stride', mkadt.u32(FB_WIDTH * 4)),
    ]))
    return root


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--canvas', default=f'{FB_WIDTH}x{FB_HEIGHT}',
                        help='presented display WxH (960x1706 with sweetfb_scale=1)')
    parser.add_argument('--bank2', action='store_true',
                        help='XNU RAM = the second bank instead of the 512 MiB window')
    parser.add_argument('--bank2-mb', type=int, default=BANK2_SIZE >> 20,
                        help='MiB of the second bank to use; 1536 boots (with boot-arg '
                             'vm_compression_limit=98304), 2048 panics in write_pte_fast')
    parser.add_argument('--scale2', action='store_true',
                        help='iPhone XR screen, 828x1792 @2x (needs research/ipsw-x/d22ap.adt)')
    parser.add_argument('--iphone8', action='store_true',
                        help='iPhone 8 screen, 750x1334 @2x, with a home button')
    parser.add_argument('--ios26', action='store_true',
                        help='xnu-12377 / iOS 26: iPhone 11 identity (N104AP), 256-byte seed, kernel-ctrr-to-be-enabled')
    parser.add_argument('--donor', type=Path,
                        help='real device tree for /product (DeviceTree.d22ap payload; DeviceTree.n104ap for --ios26)')
    args = parser.parse_args()
    canvas = tuple(int(v) for v in args.canvas.lower().split('x'))
    dram = (BANK2_BASE, min(args.bank2_mb << 20, BANK2_SIZE)) if args.bank2 else (DRAM_BASE, DRAM_SIZE)
    blob = adt.serialize(build(canvas, dram, 8 if args.iphone8 else 2 if args.scale2 else 3,
                               ios26=args.ios26, donor=str(args.donor) if args.donor else None))
    args.output.write_bytes(blob)
    print(f'{args.output}: {len(blob)} bytes')
