/* SPDX-License-Identifier: GPL-3.0-only */
/* Copyright (C) 2026 Joakim (joakimskurk) */
/* Your own songs (D20). A .mid becomes a song on the computer (the installer's page, web/vhsong.js: the reference's
 * own import, as tools/mid2vavehero.mjs makes the built-in songs). The song is sent over USB SysEx and kept in a slot
 * of flash (store.h: 18 of them, 16 KB each; a bigger song takes two side by side). Nothing here trusts what it reads.
 * The song list is the player's (D22): its order, and which built-in songs are in it, set from the page and kept in
 * flash (kl_list); the built-in songs themselves are the firmware's, so any of them can be put back. A song is checked
 * in full (kl_check) before it is saved, and again each time it is read from flash, before the game sees a byte of it. A song
 * that fails is not shown. No hardware here: the app supplies the storage, the USB and when it is busy (kl_store_*,
 * kl_list_load, kl_list_save, kl_send, kl_busy, kl_event), and tests/kf/kf_lib_test.c supplies a fake.
 *
 * A song (VHS1) is little-endian, with the arrays in the firmware's own layout (kf_songs.h), so it is played where it
 * lies:
 *   0  "VHS1"   4  version 1   5  the header's size, 64   6  u16 the whole length
 *   8  title[16]: ' '..'_' (A-Z, 0-9 and signs), then NUL and zeros to the end
 *   24 u32 bpm x 100   28 u32 frames a T96, Q16   32 u16 end (beats)   34 i8 transpose   35 i8 oct0   36 u8 level
 *   37 u8 noct   38 u8 nphrase   39 u8 nsolo   40 u16 hash   42 u16 nchart   44 u16 nband   46..63 zero
 *   then chart[nchart] (8 B each), band[nband] (8 B), octs[noct] (4 B), phrases[nphrase] (4 B), solos[nsolo] (4 B)
 *
 * The link (USB SysEx, the computer asks and the FM-1 answers):
 *   F0 7D 56 48 cmd <body packed 7-bit, LSB first: as the installer's frames> F7
 *   body: seq, the command's bytes, then ~(the sum of the bytes before) & 0xFF. The answer: cmd | 0x40, the same seq,
 *   a status (KL_ST_*), its own bytes and the sum.
 *   HELLO   -                                 -> version, slots, KL_MAX lo hi, chunk lo hi, a slot's bytes lo hi
 *                                                (its header too), flags (1: kl_safe, the songs left alone: delete
 *                                                them; 2: the list is the player's own), the built-in songs
 *   SONGS   from                              -> how many there are (the built-in songs, then the slots), from, then up
 *                                                to KL_PAGE of them: used (0 free, 1 a song, 2 the song before's
 *                                                second half), hash lo hi, level, len lo hi (0: built in), title[16]
 *   LIST    -                                 -> n, then every song's key lo hi, in the list's order (a key: its hash,
 *                                                KL_OWN if it is your own, KL_OFF if it is not shown)
 *   LIST    n, n keys lo hi                   -> (the list from now on, saved. A song it does not name comes last; a key
 *                                                without a song is passed over)
 *   LIST    255                               -> (the list as it came: the saved one gone)
 *   BEGIN   slot, len lo hi, crc32 (4, LE)    -> (a song for that slot follows: into a free slot or over the song
 *                                                there, never over another: KL_ST_ROOM, delete that one first)
 *   DATA    off lo hi, up to KL_CHUNK bytes   -> got lo hi   (in order; the last one sent again is fine)
 *   COMMIT  -                                 -> a detail (kl_check's error): checked, saved, read back and checked
 *   DELETE  slot                              -> (the slot is emptied)
 * BUSY while a song plays: the page asks the player to go to the song list. */
#pragma once
#include <stdint.h>
#include "kf_game.h"

