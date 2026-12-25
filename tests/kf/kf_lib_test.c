/* SPDX-License-Identifier: GPL-3.0-only */
/* Copyright (C) 2026 Joakim (joakimskurk) */
/* Your own songs (D20, firmware/src/kf_lib.h) on the host:
 *   - the built-in songs packed by the page's code (tools/vhsong.mjs builtins DIR) read as exactly the firmware's own
 *     tables: one packer, one reader, no drift
 *   - the link: HELLO, SONGS, a song sent and saved and read back, one across two slots, the slots of another song
 *     never written over (ROOM), damaged on the way (CRC), out of order, busy in a song, the safe start after a crash
 *   - the list (D22): as it came, every built-in song taken out and one of your own in, moved, a new song last, keys
 *     without a song and the same key twice, kept across a restart, back as it came; any saved bytes give each song once
 *   - kl_check against damage: every song mutated thousands of ways (bits, bytes, counts, lengths); each mutant it lets
 *     through is played on autoplay to its end, the band posted and the engine rendering, so under the sanitizers
 *     (tests/run_vavehero.sh) anything it passes is shown to be safe to play; random frames at the link
 *   - an extreme song (every limit at once) written to OUT for the app on the host to play (tests/kf/own.txt)
 *
 *   kf_lib_test DIR [OUT] [MUTANTS]       DIR: song0.vhs .. (tools/vhsong.mjs builtins) */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define KF_POOL
#include "kf_engine.h"
#include "kf_game.h"
#include "kf_lib.h"

static int fails;
static void check(int ok, const char *what) { printf("%s %s\n", ok ? "ok  " : "FAIL", what); if (!ok) fails++; }
static void kg_sound_on(uint32_t key, uint32_t pitch, int32_t detune, uint32_t bright) { (void)key; (void)pitch; (void)detune; (void)bright; }
static void kg_sound_off(uint32_t key, uint32_t pitch) { (void)key; (void)pitch; }

/* the store: the slots of 16 KB side by side, as in flash (a save across two writes over the next one's header) */
static uint8_t flash[KL_NOWN * KL_SLOT];
static uint32_t saves, clears;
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
    saves++;
    return 0;
}
static int kl_store_clear(uint32_t i) { if (i >= KL_NOWN) return -1; memset(flash + i * KL_SLOT, 0xFF, 4096); clears++; return 0; }
static kl_list_t list_flash = {.n = KL_NONE};
static uint32_t list_saves, list_broken;
static int kl_list_load(kl_list_t *l) { if (list_flash.n == KL_NONE) return -1; *l = list_flash; return 0; }
static int kl_list_save(const kl_list_t *l) { if (list_broken) return -1; list_flash = *l; list_saves++; return 0; }
static int busy;
static int kl_busy(void) { return busy; }
static uint8_t ans[1024];
static uint32_t nans, events[KL_NEV];
static void kl_send(const uint8_t *p, uint32_t n) { if (n <= sizeof ans) { memcpy(ans, p, n); nans = n; } }
static void kl_event(uint32_t ev, uint32_t slot) { (void)slot; events[ev]++; }

/* the link, as the page: a frame out, the answer's status and bytes back */
static uint8_t ansd[1024];
static uint32_t nansd, seqn;
static int send(uint32_t cmd, const uint8_t *x, uint32_t nx)
{
    uint8_t body[1024], f[1300];
    uint32_t i, s = 0, m = 0, n;
    body[m++] = (uint8_t)++seqn;
    for (i = 0; i < nx; i++) body[m++] = x[i];
    for (i = 0; i < m; i++) s += body[i];
    body[m++] = (uint8_t)~s;
    f[0] = KL_ID0; f[1] = KL_ID1; f[2] = KL_ID2; f[3] = (uint8_t)cmd;
    n = 4u + kl_pack7(body, m, f + 4);
    nans = 0;
    kl_frame(f, n);
    if (nans < 7u || ans[0] != 0xF0 || ans[4] != (cmd | 0x40u) || ans[nans - 1u] != 0xF7) return -100;
    nansd = kl_unpack7(ans + 5, nans - 6u, ansd, sizeof ansd);
    for (i = 0, s = 0; i + 1u < nansd; i++) s += ansd[i];
    if (nansd < 3u || (uint8_t)~s != ansd[nansd - 1u] || ansd[0] != (uint8_t)seqn) return -101;
    return ansd[1];
}
static int send_song(uint32_t slot, const uint8_t *b, uint32_t n, uint32_t damage)
{
    uint8_t x[8 + KL_CHUNK];
    uint32_t c = kl_crc32(b, n), o;
    int st;
    x[0] = (uint8_t)slot; x[1] = (uint8_t)n; x[2] = (uint8_t)(n >> 8);
    x[3] = (uint8_t)c; x[4] = (uint8_t)(c >> 8); x[5] = (uint8_t)(c >> 16); x[6] = (uint8_t)(c >> 24);
    if ((st = send(KL_BEGIN, x, 7)) != KL_ST_OK) return st;
    for (o = 0; o < n; o += KL_CHUNK) {
        uint32_t k = n - o < KL_CHUNK ? n - o : KL_CHUNK;
        x[0] = (uint8_t)o; x[1] = (uint8_t)(o >> 8);
        memcpy(x + 2, b + o, k);
        if (damage && o == 0) x[2 + 50] ^= 0x40u;
        if ((st = send(KL_DATA, x, k + 2u)) != KL_ST_OK) return st;
    }
    return send(KL_COMMIT, 0, 0);
}

