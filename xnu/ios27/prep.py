#!/usr/bin/env python3
"""prep.py SCION S8PLUS S7PATCH: make Scion's checkout (7b94c047) build the Galaxy S7's (HEROLTE) iOS 27 kernel.

Order, as Cypsix/s8plus-ios' README gives it: Scion's xnu commit, Scion's shared drivers (profiles/ios-27.copy), the S8+'s
versions of those drivers over them, the S8+'s kernel patch; then ours. The build copies the shared drivers after the stage
scripts have run, so a file that a patch makes itself is taken out of the copy list: the patch's version is the one built.
"""
import pathlib, re, shutil, sys
scion, s8, ours = (pathlib.Path(a).resolve() for a in sys.argv[1:4])
patches = [s8 / 'ios27/kernel/s8plus-ios27.patch', ours]
touched = set()
for p in patches:
    touched |= set(re.findall(r'^\+\+\+ b/(.+?)\s*$', p.read_text(errors='surrogateescape'), re.M))
made = {}                               # the files a patch makes from nothing, with their text
for p in patches:
    for part in re.split(r'(?m)^diff --git ', p.read_text(errors='surrogateescape'))[1:]:
        m = re.search(r'(?m)^--- /dev/null\n\+\+\+ b/(.+?)\s*\n', part)
        if m:
            body = part[m.end():].split('\n')
            keep = [l[1:] for l in body if l.startswith('+')]
            made[m.group(1)] = '\n'.join(keep) + ('' if '\\ No newline at end of file' in body else '\n')
lst = scion / 'profiles/ios-27.copy'
over = s8 / 'ios27/kernel/drivers'
# Several of the S8+'s drivers are single files, as Scion had them before splitting each into these pieces. Beside the
# single file the pieces define the same functions twice, or do not compile against its older headers: they are left out.
split = re.compile(r'bsd/dev/hakios\.(dwc3_\w+|usb_\w+|exynos_camera_\w+|ssp_\w+|sensor_feed|shannon_\w+|cell_\w+|'
    r'brcmfmac_intx|bcm4361|lx_log)\.c')
pieces = []
out, seen, replaced, dropped = [], set(), 0, []
for line in lst.read_text().splitlines():
    if not line.strip() or line.startswith('#'):
        out.append(line); continue
    src, dst, *attr = line.split(None, 2)          # attr: the file's line for conf/files (tools/fork-conf-files.py)
    seen.add(dst)
    if attr and 'scion_generic_arm64' in attr[0] and split.fullmatch(dst):
        pieces.append(dst); continue
    if dst in made:                             # the copy is the patch's own text
        (scion / src).write_text(made[dst], errors='surrogateescape')
        listed = any(re.search(r'(?m)^\+' + re.escape(dst) + r'\s', p.read_text(errors='surrogateescape')) for p in patches)
        out.append(f'{src} {dst}' if listed else line)      # a patch's conf/files line and an attribute here would be two
        dropped.append(dst); continue
    if dst in touched:
        if attr:                                # still to be compiled: the patch's own copy goes through the list
            sys.exit(f'prep: {dst} is made by a patch and has a build line: handle it')
        dropped.append(dst); continue
    if (over / dst).is_file():
        shutil.copyfile(over / dst, scion / src); replaced += 1
    out.append(line)
extra = [f for f in over.rglob('*') if f.is_file() and str(f.relative_to(over)) not in seen]
for f in extra:                         # drivers only the S8+ has
    dst = str(f.relative_to(over))
    if dst in touched: continue
    (scion / 's8plus').mkdir(exist_ok=True)
    shutil.copyfile(f, scion / 's8plus' / f.name); out.append(f's8plus/{f.name} {dst}')
assert len(pieces) == 45, pieces
lst.write_text('\n'.join(out) + '\n')
stage = scion / 'xnu/stage/90_s7.sh'
stage.write_text('#!/bin/bash\nset -euo pipefail\n' + ''.join(
    f'git apply --ignore-whitespace --whitespace=nowarn "{p}"\n' for p in patches))
conf = scion / 'profiles/ios-27.conf'
t = conf.read_text()
t, a = re.subn(r'(?m)^(\tfork_stage\s+.*)$', r'\1 xnu/stage/90_s7.sh', t)
t, b = re.subn(r'(?m)^(\tmachine\s+)STARLTE$', r'\1HEROLTE', t)
assert (a, b) == (1, 1), (a, b)
conf.write_text(t)
print(f'prep: {replaced} drivers from the S8+, {len(extra)} only its own, {len(dropped)} as the patches have them: {" ".join(dropped)}')