#define KL_MAGIC 0x31534856u                     /* "VHS1" */
#define KL_HEAD 64u
#if BOARD_SMK37
#define KL_NOWN 8u                               /* the slots */
#else
#define KL_NOWN 18u                              /* the slots: 288 KB, the FM-1's whole FL_DATA (as many songs as are built in, and more) */
#endif
#define KL_SLOT 16384u                           /* a slot's bytes, with its header (store.h: SLOT_SECT sectors) */
#define KL_SLOT_HEAD 12u                         /* (platform.c's area_save: magic, length, CRC) */
#define KL_MAX 32752u                            /* a song's bytes at most: two slots' room, the header once */
#define KL_SPAN(n) (((n) + KL_SLOT_HEAD + KL_SLOT - 1u) / KL_SLOT)   /* the slots a song of n bytes takes */
#define KL_CHUNK 512u                            /* a DATA frame's bytes at most */
#define KL_NSOLO 16u
#define KL_NPHRASE KG_MAXP                       /* OP phrases (a note's phrase + 1: flags bits 1-7) */
#define KL_ID0 0x7Du                             /* the frame's start: 7D (non-commercial) 'V' 'H' */
#define KL_ID1 0x56u
#define KL_ID2 0x48u
#define KL_VERSION 2u                            /* the link's (2: SONGS and LIST, D22) */
#define KL_VHS 1u                                /* a song's */
#define KL_NLIST 64u                             /* the saved list's places: fixed, so a later version reads it */
#define KL_OFF 0x8000u                           /* a key: not shown */
#define KL_OWN 0x4000u                           /* a key: your own (it may have the notes, so the hash, of a built-in one) */
#define KL_HASH 0x3FFFu
#define KL_NALL (KF_NSONG + KL_NOWN)             /* the songs there can be: the built-in ones, then the slots */
#define KL_PAGE 8u                               /* a SONGS answer's at most */
_Static_assert(KL_NALL <= KL_NLIST, "kf_lib.h: the list holds every song");
_Static_assert(sizeof(kf_cnote_t) == 8u && sizeof(kf_bev_t) == 8u && sizeof(kf_oct_t) == 4u && sizeof(kf_phrase_t) == 4u,
               "kf_lib.h: the song's arrays are used where they lie: the layout must be the file's");
#if defined(__BYTE_ORDER__) && __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__
#error "kf_lib.h: a song's arrays are little-endian, used where they lie"
#endif

enum { KL_OK, KL_E_SIZE, KL_E_HEAD, KL_E_TITLE, KL_E_TEMPO, KL_E_END, KL_E_KEY, KL_E_COUNT, KL_E_CHART, KL_E_BAND,
       KL_E_OCT, KL_E_PHRASE, KL_E_SOLO, KL_E_HASH };
enum { KL_HELLO = 1, KL_BEGIN, KL_DATA, KL_COMMIT, KL_DELETE, KL_SONGS, KL_LIST };
enum { KL_ST_OK, KL_ST_BUSY, KL_ST_BAD, KL_ST_BIG, KL_ST_ORDER, KL_ST_CRC, KL_ST_SONG, KL_ST_FLASH, KL_ST_ROOM, KL_ST_SAFE };
enum { KL_EV_RECEIVING, KL_EV_SAVED, KL_EV_REMOVED, KL_EV_FAILED, KL_EV_LIST, KL_NEV };

/* the player's list as saved (D22): n keys; n KL_NONE: none saved, the list as it came */
typedef struct { uint16_t n, key[KL_NLIST]; } kl_list_t;
#define KL_NONE 0xFFFFu

/* the app's (vavehero.c; tests/kf/kf_lib_test.c a fake) */
static int32_t kl_store_size(uint32_t slot);    /* the bytes saved from a slot on, -1 none */
static int kl_store_load(uint32_t slot, uint8_t *p, uint32_t n);   /* 0: read (KL_SPAN(n) slots), its CRC right */
static int kl_store_save(uint32_t slot, const uint8_t *p, uint32_t n);   /* into KL_SPAN(n) slots from slot on */
static int kl_store_clear(uint32_t slot);       /* the slot's header gone: nothing saved there */
static int kl_list_load(kl_list_t *l);           /* 0: read, its CRC right */
static int kl_list_save(const kl_list_t *l);     /* 0: saved */
static int kl_busy(void);                        /* 1: in a song (the buffer is the song's) */
static void kl_send(const uint8_t *p, uint32_t n);   /* a frame, F0 .. F7 */
static void kl_event(uint32_t ev, uint32_t slot);   /* for a toast; the list changed after SAVED, REMOVED and LIST */

