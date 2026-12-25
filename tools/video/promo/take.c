// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 Joakim (joakimskurk)
/* the host build of the firmware as it is, with one line at its end: where the song's beat 0 was */
#include "vavehero.c"
static void promo_end(void) { fprintf(stderr, "CAL t0=%u fpt=%u au_frames=%u au_ms=%u\n", (unsigned)kf_seq.t0, (unsigned)kf_seq.fpt, (unsigned)au_frames, (unsigned)au_ms); }
__attribute__((constructor)) static void promo_init(void) { atexit(promo_end); }