#define AL __attribute__((aligned(4)))      /* (kl_song uses a song where it lies: as kf_lib.h's own buffer, aligned) */
static uint8_t song[16][KL_MAX + 4u] AL;
static uint32_t nsong;
static uint32_t lens[16];
static uint32_t rnd(void) { static uint32_t s = 0x9E3779B9u; s ^= s << 13; s ^= s >> 17; s ^= s << 5; return s; }
static void set16(uint8_t *p, uint32_t v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); }
static void set_title(uint8_t *b, const char *t) { memset(b + 8, 0, 16); memcpy(b + 8, t, strlen(t)); }

/* a song the check let through, played: autoplay to its end, the band posted, the engine rendering now and then */
static uint32_t played;
static void play(const uint8_t *b, uint32_t n, uint32_t render)
{
    static int32_t out[512];
    kf_song_t s;
    uint32_t f, steps = 0, limit;
    kl_song(b, &s, "MUTANT");
    (void)n;
    kf_init();
    kg_start_song(&s, KF_NSONG, 100, 0, 44100);
    kg_count_in(KG_COUNT_IN);
    kg.auto_on = 1;
    limit = 2u * ((uint32_t)s.end + 12u) * (264600000u / s.bpm_x100) + 441000u;   /* (frames: twice the song, and 10 s) */
    for (f = 0; f < limit; f += 256u, steps++) {
        kg_ms = f / 44;
        kf_seq_post(f + 4096u);
        if (render && steps % 8u == 0u) kf_render(out, 256);
        if (kg_update(f)) break;
        if (steps % 97u == 0u) { kg_press(rnd() % 27u, f); kg_release(rnd() % 27u, f); kg_oct_press(rnd() & 1u ? 1 : -1, f); }
    }
    kf_seq_stop();
    played++;
}

static int load(const char *dir, uint32_t i)
{
    char path[600];
    FILE *fp;
    snprintf(path, sizeof path, "%s/song%u.vhs", dir, i);
    if (!(fp = fopen(path, "rb"))) return 0;
    lens[i] = (uint32_t)fread(song[i], 1, KL_MAX + 1u, fp);
    fclose(fp);
    return 1;
}