/* the app's: 1 leaves your own songs alone (not read, not listed; only deleted), after a start that crashed early */
static uint8_t kl_safe;

/* the song being played or received: one buffer (a song is never received while one plays) */
static uint32_t kl_mem[KL_MAX / 4u] KF_POOL;
#define kl_buf ((uint8_t *)kl_mem)

static uint32_t kl_rd16(const uint8_t *p) { return (uint32_t)p[0] | (uint32_t)p[1] << 8; }
static uint32_t kl_rd32(const uint8_t *p) { return kl_rd16(p) | kl_rd16(p + 2) << 16; }

/* frames a T96 in Q16 for a tempo: 44100 x 60 / bpm / 96 x 65536, without a 64-bit division */
static uint32_t kl_fpt(uint32_t bpm_x100)
{
    uint32_t q = 2756250u / bpm_x100, r = 2756250u % bpm_x100;   /* 44100 x 6000 / 96 */
    return q * 65536u + r * 65536u / bpm_x100;
}

/* the whole song: 0 if it can be played, else the first thing wrong (KL_E_*) */
static uint32_t kl_check(const uint8_t *b, uint32_t n)
{
    uint32_t i, k, bpm, fpt, want, end, nc, nb, no, np, ns, last;
    int32_t o;
    const uint8_t *p;
    if (n < KL_HEAD || n > KL_MAX || n % 4u) return KL_E_SIZE;
    if (kl_rd32(b) != KL_MAGIC || b[4] != KL_VHS || b[5] != KL_HEAD || kl_rd16(b + 6) != n) return KL_E_HEAD;
    for (i = 46; i < KL_HEAD; i++) if (b[i]) return KL_E_HEAD;
    if (b[8] < '!' || b[8] > '_') return KL_E_TITLE;   /* not empty, not a space first */
    for (i = 8, k = 0; i < 24u; i++) {
        if (!b[i]) k = 1;
        else if (k || b[i] < ' ' || b[i] > '_') return KL_E_TITLE;
    }
    bpm = kl_rd32(b + 24); fpt = kl_rd32(b + 28);
    if (bpm < 3000u || bpm > 30000u) return KL_E_TEMPO;
    want = kl_fpt(bpm);
    if (fpt + want / 1000u + 1u < want || fpt > want + want / 1000u + 1u) return KL_E_TEMPO;
    end = kl_rd16(b + 32);
    if (end < 1u || end > 680u) return KL_E_END;
    if ((int8_t)b[34] < -24 || (int8_t)b[34] > 24 || (int8_t)b[35] < -1 || (int8_t)b[35] > 2 || b[36] > 3u) return KL_E_KEY;
    no = b[37]; np = b[38]; ns = b[39]; nc = kl_rd16(b + 42); nb = kl_rd16(b + 44);
    if (nc < 1u || nc > KG_MAXN || no > KG_MAXO || np > KL_NPHRASE || ns > KL_NSOLO) return KL_E_COUNT;
    if (KL_HEAD + 8u * (nc + nb) + 4u * (no + np + ns) != n) return KL_E_SIZE;
    if (kl_rd16(b + 40) > KL_HASH) return KL_E_HASH;
    p = b + KL_HEAD;
    for (i = 0, last = 0; i < nc; i++, p += 8) {   /* the chart: in time order, a lane each, the phrase one of them */
        uint32_t t = kl_rd16(p), len = kl_rd16(p + 2), oc = (uint32_t)((int8_t)p[6] + 2);
        if (t < last || t + len > 65535u || t >= end * 96u || p[4] > 127u || p[5] > 7u || oc > 5u ||
            (uint32_t)(p[7] >> 1) > np) return KL_E_CHART;
        last = t;
    }
    for (i = 0, last = 0; i < nb; i++, p += 8) {   /* the band: in time order; a keyswitch one the part has */
        uint32_t t = kl_rd16(p), len = kl_rd16(p + 2), part = p[4], ks = p[7];
        if (t < last || t + len > 65535u || part >= KF_NPART) return KL_E_BAND;
        if (ks) { if (ks - 1u >= (part == KF_P_DRUMS ? KF_NKIT : (uint32_t)KF_PART_COUNT[part]) || len || p[5] || p[6]) return KL_E_BAND; }
        else if (p[5] > 127u || p[6] > 127u) return KL_E_BAND;
        last = t;
    }
    o = (int8_t)b[35];
    for (i = 0, last = 0; i < no; i++, p += 4) {   /* the octave shifts: in time order, one up or down, the window C3..C6 */
        uint32_t t = kl_rd16(p);
        if (t < last || t > end * 96u || ((int8_t)p[2] != 1 && (int8_t)p[2] != -1) || p[3]) return KL_E_OCT;
        o += (int8_t)p[2];
        if (o < -1 || o > 2) return KL_E_OCT;
        last = t;
    }
    for (i = 0; i < np; i++, p += 4) if (kl_rd16(p) > kl_rd16(p + 2)) return KL_E_PHRASE;
    for (i = 0; i < ns; i++, p += 4) if (kl_rd16(p) >= kl_rd16(p + 2)) return KL_E_SOLO;
    return KL_OK;
}

