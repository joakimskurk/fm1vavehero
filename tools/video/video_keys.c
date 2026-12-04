/* SPDX-License-Identifier: GPL-3.0-only */
/* Copyright (C) 2026 Joakim (joakimskurk) */
/* The video's player (tools/video/make_video.sh): a song played on the keys, every note on time, as fm1-emu's key
 * script (--keys). Not AUTO: the firmware judges these presses as it judges a player's (PERFECT, the combo, the OCT
 * shifts, OP BOOST on FX). The times come from the firmware's own rules (kf_game.h, kf_song.h) and one calibration
 * run of the package in fm1-emu: the frame of the song's beat 0 (kf_seq.t0, after the count-in) and one point of the
 * clock a key is judged by (heard_now in vavehero.c: the frame au_frames - KF_LATENCY heard at fm1_ms au_ms).
 *
 *   video_keys SONG T0 FPT AU_FRAMES AU_MS > keys.txt      (the normal layout, 100 %: as a fresh FM-1 starts)
 *
 * A note is pressed at its frame and let go as autoplay lets go (kg_autoplay), a little before the next note on the
 * same key; an OCT shift 60 ms before its time (within its 220 ms), after the last note in the old octave; FX when
 * the six OPs are lit (the frame autoplay takes the boost, + 120 ms). */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#define KF_POOL
#include "kf_engine.h"
#include "kf_game.h"

static void kg_sound_on(uint32_t key, uint32_t pitch, int32_t detune, uint32_t bright) { (void)key; (void)pitch; (void)detune; (void)bright; }
static void kg_sound_off(uint32_t key, uint32_t pitch) { (void)key; (void)pitch; }
static const char *const LV[4] = {"EASY", "MED", "HARD", "EXP"};
static double F0, M0;
static long ms_of(uint32_t frame) { return lround(M0 + ((double)frame - F0) / 44.1); }   /* fm1_ms a frame is heard at */

int main(int argc, char **argv)
{
    uint32_t idx, t0, fpt, f, boost = 0, endf = 0, i, j;
    const kf_song_t *s;
    int first = 1;
    if (argc != 6) { fprintf(stderr, "usage: video_keys SONG T0 FPT AU_FRAMES AU_MS\n"); return 2; }
    idx = (uint32_t)atoi(argv[1]); t0 = (uint32_t)strtoul(argv[2], 0, 0); fpt = (uint32_t)strtoul(argv[3], 0, 0);
    F0 = (double)strtoul(argv[4], 0, 0) - 512.0;  /* KF_LATENCY */
    M0 = atof(argv[5]);
    if (idx >= KF_NSONG) { fprintf(stderr, "video_keys: no song %u\n", idx); return 2; }
    s = &KF_SONG[idx];
    if (fpt != s->fpt_q16) {                     /* (the calibration read kf_seq of another song, or another address) */
        fprintf(stderr, "video_keys: the package plays at %u, %s at %u: not this song, or not kf_seq\n", fpt, s->title, s->fpt_q16);
        return 1;
    }
    kf_init();                                   /* autoplay through the song: when the boost is taken */
    kg_start(idx, 100, 0, t0);
    kf_seq.t0 = t0;
    kg.auto_on = 1;
    for (f = t0 - 44100u; f < t0 + 44100u * 400u; f += 256u) {
        kg_ms = f / 44u;
        if (kg_update(f)) { endf = f; break; }
        if (kg_boosting() && !boost) boost = f;
    }
    kf_init();
    kg_start(idx, 100, 0, t0);
    kf_seq.t0 = t0;
    for (i = 0; i < s->nchart; i++) {
        const kf_cnote_t *n = &s->chart[i];
        uint32_t key = kg_lay[n->lane];
        uint32_t up = n->t + ((n->flags & 1u) ? n->len : (n->len < 48u ? n->len : 48u)) * 95u / 100u;
        long on = ms_of(kf_seq_frame(n->t)), off = ms_of(kf_seq_frame(up));
        for (j = i + 1; j < s->nchart; j++)
            if (kg_lay[s->chart[j].lane] == key) { long next = ms_of(kf_seq_frame(s->chart[j].t)); if (off > next - 12) off = next - 12; break; }
        if (off < on + 20) off = on + 20;
        printf("%s%ld-%ld:n%u", first ? "" : ",", on, off, key);
        first = 0;
    }
    for (i = 0; i < s->noct; i++) {
        long at, prev = -100000, t;
        if (kg_solo_at((int32_t)s->octs[i].t * 256) >= 0) continue;   /* (in a FREE SOLO the shift happens by itself) */
        at = ms_of(kf_seq_frame(s->octs[i].t));
        for (j = 0; j < s->nchart; j++)
            if (s->chart[j].t < s->octs[i].t) { long m = ms_of(kf_seq_frame(s->chart[j].t)); if (m > prev) prev = m; }
        t = at - 60;
        if (t < prev + 15) t = (prev + at) / 2;
        printf(",%ld:%s", t, s->octs[i].dir > 0 ? "OCTUP" : "OCTDN");
    }
    if (boost) printf(",%ld:FX", ms_of(boost) + 120);
    printf("\n");
    fprintf(stderr, "video_keys: %s, %s, %u notes and %u OCT shifts from %ld ms, %s, the results at about %ld ms\n", s->title,
            LV[s->level & 3u], s->nchart, s->noct, ms_of(kf_seq_frame(s->chart[0].t)), boost ? "OP BOOST" : "no boost", ms_of(endf));
    return 0;
}