int main(int argc, char **argv)
{
    uint32_t i, k, ok;
    uint32_t mutants = argc > 3 ? (uint32_t)atoi(argv[3]) : 4000u;
    char what[200];
    if (argc < 2) { fprintf(stderr, "kf_lib_test DIR [OUT] [MUTANTS]\n"); return 2; }
    for (nsong = 0; nsong < 16u && load(argv[1], nsong); nsong++) ;
    check(nsong == KF_NSONG, "the built-in songs packed by tools/vhsong.mjs are there");

    /* ---- one packer, one reader */
    for (i = 0; i < nsong && i < KF_NSONG; i++) {
        const kf_song_t *a = &KF_SONG[i];
        kf_song_t b;
        uint32_t e = kl_check(song[i], lens[i]), same;
        kl_song(song[i], &b, a->title);
        same = b.bpm_x100 == a->bpm_x100 && b.fpt_q16 == a->fpt_q16 && b.end == a->end && b.transpose == a->transpose &&
               b.oct0 == a->oct0 && b.level == a->level && b.hash == a->hash && b.nchart == a->nchart && b.nband == a->nband &&
               b.noct == a->noct && b.nphrase == a->nphrase && b.nsolo == a->nsolo &&
               !memcmp(b.chart, a->chart, 8u * a->nchart) && !memcmp(b.band, a->band, 8u * a->nband) &&
               !memcmp(b.phrases, a->phrases, 4u * a->nphrase) && !memcmp(b.solos, a->solos, 4u * a->nsolo) &&
               kl_fpt(a->bpm_x100) + 2u >= a->fpt_q16 && kl_fpt(a->bpm_x100) <= a->fpt_q16 + 2u;
        for (k = 0; k < a->noct; k++) same &= b.octs[k].t == a->octs[k].t && b.octs[k].dir == a->octs[k].dir;
        snprintf(what, sizeof what, "%-15s packed (%5u B) reads as the firmware's own tables, and checks (%u)", a->title, lens[i], e);
        check(e == KL_OK && same, what);
    }

    /* ---- the link (ENGINE TOUR: twice its band fills two slots) */
#define TOUR KF_SONG_ENGINE_TOUR
    {
        static uint8_t big[KL_MAX] AL, mine[KL_MAX] AL;
        uint8_t x[4];
        uint32_t n = lens[TOUR], nb;
        kf_song_t s;
        int st;
        memcpy(mine, song[TOUR], n); set16(mine + 40, 0x1234u);            /* ENGINE TOUR, its identity another */
        set_title(mine, "MY TOUR");
        kl_scan();
        check(send(KL_HELLO, 0, 0) == KL_ST_OK && ansd[2] == KL_VERSION && ansd[3] == KL_NOWN && ansd[11] == KF_NSONG &&
              ansd[10] == 0u && nansd == 13u, "HELLO: the version, the slots, how many songs are built in");
        for (i = 0, ok = 1; i < KL_NALL; i += KL_PAGE) {
            uint32_t want = KL_NALL - i < KL_PAGE ? KL_NALL - i : KL_PAGE;
            x[0] = (uint8_t)i;
            ok &= send(KL_SONGS, x, 1) == KL_ST_OK && ansd[2] == KL_NALL && ansd[3] == i && nansd == 5u + 22u * want;
            for (k = 0; k < want; k++) {
                const uint8_t *o = ansd + 4u + 22u * k;
                char title[17] = {0};
                memcpy(title, o + 6, 16);
                if (i + k < KF_NSONG) ok &= o[0] == 1u && (o[1] | o[2] << 8) == KF_SONG[i + k].hash && o[3] == KF_SONG[i + k].level && !o[4] && !o[5] && !strcmp(title, KF_SONG[i + k].title);
                else ok &= o[0] == 0u && !title[0];
            }
        }
        x[0] = KL_NALL;
        check(ok && send(KL_SONGS, x, 1) == KL_ST_BAD, "SONGS: each built-in song by its title, then the free slots; past the end: BAD");
        st = send_song(0, mine, n, 0);
        snprintf(what, sizeof what, "a song sent to slot 0: saved, read back, listed (%d)", st);
        check(st == KL_ST_OK && kl_own[0].used == 1u && !strcmp(kl_own[0].title, "MY TOUR") && events[KL_EV_SAVED] == 1u, what);
        check(kl_load(0, &s) == 0 && s.nchart == KF_SONG[TOUR].nchart && s.hash == 0x1234u && !memcmp(s.band, KF_SONG[TOUR].band, 8u * s.nband),
              "it loads to play, the same as sent");
        st = send_song(1, mine, n, 1);
        check(st == KL_ST_CRC && kl_own[1].used == 0u && events[KL_EV_FAILED] == 1u, "damaged on the way: CRC, nothing saved");
        memcpy(mine + 8, "ZZ\x01", 3);
        st = send_song(1, mine, n, 0);
        check(st == KL_ST_SONG && ansd[2] == KL_E_TITLE && kl_own[1].used == 0u, "a title the FM-1 cannot show: refused, nothing saved");
        set_title(mine, "MY TOUR");
        check(send_song(1, song[3], lens[3], 0) == KL_ST_OK && kl_own[1].used == 1u && kl_own[1].hash == KF_SONG[3].hash,
              "a song with a built-in one's notes: taken, as any other");
        x[0] = 1;
        check(send(KL_DELETE, x, 1) == KL_ST_OK && kl_own[1].used == 0u, "and deleted");
        /* a song across two slots: the tour's band twice, its chart once */
        nb = KF_SONG[TOUR].nband;
        memcpy(big, mine, KL_HEAD + 8u * KF_SONG[TOUR].nchart);
        for (k = 0; k < 2u * nb; k++) {
            uint8_t *e = big + KL_HEAD + 8u * KF_SONG[TOUR].nchart + 8u * k;
            memcpy(e, mine + KL_HEAD + 8u * KF_SONG[TOUR].nchart + 8u * (k % nb), 8);
            if (k >= nb) set16(e, KF_SONG[TOUR].band[nb - 1u].t);   /* (the second copy at the last one's time: in order) */
        }
        n = KL_HEAD + 8u * (KF_SONG[TOUR].nchart + 2u * nb) + 4u * (KF_SONG[TOUR].noct + KF_SONG[TOUR].nphrase + KF_SONG[TOUR].nsolo);
        memcpy(big + KL_HEAD + 8u * (KF_SONG[TOUR].nchart + 2u * nb), mine + KL_HEAD + 8u * (KF_SONG[TOUR].nchart + nb),
               4u * (KF_SONG[TOUR].noct + KF_SONG[TOUR].nphrase + KF_SONG[TOUR].nsolo));
        set16(big + 44, 2u * nb); set16(big + 6, n); set16(big + 40, 0x2345u); set_title(big, "BIG ONE");
        snprintf(what, sizeof what, "a song of %u B checks (two slots)", n);
        check(kl_check(big, n) == KL_OK && KL_SPAN(n) == 2u, what);
        check(send_song(KL_NOWN - 1u, big, n, 0) == KL_ST_BIG, "two slots from the last one: too big there");
        set_title(mine, "SECOND"); set16(mine + 40, 0x0777u);
        check(send_song(2, mine, lens[TOUR], 0) == KL_ST_OK && kl_own[2].used == 1u, "a second song in slot 2");
        check(send_song(1, big, n, 0) == KL_ST_ROOM && kl_own[2].used == 1u, "two slots from 1 would write over slot 2's song: ROOM, it stays");
        check(send_song(3, big, n, 0) == KL_ST_OK && kl_own[3].used == 1u && kl_own[4].used == 2u, "two slots from 3: saved, slot 4 its second half");
        check(kl_load(3, &s) == 0 && s.nband == 2u * nb, "it loads to play");
        x[0] = 4;
        check(send(KL_DELETE, x, 1) == KL_ST_BAD && kl_own[3].used == 1u, "deleting its second half: refused (delete the song)");
        check(send_song(4, mine, lens[TOUR], 0) == KL_ST_ROOM, "a song into its second half: ROOM");
        check(send_song(2, big, n, 0) == KL_ST_ROOM, "two slots from 2 over the song in 3: ROOM");
        set_title(mine, "FIRST AGAIN"); set16(mine + 40, 0x0778u);
        check(send_song(3, mine, lens[TOUR], 0) == KL_ST_OK && kl_own[3].used == 1u && kl_own[4].used == 0u && kl_own[2].used == 1u,
              "a one-slot song over the two-slot one: slot 4 free again, slot 2 untouched");
        x[0] = 2;
        check(send(KL_DELETE, x, 1) == KL_ST_OK && kl_own[2].used == 0u && kl_own[0].used == 1u && events[KL_EV_REMOVED] == 2u,
              "DELETE slot 2: gone, the others stay");
        busy = 1;
        check(send_song(5, mine, lens[TOUR], 0) == KL_ST_BUSY && send(KL_DELETE, x, 1) == KL_ST_BUSY, "in a song: BUSY, nothing touched");
        busy = 0;
        {                                       /* out of order: a chunk skipped */
            uint32_t c = kl_crc32(mine, lens[TOUR]);
            uint8_t y[8 + KL_CHUNK];
            y[0] = 5; set16(y + 1, lens[TOUR]); y[3] = (uint8_t)c; y[4] = (uint8_t)(c >> 8); y[5] = (uint8_t)(c >> 16); y[6] = (uint8_t)(c >> 24);
            send(KL_BEGIN, y, 7);
            set16(y, KL_CHUNK); memcpy(y + 2, mine + KL_CHUNK, 16);
            check(send(KL_DATA, y, 18) == KL_ST_ORDER && send(KL_COMMIT, 0, 0) == KL_ST_ORDER && kl_own[5].used == 0u, "out of order: refused, nothing saved");
        }
        kl_safe = 1; kl_scan();
        check(send(KL_HELLO, 0, 0) == KL_ST_OK && ansd[10] == 1u && kl_own[0].used == 0u, "the safe start: no songs read, HELLO says so");
        check(send_song(6, mine, lens[2], 0) == KL_ST_SAFE, "the safe start: nothing saved");
        x[0] = 0;
        check(send(KL_DELETE, x, 1) == KL_ST_OK, "the safe start: a slot can be emptied");
        kl_safe = 0; kl_scan();
        check(kl_own[0].used == 0u && kl_own[3].used == 1u, "after it: slot 0 empty, slot 3 there");
        /* the list (D22): now the tour in slot 3 is the only one of ours */
        {
            uint8_t y[1u + 2u * KL_NLIST];
            uint32_t own3 = KF_NSONG + 3u, key3 = kl_own[3].hash | KL_OWN, before;
#define LIST_IS_DEFAULT() (kl_norder == KF_NSONG + 1u && kl_order[0] == 0u && kl_order[KF_NSONG - 1u] == KF_NSONG - 1u && kl_order[KF_NSONG] == own3)
            check(LIST_IS_DEFAULT() && send(KL_LIST, 0, 0) == KL_ST_OK && ansd[2] == KF_NSONG + 1u && nansd == 4u + 2u * (KF_NSONG + 1u) &&
                  kl_rd16(ansd + 3) == KF_SONG[0].hash && kl_rd16(ansd + 3u + 2u * KF_NSONG) == key3, "LIST as it came: the built-in songs, then ours");
            y[0] = (uint8_t)(KF_NSONG + 1u);    /* ours first, every built-in one taken out */
            set16(y + 1, key3);
            for (k = 0; k < KF_NSONG; k++) set16(y + 3u + 2u * k, KF_SONG[k].hash | KL_OFF);
            check(send(KL_LIST, y, 1u + 2u * (KF_NSONG + 1u)) == KL_ST_OK && events[KL_EV_LIST] == 1u && kl_order[0] == own3 && kl_order[1] == (0u | KL_OFF) &&
                  kl_norder == KF_NSONG + 1u && list_saves == 1u, "every built-in song taken out, ours alone on the list: saved");
            send(KL_LIST, y, 1u + 2u * (KF_NSONG + 1u));
            check(list_saves == 1u, "the same list again: the flash is not written");
            send(KL_HELLO, 0, 0);
            check(ansd[10] == 2u, "HELLO: the list is the player's own");
            kl_list.n = 0; kl_list_init(); kl_scan();
            check(kl_order[0] == own3 && kl_order[1] == (0u | KL_OFF), "switched off and on: the same list");
            set_title(mine, "NEW ONE"); set16(mine + 40, 0x0999u);
            check(send_song(8, mine, lens[TOUR], 0) == KL_ST_OK && kl_norder == KF_NSONG + 2u && kl_order[KF_NSONG + 1u] == KF_NSONG + 8u, "a song just sent: last on the list, shown");
            x[0] = 8;
            send(KL_DELETE, x, 1);
            y[0] = 4;                           /* two built-in ones, one of them twice, and a key without a song */
            set16(y + 1, KF_SONG[5].hash); set16(y + 3, KF_SONG[5].hash | KL_OFF); set16(y + 5, 0x3ABCu | KL_OWN); set16(y + 7, KF_SONG[2].hash);
            check(send(KL_LIST, y, 9) == KL_ST_OK && kl_norder == KF_NSONG + 1u && kl_order[0] == 5u && kl_order[1] == 2u && kl_order[2] == 0u,
                  "a key twice, a key without a song: each song once, the ones not named after them");
            before = kl_order[0];
            list_broken = 1; y[0] = 0;
            check(send(KL_LIST, y, 1) == KL_ST_FLASH && kl_order[0] == before && kl_list.n == 4u, "the flash would not keep it: the list as it was");
            list_broken = 0;
            y[0] = 3;
            check(send(KL_LIST, y, 5) == KL_ST_BAD && send(KL_LIST, y, 9) == KL_ST_BAD && kl_order[0] == before, "a list of another length than it says: BAD");
            y[0] = KL_NLIST + 1u;
            check(send(KL_LIST, y, 1u + 2u * KL_NLIST) == KL_ST_BAD, "more keys than it holds: BAD");
            busy = 1; y[0] = 0;
            check(send(KL_LIST, y, 1) == KL_ST_BUSY && send(KL_LIST, 0, 0) == KL_ST_OK, "in a song: BUSY, but it can be read");
            busy = 0;
            kl_safe = 1; kl_list_init(); kl_scan();
            check(kl_norder == KF_NSONG && kl_order[0] == 0u && send(KL_LIST, y, 1) == KL_ST_SAFE && list_flash.n == 4u, "the safe start: the built-in songs as they came, the saved list left alone");
            y[0] = 255;
            check(send(KL_LIST, y, 1) == KL_ST_OK && list_flash.n == KL_NONE, "the safe start: the list can be put back as it came");
            kl_safe = 0; kl_list_init(); kl_scan();
            check(LIST_IS_DEFAULT(), "after it: the list as it came, ours last");
            for (i = 0, ok = 1; i < 20000u; i++) {   /* whatever is saved: every song once */
                uint32_t seen = 0, j;
                for (j = 0; j < sizeof list_flash; j++) ((uint8_t *)&list_flash)[j] = (uint8_t)rnd();
                list_flash.n = (uint16_t)(rnd() % (i % 7u ? KL_NLIST + 1u : 65536u));
                for (j = 0; j < KL_NLIST; j++) if (rnd() & 1u) list_flash.key[j] = (uint16_t)(rnd() % 13u ? KF_SONG[rnd() % KF_NSONG].hash | (rnd() & KL_OFF) : key3);
                kl_list_init(); kl_order_build();
                for (j = 0; j < kl_norder; j++) seen |= 1u << (kl_order[j] & 0xFFu);
                ok &= kl_norder == KF_NSONG + 1u && seen == (((1u << KF_NSONG) - 1u) | 1u << own3);
            }
            check(ok, "20000 random saved lists: each song there once, nothing else");
            list_flash.n = KL_NONE; kl_list_init(); kl_scan();
        }
        ok = 1;
        for (i = 0; i < 20000u; i++) {          /* random frames: never a crash, always an answer */
            uint8_t f[700];
            uint32_t m = 5u + rnd() % 600u;
            for (k = 0; k < m; k++) f[k] = (uint8_t)(rnd() & 0x7Fu);
            f[0] = KL_ID0; f[1] = KL_ID1; f[2] = KL_ID2; f[3] = (uint8_t)(rnd() % 8u);
            nans = 0;
            kl_frame(f, m);
            ok &= nans >= 7u;
        }
        check(ok, "20000 random frames: each answered");
    }

    /* ---- the check against damage: what it lets through plays */
    {
        static uint8_t b[KL_MAX] AL;
        uint32_t through = 0, tried = 0, rendered = 0;
        for (i = 0; i < mutants; i++) {
            uint32_t src = i % nsong, n = lens[src], kind = rnd() % 10u, j, c;
            memcpy(b, song[src], n);
            set16(b + 40, 0x3000u + i % 0x0FFFu);            /* (not a built-in one) */
            switch (kind) {
            case 0: case 1: case 2:                          /* a few bits anywhere */
                for (j = 0, c = 1u + rnd() % 4u; j < c; j++) b[rnd() % n] ^= (uint8_t)(1u << (rnd() % 8u));
                break;
            case 3: case 4:                                  /* a byte of the header */
                b[rnd() % KL_HEAD] = (uint8_t)rnd();
                break;
            case 5:                                          /* a count changed (the length with it, or not) */
                b[37u + rnd() % 9u] = (uint8_t)rnd();
                if (rnd() & 1u) set16(b + 6, n);
                break;
            case 6:                                          /* cut short, its length told */
                n = KL_HEAD + (rnd() % (n - KL_HEAD)) / 4u * 4u;
                set16(b + 6, n);
                break;
            case 7:                                          /* a note's every byte */
                j = KL_HEAD + 8u * (rnd() % ((n - KL_HEAD) / 8u));
                for (c = 0; c < 8u && j + c < n; c++) b[j + c] = (uint8_t)rnd();
                break;
            case 8:                                          /* the time of a note (order) */
                j = KL_HEAD + 8u * (rnd() % ((n - KL_HEAD) / 8u));
                if (j + 2u <= n) set16(b + j, rnd() % 65536u);
                break;
            default:                                         /* edge values in a note */
                j = KL_HEAD + 8u * (rnd() % ((n - KL_HEAD) / 8u));
                if (j + 8u <= n) { static const uint8_t E[] = {0, 1, 7, 8, 127, 128, 254, 255}; b[j + 2u + rnd() % 6u] = E[rnd() % 8u]; }
            }
            tried++;
            if (kl_check(b, n) == KL_OK) { through++; play(b, n, through % 16u == 0u); rendered += through % 16u == 0u; }
        }
        snprintf(what, sizeof what, "%u mutants: %u let through by kl_check, each played to its end (%u rendered)", tried, through, rendered);
        check(played == through, what);
    }

    /* ---- the extreme song: every limit at once, checked, played, and written for the app (tests/kf/own.txt) */
    {
        static uint8_t b[KL_MAX] AL;
        uint32_t nc = KG_MAXN, no = KG_MAXO, np = KL_NPHRASE, ns = KL_NSOLO, end = 680, n, nb, p;
        int32_t o = -1;
        FILE *fp;
        nb = (KL_MAX - KL_HEAD - 8u * nc - 4u * (no + np + ns)) / 8u;
        n = KL_HEAD + 8u * (nc + nb) + 4u * (no + np + ns);
        memset(b, 0, sizeof b);
        set16(b, 0x4856u); set16(b + 2, 0x3153u); b[4] = 1; b[5] = KL_HEAD; set16(b + 6, n);
        memcpy(b + 8, "WWWWWWWWWWWWWWWW", 16);                /* (the widest title: cut to fit the list) */
        set16(b + 24, 30000u); set16(b + 26, 0); { uint32_t f = kl_fpt(30000u); set16(b + 28, f); set16(b + 30, f >> 16); }
        set16(b + 32, end); b[34] = (uint8_t)-24; b[35] = (uint8_t)-1; b[36] = 3; b[37] = (uint8_t)no; b[38] = (uint8_t)np; b[39] = (uint8_t)ns;
        set16(b + 40, 0x3FFEu); set16(b + 42, nc); set16(b + 44, nb);
        p = KL_HEAD;
        for (i = 0; i < nc; i++, p += 8) {                    /* chords of eight at the same time, holds to the end */
            set16(b + p, (i / 8u) * 48u); set16(b + p + 2, i % 16u == 0u ? 65535u - (i / 8u) * 48u : 1u);
            b[p + 4] = (uint8_t)(i % 3u ? 127u : 0u); b[p + 5] = (uint8_t)(i % 8u); b[p + 6] = (uint8_t)(int8_t)((int32_t)(i % 6u) - 2);
            b[p + 7] = (uint8_t)((i % 2u) | (((i / 7u) % (np + 1u)) << 1));
        }
        for (i = 0; i < nb; i++, p += 8) {                    /* the band: every part, keyswitches between */
            uint32_t part = i % 7u;
            set16(b + p, i * 65535u / nb);
            if (i % 5u == 0u) { b[p + 4] = (uint8_t)part; b[p + 7] = (uint8_t)(1u + i % (part == 6u ? KF_NKIT : KF_PART_COUNT[part])); }
            else { set16(b + p + 2, i % 3u ? 65535u - i * 65535u / nb : 0u); b[p + 4] = (uint8_t)part; b[p + 5] = (uint8_t)(i % 128u); b[p + 6] = (uint8_t)(i % 128u); }
        }
        for (i = 0; i < no; i++, p += 4) {                    /* up and down across the whole range */
            int32_t d = (i / 3u) % 2u ? -1 : 1;
            if (o + d > 2 || o + d < -1) d = -d;
            o += d;
            set16(b + p, i * 1300u); b[p + 2] = (uint8_t)(int8_t)d;
        }
        for (i = 0; i < np; i++, p += 4) { set16(b + p, i * 100u); set16(b + p + 2, i * 100u + 400u); }
        for (i = 0; i < ns; i++, p += 4) { set16(b + p, 3000u + i * 4000u); set16(b + p + 2, 3000u + i * 4000u + 1000u); }
        snprintf(what, sizeof what, "the extreme song (%u B: %u notes, %u band events, every limit) checks (%u) and plays", n, nc, nb, kl_check(b, n));
        check(p == n && kl_check(b, n) == KL_OK, what);
        if (p == n) play(b, n, 1);
        if (argc > 2 && (fp = fopen(argv[2], "wb"))) { fwrite(b, 1, n, fp); fclose(fp); }
    }

    printf("%s\n", fails ? "kf_lib_test: FAILED" : "kf_lib_test: all passed");
    return fails ? 1 : 0;
}