/* a checked song as the game takes it: its arrays where they lie in b, the title from elsewhere (NUL-terminated) */
static void kl_song(const uint8_t *b, kf_song_t *s, const char *title)
{
    uint32_t nc = kl_rd16(b + 42), nb = kl_rd16(b + 44), no = b[37], np = b[38];
    s->title = title; s->file = "";
    s->bpm_x100 = kl_rd32(b + 24); s->fpt_q16 = kl_rd32(b + 28);
    s->end = (uint16_t)kl_rd16(b + 32); s->transpose = (int8_t)b[34]; s->oct0 = (int8_t)b[35]; s->level = b[36];
    s->hash = (uint16_t)kl_rd16(b + 40);
    s->chart = (const kf_cnote_t *)(const void *)(b + KL_HEAD); s->nchart = (uint16_t)nc;
    s->band = (const kf_bev_t *)(const void *)(b + KL_HEAD + 8u * nc); s->nband = (uint16_t)nb;
    s->octs = (const kf_oct_t *)(const void *)(b + KL_HEAD + 8u * (nc + nb)); s->noct = (uint8_t)no;
    s->phrases = (const kf_phrase_t *)(const void *)(b + KL_HEAD + 8u * (nc + nb) + 4u * no); s->nphrase = (uint8_t)np;
    s->solos = (const kf_phrase_t *)(const void *)(b + KL_HEAD + 8u * (nc + nb) + 4u * (no + np)); s->nsolo = b[39];
}

/* what the song list shows of a song, built-in or own */
typedef struct {
    char title[17];
    uint32_t bpm_x100;
    uint16_t end, hash, len;
    int8_t transpose, lo, hi;                    /* the octave windows it goes through */
    uint8_t level, octs, chords, used;           /* used (kl_own): 1 a song, 2 the second half of the one before */
    uint8_t own;                                 /* 1: your own, 0: built in */
} kl_info_t;
static void kl_info_of(const kf_song_t *s, kl_info_t *in)
{
    uint32_t i;
    int32_t o = s->oct0;
    for (i = 0; i < 16u && s->title[i]; i++) in->title[i] = s->title[i];
    in->title[i] = 0;
    in->bpm_x100 = s->bpm_x100; in->end = s->end; in->hash = s->hash; in->transpose = s->transpose;
    in->level = s->level; in->octs = (uint8_t)(s->noct != 0u); in->chords = 0; in->used = 1; in->own = 0;
    in->lo = in->hi = s->oct0;
    for (i = 0; i < s->noct; i++) { o += s->octs[i].dir; if (o < in->lo) in->lo = (int8_t)o; if (o > in->hi) in->hi = (int8_t)o; }
    for (i = 1; i < s->nchart; i++) if (s->chart[i].t == s->chart[i - 1u].t) in->chords = 1;
}

