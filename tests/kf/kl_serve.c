/* SPDX-License-Identifier: GPL-3.0-only */
/* Copyright (C) 2026 Joakim (joakimskurk) */
/* The FM-1's end of the song link (firmware/src/kf_lib.h, as it is) on stdin and stdout, for the installer's page in a
 * browser (tests/kf/own_page.mjs): its frames go in, the firmware's answers come out. The flash: the slots and the
 * saved list in memory, as tests/kf/kf_lib_test.c keeps them. One line in, one line out:
 *   F0 7D 56 48 .. F7     a frame          -> "a F0 7D 56 48 .. F7", or "a" (no answer)
 *   busy 0|1              in a song or not -> "ok"
 *   safe 0|1              switched off and on, a safe start or not -> "ok" (the list and the slots read again)
 *   list                  what SELECT goes through -> "list A B C ..": the songs' numbers as shown (the built-in
 *                         ones, then KF_NSONG + a slot)
 *   mute 0|1              an older VaveHero, which does not answer -> "ok" */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define KF_POOL
#include "kf_engine.h"
#include "kf_game.h"
#include "kf_lib.h"

static void kg_sound_on(uint32_t key, uint32_t pitch, int32_t detune, uint32_t bright) { (void)key; (void)pitch; (void)detune; (void)bright; }
static void kg_sound_off(uint32_t key, uint32_t pitch) { (void)key; (void)pitch; }

static uint8_t flash[KL_NOWN * KL_SLOT];
static uint32_t rd32(const uint8_t *a) { return (uint32_t)a[0] | (uint32_t)a[1] << 8 | (uint32_t)a[2] << 16 | (uint32_t)a[3] << 24; }
static int32_t kl_store_size(uint32_t i)
{
    const uint8_t *a = flash + i * KL_SLOT;
    if (i >= KL_NOWN || memcmp(a, "TSLT", 4) || rd32(a + 4) > (KL_NOWN - i) * KL_SLOT - 12u) return -1;
    return (int32_t)rd32(a + 4);
}
static int kl_store_load(uint32_t i, uint8_t *p, uint32_t n)
{
    const uint8_t *a = flash + i * KL_SLOT;
    if (kl_store_size(i) != (int32_t)n || KL_SPAN(n) > KL_NOWN - i || kl_crc32(a + 12, n) != rd32(a + 8)) return -1;
    memcpy(p, a + 12, n);
    return 0;
}
static int kl_store_save(uint32_t i, const uint8_t *p, uint32_t n)
{
    uint8_t *a = flash + i * KL_SLOT;
    uint32_t c = kl_crc32(p, n);
    if (KL_SPAN(n) > KL_NOWN - i) return -1;
    memset(a, 0xFF, KL_SPAN(n) * KL_SLOT);
    memcpy(a + 12, p, n);
    memcpy(a, "TSLT", 4);
    a[4] = (uint8_t)n; a[5] = (uint8_t)(n >> 8); a[6] = a[7] = 0;
    a[8] = (uint8_t)c; a[9] = (uint8_t)(c >> 8); a[10] = (uint8_t)(c >> 16); a[11] = (uint8_t)(c >> 24);
    return 0;
}
static int kl_store_clear(uint32_t i) { if (i >= KL_NOWN) return -1; memset(flash + i * KL_SLOT, 0xFF, 4096); return 0; }
static kl_list_t list_flash = {.n = KL_NONE};
static int kl_list_load(kl_list_t *l) { *l = list_flash; return 0; }
static int kl_list_save(const kl_list_t *l) { list_flash = *l; return 0; }
static int busy, mute, answered;
static int kl_busy(void) { return busy; }
static void kl_send(const uint8_t *p, uint32_t n)
{
    uint32_t i;
    printf("a");
    for (i = 0; i < n; i++) printf(" %02X", p[i]);
    printf("\n");
    answered = 1;
}
static void kl_event(uint32_t ev, uint32_t slot) { fprintf(stderr, "kl_serve: event %u slot %u\n", (unsigned)ev, (unsigned)slot); }

int main(void)
{
    static char line[8192];
    static uint8_t f[4096];
    memset(flash, 0xFF, sizeof flash);
    kl_list_init();
    kl_scan();
    while (fgets(line, sizeof line, stdin)) {
        char *p = line;
        uint32_t n = 0;
        int v;
        if (sscanf(line, "busy %d", &v) == 1) { busy = v; puts("ok"); }
        else if (sscanf(line, "mute %d", &v) == 1) { mute = v; puts("ok"); }
        else if (sscanf(line, "safe %d", &v) == 1) { kl_safe = (uint8_t)v; kl_list_init(); kl_scan(); puts("ok"); }
        else if (!strncmp(line, "list", 4)) {
            uint32_t i;
            printf("list");
            for (i = 0; i < kl_norder; i++) if (!(kl_order[i] & KL_OFF)) printf(" %u", (unsigned)kl_order[i]);
            puts("");
        }
        else {
            unsigned x;
            int k;
            while (n < sizeof f && sscanf(p, " %x%n", &x, &k) == 1) { f[n++] = (uint8_t)x; p += k; }
            answered = 0;
            if (!mute && n >= 2u && f[0] == 0xF0 && f[n - 1u] == 0xF7) kl_frame(f + 1, n - 2u);
            if (!answered) puts("a");
        }
        fflush(stdout);
    }
    return 0;
}
