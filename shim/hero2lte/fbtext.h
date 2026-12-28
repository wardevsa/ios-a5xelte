/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
#include <stdint.h>

/* S7 Edge scanout buffer. The flat S7 leaves DECON_F scanning out
 * 0xe2a00000 (1440x2560 XRGB8888, stride 5760); assume the Edge does the
 * same until the stage-0 probe on the real SM-G935F says otherwise. Override
 * with CFLAGS_EXTRA='-DHERO_FB_BASE=0x...' if it differs. HERO_DECON_F is
 * the DECON_F register block used to re-arm scanout. */
#ifndef HERO_FB_BASE
#define HERO_FB_BASE 0xe2a00000UL
#endif
#ifndef HERO_FB_WIDTH
#define HERO_FB_WIDTH 1440U
#endif
#ifndef HERO_FB_HEIGHT
#define HERO_FB_HEIGHT 2560U
#endif
#ifndef HERO_DECON_F
#define HERO_DECON_F 0x13960000UL
#endif

/* Let CPU writes reach the panel (DECON_F HW trigger), returns old value. */
uint32_t hero_fb_enable(void);
void hero_fb_text(unsigned row, const char *s);
void hero_fb_hex(unsigned row, const char *label, uint64_t value);