/* the slots as found: kl_own[i].used 1 if a song that checks starts in slot i */
static kl_info_t kl_own[KL_NOWN];

/* ---- the list (D22): every song there is, in the player's order. kl_order: a song's number (the built-in ones, then
 * KF_NSONG + its slot), with KL_OFF if it is not shown. From the saved keys, each the first song left with that key;
 * a song they do not name (one just sent, a built-in one new in this version) comes after them. So whatever the saved
 * list holds, each song is there once and nothing else is */
static kl_list_t kl_list = {.n = KL_NONE};
static uint16_t kl_order[KL_NALL];
static uint32_t kl_norder;
static uint32_t kl_key_at(uint32_t k)            /* song number k's key, KL_NONE: no song there */
{
    if (k < KF_NSONG) return KF_SONG[k].hash;
    return kl_own[k - KF_NSONG].used == 1u ? kl_own[k - KF_NSONG].hash | KL_OWN : KL_NONE;
}
static void kl_order_build(void)
{
    uint8_t there[KL_NALL];
    uint32_t i, k;
    kl_norder = 0;
    for (k = 0; k < KL_NALL; k++) there[k] = (uint8_t)(kl_key_at(k) != KL_NONE);
    for (i = 0; kl_list.n != KL_NONE && i < kl_list.n && i < KL_NLIST; i++)
        for (k = 0; k < KL_NALL; k++)
            if (there[k] && kl_key_at(k) == (kl_list.key[i] & (KL_HASH | KL_OWN))) {
                there[k] = 0;
                kl_order[kl_norder++] = (uint16_t)(k | (kl_list.key[i] & KL_OFF));
                break;
            }
    for (k = 0; k < KL_NALL; k++) if (there[k]) kl_order[kl_norder++] = (uint16_t)k;
}
static void kl_list_init(void)                   /* at the start, before kl_scan; the safe start leaves the saved list alone too */
{
    if (kl_safe || kl_list_load(&kl_list) || kl_list.n > KL_NLIST) kl_list.n = KL_NONE;
}
/* the list from the page: n keys, or KL_NONE (the list as it came); 0: saved (nothing is written if it is the same) */
static uint32_t kl_list_set(uint32_t n, const uint8_t *keys)
{
    static kl_list_t was;
    uint32_t i, same;
    was = kl_list;
    for (i = 0; i < KL_NLIST; i++) kl_list.key[i] = (uint16_t)(n != KL_NONE && i < n ? kl_rd16(keys + 2u * i) : 0u);
    kl_list.n = (uint16_t)n;
    same = !kl_safe && was.n == kl_list.n;       /* (the safe start did not read what is saved) */
    for (i = 0; same && i < KL_NLIST; i++) same = was.key[i] == kl_list.key[i];
    if (!same && kl_list_save(&kl_list)) { kl_list = was; return KL_ST_FLASH; }
    kl_order_build();
    return KL_ST_OK;
}

