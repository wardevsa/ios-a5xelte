#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""eagl-s7.py SCION_HAKIOS_DIR OUT_DIR : Scion's eagl.c (tools/ios27/ca-gpu/hakios, HakiOS's, MIT) for the Mali-T880.

The T880 is not coherent with the CPU's caches, and the S7's display driver reads the surface with the CPU. So, as in
gpu/hakios-gl/src/eagl.c (the iOS 16-26 one):
  - what the GPU has drawn into a surface is waited for and taken out of the caches when the frame ends;
  - a surface another process draws into with the CPU is cleaned once a frame before the GPU reads it.
Both are hakios_gl_surface_written() (gl_hero.c). Every edit must match exactly once.
"""
import pathlib
import sys

src, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)


def edit(name, pairs, dst=None):
    t = (src / name).read_text()
    for old, new in pairs:
        assert t.count(old) == 1, (name, t.count(old), old[:70])
        t = t.replace(old, new)
    (out / (dst or name)).write_text(t)


edit('eagl.c', [
    ('#include "../../../../userland/src/scion_bootline.h"\n', '#include "scion_bootline.h"\n'),
    ('\tbool wrapped;                   /* the surface is memory of somebody\'s with a surface made around it */\n',
     '\tbool wrapped;                   /* the surface is memory of somebody\'s with a surface made around it */\n'
     '\tbool written;                   /* (S7) the GPU has copied into the surface: hakios_gl_surface_written() due */\n'
     '\tunsigned cleaned;               /* (S7) the frame its caches were last cleaned for the GPU, plus one */\n'),
    ('\t\t\ttarget_to_surface(e, &e->images[i]);    /* (the GPU\'s copy: before what follows sends it out) */\n',
     '\t\t\ttarget_to_surface(e, &e->images[i]);    /* (the GPU\'s copy: before what follows sends it out) */\n'
     '\t\t\te->images[i].written = true;\n'),
    ('\twaited = now_us();\n\tfor (unsigned i = 0; i < e->image_count; i++) {\n'
     '\t\tif (e->images[i].target && e->images[i].drawn) {\n\t\t\tcopied += !e->images[i].shared;\n',
     '\twaited = now_us();\n\tfor (unsigned i = 0; i < e->image_count; i++) {\n'
     '\t\t/* (S7) what the GPU wrote: finished, and out of the CPU\'s caches, for the display */\n'
     '\t\tif (e->images[i].target && ((e->images[i].mirror != 0 && e->images[i].written) ||\n'
     '\t\t    (e->images[i].drawn && e->images[i].shared))) {\n'
     '\t\t\te->images[i].written = false;\n'
     '\t\t\thakios_gl_surface_written(e->gl, IOSurfaceGetID(e->images[i].surface));\n\t\t}\n\t}\n'
     '\tfor (unsigned i = 0; i < e->image_count; i++) {\n'
     '\t\tif (e->images[i].target && e->images[i].drawn) {\n\t\t\tcopied += !e->images[i].shared;\n'),
    ('static void\nmy_glBindTexture(void *context, GLenum target, GLuint texture)\n',
     '/* (S7) A picture that is its surface\'s own memory, drawn into by another process with the CPU: its caches are cleaned\n'
     ' * the first time it is drawn with in each frame (iOS 26 leaves the seed at 0, so the seed says nothing). */\n'
     'static void\nshared_picture_fresh(struct eagl *e, struct image *image)\n{\n'
     '\tif (image->cleaned != e->frames + 1) {\n'
     '\t\thakios_gl_surface_written(e->gl, IOSurfaceGetID(image->surface));\n'
     '\t\timage->cleaned = e->frames + 1;\n\t}\n}\n\n'
     'static void\nmy_glBindTexture(void *context, GLenum target, GLuint texture)\n'),
    ('\tif (texture != 0 && e->image_count != 0 && (image = image_of(e, texture)) != NULL && !image->shared &&\n',
     '\tif (texture != 0 && e->image_count != 0 && (image = image_of(e, texture)) != NULL && image->shared && !image->target) {\n'
     '\t\tshared_picture_fresh(e, image);\n\t}\n'
     '\tif (texture != 0 && e->image_count != 0 && (image = image_of(e, texture)) != NULL && !image->shared &&\n'),
])
# CoreAnimation has fragment shaders that end in "gl_FragData[0] = s0;" with no s0: the picture as it is (seen on iOS 26 and 27)
edit_s0 = [
    ('\tif (fragment) {\n\t\tfetch = strstr(text, "gl_LastFragData") != NULL;\n',
     '\t/* (S7) "= s0;" with no s0: what was read already (t0), or texture 0 where texcoord0_0 says */\n'
     '\tif (fragment && declared == NULL && strstr(text, "= s0;") != NULL && strstr(text, "vec4 s0") == NULL &&\n'
     '\t    strstr(text, "texcoord0_0") != NULL && (declared = malloc(strlen(text) + 160)) != NULL) {\n'
     '\t\tsnprintf(declared, strlen(text) + 160, "%s%s%s", strstr(text, "vec4 t0 =") != NULL ? "#define s0 t0\\n" :\n'
     '\t\t    "#define s0 texture(texture0, texcoord0_0)\\n", strstr(text, "sampler2D texture0") != NULL ||\n'
     '\t\t    strstr(text, "vec4 t0 =") != NULL ? "" : "uniform lowp sampler2D texture0;\\n", text);\n'
     '\t\tparts[3] = declared;\n\t}\n'
     '\tif (fragment) {\n\t\tfetch = strstr(text, "gl_LastFragData") != NULL;\n'),
]
t = (out / 'eagl.c').read_text()
for old, new in edit_s0:
    assert t.count(old) == 1, ('s0', t.count(old))
    t = t.replace(old, new)
(out / 'eagl.c').write_text(t)
edit('hakios.gl.h', [
    ('int hakios_gl_surface_texture(struct hakios_gl *gl, uint32_t surface);\n',
     'int hakios_gl_surface_texture(struct hakios_gl *gl, uint32_t surface);\n\n'
     '/* (S7) The GPU has drawn into that surface\'s memory: wait for it, and make it visible to the CPU and the display. */\n'
     'void hakios_gl_surface_written(struct hakios_gl *gl, uint32_t surface);\n'),
])
print('eagl-s7: done')