/* the slots read, and the list made of them; each song goes through the buffer: never while a song plays */
static void kl_scan(void)
{
    uint32_t i, k;
    for (i = 0; i < KL_NOWN; i++) kl_own[i].used = 0;
    for (i = 0; i < KL_NOWN && !kl_safe; i++) {
        int32_t n;
        kf_song_t s;
        if (kl_own[i].used) continue;            /* (the second half of the song before) */
        n = kl_store_size(i);
        if (n < (int32_t)KL_HEAD || n > (int32_t)KL_MAX || i + KL_SPAN((uint32_t)n) > KL_NOWN ||
            kl_store_load(i, kl_buf, (uint32_t)n) || kl_check(kl_buf, (uint32_t)n)) continue;
        kl_song(kl_buf, &s, (const char *)kl_buf + 8);   /* (kl_info_of takes 16 bytes of the title at most) */
        kl_info_of(&s, &kl_own[i]);
        kl_own[i].len = (uint16_t)n;
        kl_own[i].own = 1;
        for (k = 1; k < KL_SPAN((uint32_t)n); k++) kl_own[i + k].used = 2;
    }
    kl_order_build();
}
/* an own song to play: read and checked again, and the one the list showed (its hash); 0: s is it */
static int kl_load(uint32_t slot, kf_song_t *s)
{
    int32_t n;
    if (slot >= KL_NOWN || kl_own[slot].used != 1u) return -1;
    n = kl_store_size(slot);
    if (n != (int32_t)kl_own[slot].len || kl_store_load(slot, kl_buf, (uint32_t)n) || kl_check(kl_buf, (uint32_t)n) ||
        kl_rd16(kl_buf + 40) != kl_own[slot].hash) { kl_own[slot].used = 0; kl_order_build(); return -1; }
    kl_song(kl_buf, s, kl_own[slot].title);
    return 0;
}

/* ---- the link */
static uint32_t kl_crc32(const uint8_t *p, uint32_t n)
{
    uint32_t c = 0xFFFFFFFFu, k;
    while (n--) {
        c ^= *p++;
        for (k = 0; k < 8u; k++) c = c & 1u ? (c >> 1) ^ 0xEDB88320u : c >> 1;
    }
    return ~c;
}
static uint32_t kl_unpack7(const uint8_t *in, uint32_t n, uint8_t *out, uint32_t max)   /* the bytes it held (all of them) */
{
    uint32_t acc = 0, nb = 0, o = 0;
    while (n--) {
        acc |= (uint32_t)(*in++ & 0x7Fu) << nb;
        nb += 7u;
        if (nb >= 8u) { if (o < max) out[o] = (uint8_t)acc; o++; acc >>= 8; nb -= 8u; }
    }
    return o;
}
static uint32_t kl_pack7(const uint8_t *in, uint32_t n, uint8_t *out)
{
    uint32_t acc = 0, nb = 0, o = 0;
    while (n--) {
        acc |= (uint32_t)*in++ << nb;
        nb += 8u;
        while (nb >= 7u) { out[o++] = (uint8_t)(acc & 0x7Fu); acc >>= 7; nb -= 7u; }
    }
    if (nb) out[o++] = (uint8_t)(acc & 0x7Fu);
    return o;
}
#define KL_REPLY_MAX (2u + 22u * KL_PAGE)       /* a SONGS answer (a LIST one is shorter) */
_Static_assert(1u + 2u * KL_NALL <= KL_REPLY_MAX, "kf_lib.h: a LIST answer fits");
static void kl_reply(uint32_t cmd, uint32_t seq, uint32_t st, const uint8_t *x, uint32_t nx)
{
    static uint8_t d[3u + KL_REPLY_MAX], w[6u + (8u * (3u + KL_REPLY_MAX) + 6u) / 7u];
    uint32_t i, s = 0, m;
    d[0] = (uint8_t)seq; d[1] = (uint8_t)st;
    for (i = 0; i < nx && i < KL_REPLY_MAX; i++) d[2u + i] = x[i];
    m = 2u + i;
    for (i = 0; i < m; i++) s += d[i];
    d[m++] = (uint8_t)~s;
    w[0] = 0xF0; w[1] = KL_ID0; w[2] = KL_ID1; w[3] = KL_ID2; w[4] = (uint8_t)(cmd | 0x40u);
    m = 5u + kl_pack7(d, m, w + 5);
    w[m++] = 0xF7;
    kl_send(w, m);
}
static struct { uint8_t on, slot; uint16_t len, got; uint32_t crc; } kl_rx;
/* a song of n bytes may go to slot i: its slots free, or the song there it replaces; never over another song */
static int kl_room(uint32_t i, uint32_t n)
{
    uint32_t k, mine = kl_own[i].used == 1u ? KL_SPAN(kl_own[i].len) : 1u;
    if (i + KL_SPAN(n) > KL_NOWN || kl_own[i].used == 2u) return 0;
    for (k = 1; k < KL_SPAN(n); k++) if (kl_own[i + k].used && k >= mine) return 0;
    return 1;
}

/* a frame (the bytes between F0 and F7) that starts 7D 56 48 */
static void kl_frame(const uint8_t *f, uint32_t n)
{
    static uint8_t d[8u + KL_CHUNK];
    uint8_t x[KL_REPLY_MAX];
    uint32_t cmd, m, i, s = 0, seq, nx = 0, st = KL_ST_OK;
    if (n < 5u || f[0] != KL_ID0 || f[1] != KL_ID1 || f[2] != KL_ID2) return;
    cmd = f[3];
    m = kl_unpack7(f + 4, n - 4u, d, sizeof d);
    if (m < 2u || m > sizeof d) { kl_reply(cmd, 0, KL_ST_BAD, 0, 0); return; }
    for (i = 0; i + 1u < m; i++) s += d[i];
    seq = d[0];
    if ((uint8_t)~s != d[m - 1u]) { kl_reply(cmd, seq, KL_ST_BAD, 0, 0); return; }
    m -= 2u;                                     /* the command's bytes: d + 1 .. d + m */
    switch (cmd) {
    case KL_HELLO:
        x[nx++] = KL_VERSION; x[nx++] = KL_NOWN;
        x[nx++] = (uint8_t)KL_MAX; x[nx++] = (uint8_t)(KL_MAX >> 8);
        x[nx++] = (uint8_t)KL_CHUNK; x[nx++] = (uint8_t)(KL_CHUNK >> 8);
        x[nx++] = (uint8_t)KL_SLOT; x[nx++] = (uint8_t)(KL_SLOT >> 8);
        x[nx++] = (uint8_t)((kl_safe ? 1u : 0u) | (kl_list.n != KL_NONE ? 2u : 0u));
        x[nx++] = (uint8_t)KF_NSONG;
        break;
    case KL_SONGS:
        if (m != 1u || d[1] >= KL_NALL) { st = KL_ST_BAD; break; }
        x[nx++] = (uint8_t)KL_NALL; x[nx++] = d[1];
        for (i = d[1]; i < KL_NALL && i < d[1] + KL_PAGE; i++) {
            kl_info_t b;
            const kl_info_t *o = &b;
            uint32_t k, end = 0;
            if (i < KF_NSONG) { kl_info_of(&KF_SONG[i], &b); b.len = 0; }
            else o = &kl_own[i - KF_NSONG];
            x[nx++] = o->used; x[nx++] = (uint8_t)o->hash; x[nx++] = (uint8_t)(o->hash >> 8); x[nx++] = o->level;
            x[nx++] = (uint8_t)o->len; x[nx++] = (uint8_t)(o->len >> 8);
            for (k = 0; k < 16u; k++) {
                if (o->used != 1u || !o->title[k]) end = 1;
                x[nx++] = end ? 0u : (uint8_t)o->title[k];
            }
        }
        break;
    case KL_LIST:
        if (!m) {
            x[nx++] = (uint8_t)kl_norder;
            for (i = 0; i < kl_norder; i++) {
                uint32_t v = kl_key_at(kl_order[i] & 0xFFu) | (kl_order[i] & KL_OFF);
                x[nx++] = (uint8_t)v; x[nx++] = (uint8_t)(v >> 8);
            }
        } else if (d[1] == 255u ? m != 1u : d[1] > KL_NLIST || m != 1u + 2u * d[1]) st = KL_ST_BAD;
        else if (kl_busy()) st = KL_ST_BUSY;
        else if (kl_safe && d[1] != 255u) st = KL_ST_SAFE;   /* (as a slot: it can only be emptied) */
        else {
            st = kl_list_set(d[1] == 255u ? KL_NONE : d[1], d + 2);
            if (st == KL_ST_OK) kl_event(KL_EV_LIST, 0);
        }
        break;
    case KL_BEGIN:
        if (m != 7u || d[1] >= KL_NOWN) st = KL_ST_BAD;
        else if (kl_rd16(d + 2) < KL_HEAD || kl_rd16(d + 2) > KL_MAX || d[1] + KL_SPAN(kl_rd16(d + 2)) > KL_NOWN) st = KL_ST_BIG;
        else if (kl_busy()) st = KL_ST_BUSY;
        else if (kl_safe) st = KL_ST_SAFE;
        else if (!kl_room(d[1], kl_rd16(d + 2))) st = KL_ST_ROOM;
        else {
            kl_rx.on = 1; kl_rx.slot = d[1]; kl_rx.len = (uint16_t)kl_rd16(d + 2); kl_rx.got = 0; kl_rx.crc = kl_rd32(d + 4);
            kl_event(KL_EV_RECEIVING, kl_rx.slot);
        }
        break;
    case KL_DATA: {
        uint32_t off = m >= 2u ? kl_rd16(d + 1) : 0u, k = m >= 2u ? m - 2u : 0u;
        if (m < 3u || k > KL_CHUNK) st = KL_ST_BAD;
        else if (kl_busy()) { st = KL_ST_BUSY; kl_rx.on = 0; }
        else if (!kl_rx.on) st = KL_ST_ORDER;
        else if (off + k > kl_rx.len) st = KL_ST_BIG;
        else if (off == kl_rx.got) { for (i = 0; i < k; i++) kl_buf[off + i] = d[3u + i]; kl_rx.got = (uint16_t)(off + k); }
        else if (off + k != kl_rx.got) st = KL_ST_ORDER;   /* (the last one again, its answer lost: fine) */
        x[nx++] = (uint8_t)kl_rx.got; x[nx++] = (uint8_t)(kl_rx.got >> 8);
        break;
    }
    case KL_COMMIT: {
        uint32_t e = 0;
        if (m != 0u) st = KL_ST_BAD;
        else if (kl_busy()) { st = KL_ST_BUSY; kl_rx.on = 0; }
        else if (!kl_rx.on || kl_rx.got != kl_rx.len) st = KL_ST_ORDER;
        else if (kl_crc32(kl_buf, kl_rx.len) != kl_rx.crc) st = KL_ST_CRC;
        else if ((e = kl_check(kl_buf, kl_rx.len)) != 0u) st = KL_ST_SONG;
        else if (!kl_room(kl_rx.slot, kl_rx.len)) st = KL_ST_ROOM;   /* (deleted and sent since BEGIN: as before) */
        else if (kl_store_save(kl_rx.slot, kl_buf, kl_rx.len)) { kl_store_clear(kl_rx.slot); kl_scan(); st = KL_ST_FLASH; }
        else {
            kl_scan();                           /* read back and checked: what the list will show */
            if (kl_own[kl_rx.slot].used != 1u) { kl_store_clear(kl_rx.slot); kl_scan(); st = KL_ST_FLASH; }
        }
        if (st != KL_ST_ORDER) kl_rx.on = 0;
        x[nx++] = (uint8_t)e;
        if (st == KL_ST_OK) kl_event(KL_EV_SAVED, kl_rx.slot);
        else if (st == KL_ST_CRC || st == KL_ST_SONG || st == KL_ST_FLASH || st == KL_ST_ROOM) kl_event(KL_EV_FAILED, kl_rx.slot);
        break;
    }
    case KL_DELETE:
        if (m != 1u || d[1] >= KL_NOWN || kl_own[d[1]].used == 2u) st = KL_ST_BAD;   /* (a song is deleted by its first slot) */
        else if (kl_busy()) st = KL_ST_BUSY;
        else {
            kl_rx.on = 0;                        /* (the scan below takes the buffer) */
            if (kl_store_clear(d[1])) st = KL_ST_FLASH;
            kl_scan();
            if (st == KL_ST_OK) kl_event(KL_EV_REMOVED, d[1]);
        }
        break;
    default:
        st = KL_ST_BAD;
    }
    kl_reply(cmd, seq, st, x, nx);
}
