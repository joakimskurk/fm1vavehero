#!/usr/bin/env python3
"""The built-in songs, written as standard MIDI files exactly as docs/songs.md asks of a song made in a DAW, and
embedded in reference/vavehero.html so the reference stays one file. The reference imports them with the same code
as a file you load yourself.

    python3 tools/songs.py            # writes songs/*.mid and the songs block in reference/vavehero.html

Channels (1-based, as a DAW shows them): 1 PLAY (the play track), 2 BASS, 3 PAD, 4 ARP, 5 LEAD, 6 KEYS,
10 DRUMS (General MIDI notes). Channel 16 belongs to LINK. Everything is a note, no CC and no program change:
notes 0-11 (C-1..B-1) on a channel are keyswitches that pick its patch, note 0 the first (D6), and note 11 (B-1)
on channel 1, held, marks an OP phrase.
"""
import base64
import json
import os
import re
import struct

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PPQ = 480
CH = dict(PLAY=0, BASS=1, PAD=2, ARP=3, LEAD=4, KEYS=5, DRUMS=9)       # 0-based on the wire
NAMES = {'C': 0, 'C#': 1, 'D': 2, 'D#': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8, 'A': 9, 'A#': 10, 'B': 11}
CHORD = {'C': [0, 4, 7], 'G': [7, 11, 14], 'Am': [9, 12, 16], 'F': [5, 9, 12], 'Em': [4, 7, 11], 'Dm': [2, 5, 9],
         'Bb': [10, 14, 17], 'Gm': [7, 10, 14], 'E': [4, 8, 11], 'A': [9, 13, 16], 'D': [2, 6, 9], 'F#m': [6, 9, 13],
         'Bm': [11, 14, 18]}
ROOT = {'C': 0, 'G': 7, 'Am': 9, 'F': 5, 'Em': 4, 'Dm': 2, 'Bb': 10, 'Gm': 7, 'E': 4, 'A': 9, 'D': 2, 'F#m': 6, 'Bm': 11}
KICK, SNARE, CLAP, HAT, OHAT, CRASH, TOM_LO, TOM_MID, TOM_HI = 36, 38, 39, 42, 46, 49, 45, 48, 50
OP_NOTE = 11                                                            # B-1 on channel 1, held over an OP phrase
SOLO_NOTE = 10                                                          # A#-1 on channel 1, held over a FREE SOLO (D14)


def pitch(name):
    m = re.fullmatch(r'([A-G]#?)(\d)', name)
    return 12 * (int(m.group(2)) + 1) + NAMES[m.group(1)]


def melody(src, vel=100):
    """'bar: note beat length | ...', chords as C4+E4 -> [(beat, pitch, length, velocity)]"""
    out = []
    for line in src.strip().splitlines():
        bar, rest = line.split(':')
        for part in rest.split('|'):
            n, at, ln = part.split()
            for nn in n.split('+'):
                out.append((int(bar) * 4 + float(at), pitch(nn), float(ln), vel))
    return out


def segments(chords, bar):
    segs = chords[bar].split()
    return [(bar * 4 + i * 4 / len(segs), ch, 4 / len(segs)) for i, ch in enumerate(segs)]


def bass_root(ch):
    return 40 + (ROOT[ch] - 4) % 12                                     # E2..D#3


def voicing(ch, base=52):
    """the chord's tones folded into one octave from base (E3..D#4 by default)"""
    return sorted(base + (iv - base) % 12 for iv in CHORD[ch])


# ---------------------------------------------------------------- the songs

FIRST_LIGHT = dict(
    file='first-light.mid', title='FIRST LIGHT', bpm=96,
    chords=['C', 'G', 'C', 'G', 'Am', 'F', 'C', 'G', 'Am', 'F', 'C', 'G', 'C', 'C', 'C'],
    phrases=[(3, 4), (7, 8), (10, 11)],
    play='''
2: C4 0 1 | E4 1 1 | G4 2 2
3: G4 0 1 | F4 1 1 | E4 2 1 | D4 3 1
4: E4 0 1 | E4 1 1 | C4 2 2
5: F4 0 1 | E4 1 1 | D4 2 2
6: C4 0 1 | E4 1 1 | G4 2 1 | E4 3 1
7: D4 0 2 | G4 2 2
8: E4 0 1 | F4 1 1 | E4 2 1 | C4 3 1
9: D4 0 1 | E4 1 1 | F4 2 2
10: E4 0 1 | D4 1 1 | C4 2 1 | E4 3 1
11: D4 0 3
12: C4+E4 0 1 | E4+G4 2 2
13: C4+E4+G4 0 3''')

NEON_CARRIER = dict(
    file='neon-carrier.mid', title='NEON CARRIER', bpm=112,
    chords=['Am', 'G', 'Am', 'F', 'C', 'G', 'Am', 'F', 'C', 'G', 'F', 'G', 'Em', 'Am', 'F', 'G', 'Em', 'Am',
            'C', 'G', 'Am', 'F', 'C', 'G', 'Am', 'F G', 'C', 'C'],
    phrases=[(2, 3), (6, 7), (10, 11), (14, 15), (18, 19), (22, 23)],
    play='''
2: E4 0 1 | A4 1 1 | C5 2 1.5 | B4 3.5 .5
3: A4 0 1 | G4 1 .5 | F4 1.5 .5 | E4 2 2
4: E4 0 .5 | G4 .5 .5 | C5 1 1 | B4 2 .5 | A4 2.5 .5 | G4 3 1
5: D4 0 1 | G4 1 1 | B4 2 2
6: E4 0 1 | A4 1 1 | C5 2 1 | E4 3 .5 | D4 3.5 .5
7: E4 0 .5 | F4 .5 .5 | A4 1 1 | G4 2 1 | F4 3 1
8: E4 0 1 | C4 1 1 | G4 2 2
9: D4+G4 0 2 | B4 2 1 | A4 3 .5
10: F5 0 1 | A5 1 1 | C6 2 1 | A5 3 1
11: G5 0 1 | B5 1 .5 | A5 1.5 .5 | G5 2 2
12: E5 0 .5 | G5 .5 .5 | B5 1 1 | G5 2 .5 | E5 2.5 .5 | D5 3 1
13: E5 0 1 | A5 1 1 | A5+C6 2 2
14: F5 0 .5 | G5 .5 .5 | A5 1 .5 | C6 1.5 1.5 | A5 3 1
15: B5 0 1 | G5 1 1 | D5 2 1 | G5 3 1
16: G5 0 1 | D5 1 1 | E5 2 2
17: A5 0 1 | C6 1 1 | B5 2 1 | G5 3 .5
18: E4 0 1 | G4 1 .5 | C5 1.5 1.5 | B4 3 .5 | A4 3.5 .5
19: G4 0 2 | D4 2 1 | G4 3 1
20: A4 0 1 | C5 1 .5 | B4 1.5 .5 | A4 2 1 | E4 3 1
21: F4 0 .5 | G4 .5 .5 | A4 1 1 | F4+A4 2 2
22: E4 0 1 | G4 1 .5 | C5 1.5 1.5 | B4 3 .5 | C5 3.5 .5
23: B4 0 1 | A4 1 .5 | G4 1.5 .5 | D4 2 1 | G4 3 1
24: A4+C5 0 1 | G4+B4 1 1 | E4+A4 2 2
25: F4 0 1 | E4 1 1 | D4 2 1 | D4+G4 3 1
26: C4+E4+G4 0 3''',
    lead='''
0: E5 0 1 | A5 1 1 | C6 2 1.5 | B5 3.5 .5
1: A5 0 1 | G5 1 .5 | F5 1.5 .5 | E5 2 2''')


def arrange_first_light(s):
    """a sunrise: pads from the first bar, a soft pulse, an arpeggio from bar 6, a gentle gated snare"""
    bass, pad, arp, drums = [], [], [], []
    bars = len(s['chords'])
    for bar in range(bars):
        last = bar == bars - 1
        for t, ch, ln in segments(s['chords'], bar):
            for iv in CHORD[ch]:
                pad.append((t, 48 + iv, 4 if last else ln, 66))
            if last:
                bass.append((t, bass_root(ch), 3, 96))
            elif bar >= 2:
                for k in range(int(ln * 2)):
                    bass.append((t + k * .5, bass_root(ch), .42, 92 if k % 4 == 0 else 74))
            if 6 <= bar < bars - 2:
                tones = [60 + iv for iv in CHORD[ch]] + [72 + CHORD[ch][0]]
                for k in range(int(ln * 2)):
                    arp.append((t + k * .5, tones[k % 4], .4, 62 if k % 4 == 0 else 50))
        b0 = bar * 4
        if last:
            drums += [(b0, KICK, 110), (b0, CRASH, 100)]
            continue
        if bar >= 1:
            drums += [(b0 + o, HAT, 52 if o % 1 else 64) for o in (0, .5, 1, 1.5, 2, 2.5, 3, 3.5)]
        if bar >= 2:
            drums += [(b0, KICK, 108), (b0 + 2, KICK, 100)]
        if bar >= 4:
            drums += [(b0 + 1, SNARE, 96), (b0 + 3, SNARE, 96)]
        if bar in (5, 9):
            drums += [(b0 + 3, TOM_HI, 96), (b0 + 3.33, TOM_MID, 100), (b0 + 3.66, TOM_LO, 104)]
        if bar in (2, 6, 10):
            drums.append((b0, CRASH, 92))
    ks = dict(PLAY=[(0, 1)], BASS=[(0, 2)], PAD=[(0, 1)], ARP=[(0, 1)], DRUMS=[(0, 0)])   # BELL EP, SUB, STRINGS, BELL, GATED
    return dict(BASS=bass, PAD=pad, ARP=arp, DRUMS=drums, KS=ks)


def arrange_neon_carrier(s):
    """night drive: octave-pulse bass, a supersaw pad, sixteenth arpeggios in the second half, four on the floor
    in the chorus, gated snare and clap, syndrum fills"""
    bass, pad, arp, drums = [], [], [], []
    bars = len(s['chords'])
    for bar in range(bars):
        last, chorus, verse_b = bar == bars - 1, 18 <= bar <= 25, 10 <= bar <= 17
        for t, ch, ln in segments(s['chords'], bar):
            for iv in CHORD[ch]:
                pad.append((t, 48 + iv, 4 if last else ln, 70))
            if last:
                bass.append((t, bass_root(ch), 3, 110))
            elif bar >= 1:
                for k in range(int(ln * 2)):
                    up = chorus and k % 2 == 1
                    bass.append((t + k * .5, bass_root(ch) + (12 if up else 0), .42, 112 if k % 4 == 0 else 94))
            if verse_b or chorus:
                tones = [48 + iv for iv in CHORD[ch]] + [60 + CHORD[ch][0]]
                for k in range(int(ln * 4)):
                    arp.append((t + k * .25, tones[k % 4], .2, 72 if k % 4 == 0 else 56))
        b0 = bar * 4
        if last:
            drums += [(b0, KICK, 120), (b0, CRASH, 110)]
            continue
        if bar == 0:
            drums += [(b0 + o * .5, HAT, 60) for o in range(8)]
            continue
        if bar == 1:
            drums += [(b0 + o * .5, HAT, 70) for o in range(8)]
            drums += [(b0, KICK, 118), (b0 + 2, KICK, 118), (b0 + 3, SNARE, 80), (b0 + 3.5, SNARE, 100)]
            continue
        if chorus:
            drums += [(b0 + o, KICK, 118) for o in range(4)]
            drums += [(b0 + o + .5, OHAT, 78) for o in range(4)]
            drums += [(b0 + 1, CLAP, 92), (b0 + 3, CLAP, 92)]
        else:
            drums += [(b0, KICK, 118), (b0 + (2 if verse_b else 1.5), KICK, 98), (b0 + (2.5 if verse_b else 2), KICK, 108)]
            step = .25 if verse_b else .5
            drums += [(b0 + k * step, HAT, 72 if (k * step) % 1 == 0 else 48) for k in range(int(4 / step))]
        if bar in (9, 25):
            drums += [(b0 + 1, SNARE, 112), (b0 + 3, TOM_HI, 104), (b0 + 3.25, TOM_MID, 108), (b0 + 3.5, TOM_LO, 112), (b0 + 3.75, TOM_LO, 116)]
        elif bar == 17:
            drums += [(b0 + 1, SNARE, 112)] + [(b0 + 3 + k * .25, SNARE, 90 + k * 8) for k in range(4)]
        else:
            drums += [(b0 + 1, SNARE, 114), (b0 + 3, SNARE, 114)]
        if bar in (2, 10, 18, 22):
            drums.append((b0, CRASH, 104))
    ks = dict(PLAY=[(8, 0), (40, 1), (72, 0)],          # SYN LEAD, BELL EP for the high verse, SYN LEAD again
              BASS=[(0, 0), (72, 1), (104, 0)],          # PULSE, FM BASS in the chorus, PULSE to end
              PAD=[(0, 0), (40, 1), (72, 0)],            # SUPERSAW, STRINGS in the second verse
              ARP=[(40, 0), (72, 1)],                    # PLUCK, BELL in the chorus
              LEAD=[(0, 0)], DRUMS=[(0, 0)])
    return dict(BASS=bass, PAD=pad, ARP=arp, LEAD=melody(s['lead'], 84), DRUMS=drums, KS=ks)


# ---------------------------------------------------------------- two songs to hear the engine work

TOUR_PHRASES = {                                                      # four bars each, on Am F C G
    'plain': '''
0: E4 0 1 | A4 1 1 | C5 2 1 | B4 3 1
1: A4 0 2 | F4 2 1 | E4 3 1
2: G4 0 1 | E4 1 .5 | G4 1.5 .5 | C5 2 2
3: B4 0 1 | G4 1 1 | D4 2 2''',
    'eighths': '''
0: E4 0 .5 | A4 .5 .5 | C5 1 .5 | A4 1.5 .5 | E4 2 .5 | A4 2.5 .5 | B4 3 1
1: A4 0 .5 | F4 .5 .5 | A4 1 .5 | C5 1.5 .5 | F4 2 1 | E4 3 1
2: G4 0 .5 | C5 .5 .5 | E4 1 .5 | G4 1.5 .5 | C5 2 1 | B4 3 1
3: D4 0 .5 | G4 .5 .5 | B4 1 1 | G4 2 1 | D4 3 1''',
    'holds': '''
0: A4 0 2 | C5 2 2
1: A4+C5 0 4
2: G4 0 2 | E4 2 2
3: G4+B4 0 4''',
    'holds2': '''
0: A4 0 2 | C5 2 2
1: F4+A4 0 4
2: E4+G4 0 2 | G4+C5 2 2
3: D4+G4 0 2 | B4 2 2''',
}
TOUR_PLAN = [(4, 'plain', 0), (8, 'plain', 0), (12, 'eighths', 0), (16, 'eighths', 0), (20, 'holds', 0), (24, 'holds2', 0),
             (28, 'plain', 0), (32, 'plain', 12), (36, 'eighths', 0), (40, 'plain', 0), (44, 'eighths', 0)]
TOUR_LEAD = {0: [(0, 'E5', 2), (2, 'C5', 2)], 1: [(0, 'F5', 2), (2, 'A5', 2)], 2: [(0, 'G5', 4)], 3: [(0, 'D5', 2), (2, 'B4', 2)]}


def tour_play():
    out = []
    for bar, name, up in TOUR_PLAN:
        out += [(t + bar * 4, p + up, ln, v) for t, p, ln, v in melody(TOUR_PHRASES[name])]
    return out + [(192, pitch(n), 3, 100) for n in ('C4', 'E4', 'A4')]


ENGINE_TOUR = dict(
    file='engine-tour.mid', title='ENGINE TOUR', bpm=120,
    chords=['Am', 'F', 'C', 'G'] * 12 + ['Am'],
    phrases=[(6, 7), (14, 15), (22, 23), (30, 31), (38, 39), (46, 47)],
    play=tour_play())


def arrange_engine_tour(s):
    """a tour of the engine: drums alone, then bass, pad, arp, lead and keys come in one by one, each through its four
    patches two bars at a time, the clean ones first and the gritty one last (D7); the four kits and the player's five
    voices change on the way; at the end all together on the gritty ones"""
    bass, pad, arp, lead, keys, drums = [], [], [], [], [], []
    bars = len(s['chords'])
    for bar in range(bars):
        last, finale = bar == bars - 1, 44 <= bar < bars - 1
        for t, ch, ln in segments(s['chords'], bar):
            if bar >= 4 and not last:
                bass += [(t + k * .5, bass_root(ch) + (12 if finale and k % 2 else 0), .42, 112 if k % 4 == 0 else 92) for k in range(int(ln * 2))]
            if last:
                bass.append((t, bass_root(ch), 3, 110))
            if bar >= 12:
                pad += [(t, p, 4 if last else ln, 70) for p in voicing(ch)]
            if 20 <= bar < bars - 1:
                tones = [48 + iv for iv in CHORD[ch]] + [60 + CHORD[ch][0]]
                arp += [(t + k * .25, tones[k % 4], .2, 70 if k % 4 == 0 else 54) for k in range(int(ln * 4))]
            if 28 <= bar < 36 or finale:
                down = -12 if 32 <= bar < 36 else 0                    # under the play track when it goes up an octave
                lead += [(t + o, pitch(n) + down, d, 80) for o, n, d in TOUR_LEAD[bar % 4]]
            if 36 <= bar < 44 or finale:
                keys += [(t + o, p, .3, 76 if o == .5 else 64) for o in (.5, 1.5, 2.5, 3.5) for p in voicing(ch, 60)]
        b0 = bar * 4
        if last:
            drums += [(b0, KICK, 120), (b0, CRASH, 110)]
            continue
        drums += [(b0, KICK, 118), (b0 + 2, KICK, 112)]
        drums += [(b0 + k * .5, HAT, 72 if k % 2 == 0 else 50) for k in range(8)]
        if bar >= 1:
            drums += [(b0 + 1, SNARE, 112), (b0 + 3, SNARE, 112)]
        if bar >= 2:
            drums.append((b0 + 2.5, KICK, 96))
        if (bar >= 2 and bar % 4 == 2) or finale:
            drums += [(b0 + 1, CLAP, 90), (b0 + 3, CLAP, 90)]
        if finale:
            drums += [(b0 + o + .5, OHAT, 70) for o in range(4)] + [(b0 + 1, KICK, 104), (b0 + 3, KICK, 104)]
        if bar % 8 == 7 or bar == 3:
            drums += [(b0 + 3, TOM_HI, 104), (b0 + 3.25, TOM_MID, 108), (b0 + 3.5, TOM_LO, 112), (b0 + 3.75, TOM_LO, 116)]
        if bar % 4 == 0 and bar >= 4:
            drums.append((b0, CRASH, 100))
    end = 176                                                          # the finale, bar 45: every part on its gritty patch
    ks = dict(PLAY=[(16, 0), (48, 1), (80, 2), (112, 3), (144, 4)],    # SYN LEAD, BELL EP, BRASS, GLASS, FUZZ
              BASS=[(16, 0), (24, 1), (32, 2), (40, 3), (48, 0), (end, 3)],
              PAD=[(48, 0), (56, 1), (64, 2), (72, 3), (80, 0), (end, 3)],
              ARP=[(80, 0), (88, 1), (96, 2), (104, 3), (112, 0), (end, 3)],
              LEAD=[(112, 0), (120, 1), (128, 2), (136, 3), (end, 3)],
              KEYS=[(144, 0), (152, 1), (160, 2), (168, 3), (end, 3)],
              DRUMS=[(0, 0), (48, 1), (96, 2), (144, 3)])               # GATED, TIGHT, BOOM, DIRT
    return dict(BASS=bass, PAD=pad, ARP=arp, LEAD=lead, KEYS=keys, DRUMS=drums, KS=ks)


CHROME_HORIZON = dict(
    file='chrome-horizon.mid', title='CHROME HORIZON', bpm=104,
    chords=['Dm', 'Bb', 'F', 'C'] * 3 + ['Gm', 'Bb', 'C', 'C'] + ['Dm', 'Bb', 'F', 'C'] * 2 + ['Bb', 'F', 'C', 'Dm']
           + ['Dm', 'Bb', 'F', 'C'] * 2 + ['Dm'],
    phrases=[(6, 7), (13, 14), (18, 19), (22, 23), (28, 29), (30, 31)],
    solos=[(24, 27)],                 # D14: a FREE SOLO over the breakdown, bars 25-28: the player's own
    play='''
4: A4 0 1 | D5 1 1 | C5 2 .5 | A4 2.5 .5 | F4 3 1
5: A#4 0 1.5 | A4 1.5 .5 | G4 2 2
6: A4 0 1 | C5 1 1 | F5 2 1 | E5 3 1
7: D5 0 .5 | C5 .5 .5 | G4 1 1 | C5 2 2
8: A4 0 1 | D5 1 1 | E5 2 .5 | D5 2.5 .5 | A4 3 1
9: A#4 0 1 | D5 1 1 | F5 2 2
10: E5 0 1 | D5 1 .5 | C5 1.5 .5 | A4 2 1 | C5 3 1
11: G4 0 3
12: G4 0 2 | A#4 2 2
13: D5 0 2 | F5 2 2
14: E5 0 2 | C5 2 2
15: G4 0 1 | A4 1 1 | A#4 2 1 | C5 3 1
16: D5 0 1.5 | A4 1.5 .5 | D5 2 1 | E5 3 1
17: F5 0 1.5 | E5 1.5 .5 | D5 2 2
18: C5 0 1 | A4 1 .5 | C5 1.5 .5 | F5 2 1 | E5 3 1
19: D5 0 .5 | C5 .5 .5 | G4 1 1 | C5 2 2
20: D5 0 1.5 | A4 1.5 .5 | D5 2 1 | F5 3 1
21: D5+F5 0 2 | A#4 2 1 | D5 3 1
22: C5 0 1 | A4 1 1 | C5 2 1 | E5 3 1
23: C5+E5 0 3
28: D5 0 1.5 | A4 1.5 .5 | D5 2 1 | E5 3 1
29: F5 0 1.5 | E5 1.5 .5 | D5 2 2
30: C5 0 1 | A4 1 .5 | C5 1.5 .5 | F5 2 1 | E5 3 1
31: D5 0 .5 | C5 .5 .5 | G4 1 1 | C5 2 2
32: D6 0 1.5 | A5 1.5 .5 | D6 2 1 | F6 3 1
33: F6 0 1.5 | E6 1.5 .5 | D6 2 2
34: C6 0 1 | A5 1 .5 | C6 1.5 .5 | F6 2 1 | E6 3 1
35: D6 0 1 | C6 1 1 | A#5 2 1 | A5 3 1
36: F4+A4+D5 0 3''',
    lead='''
16: F4 0 2 | A4 2 2
17: D4 0 4
18: A4 0 2 | C5 2 2
19: G4 0 2 | E4 2 2
20: F4 0 2 | A4 2 2
21: A#4 0 4
22: C5 0 2 | A4 2 2
23: G4 0 4
28: F4 0 2 | A4 2 2
29: D4 0 4
30: A4 0 2 | C5 2 2
31: G4 0 2 | E4 2 2
32: F5 0 2 | A5 2 2
33: D5 0 4
34: A5 0 2 | C6 2 2
35: G5 0 2 | E5 2 2''')


def arrange_chrome_horizon(s):
    """a synthwave song in D minor, gritty in its choruses (D7), its play track on white keys only after the import's transpose:
    intro on a glass pad and a bell arp, verse with pulse bass and the tight kit, a brass pre-chorus, a chorus on the
    gated kit with FM bass, supersaw and a saw lead, a breakdown on the boom kit with tine keys, the last chorus up an octave"""
    bass, pad, arp, keys, stabs, drums = [], [], [], [], [], []
    bars = len(s['chords'])
    for bar in range(bars):
        last = bar == bars - 1
        intro, verse, pre = bar < 4, 4 <= bar < 12, 12 <= bar < 16
        chorus, brk, final = 16 <= bar < 24, 24 <= bar < 28, 28 <= bar < bars - 1
        for t, ch, ln in segments(s['chords'], bar):
            for p in voicing(ch, 50):
                pad.append((t, p, 4 if last else ln, 64 if intro or brk else 72))
            r = bass_root(ch)
            if last:
                bass.append((t, r, 3, 112))
            elif verse:
                bass += [(t + k * .5, r, .42, 108 if k % 4 == 0 else 88) for k in range(8)]
            elif pre or brk:
                bass += [(t, r, 1.9, 104), (t + 2, r, 1.9, 96)]
            elif chorus or final:
                bass += [(t + k * .5, r + (12 if k % 2 else 0), .42, 114 if k % 4 == 0 else 96) for k in range(8)]
            tones = [60 + iv for iv in CHORD[ch]] + [72 + CHORD[ch][0]]
            if intro or verse:
                arp += [(t + k * .5, tones[k % 4], .45, 60 if k % 4 == 0 else 48) for k in range(8)]
            elif chorus or final:
                lo = [48 + iv for iv in CHORD[ch]] + [60 + CHORD[ch][0]]
                arp += [(t + k * .25, lo[k % 4], .2, 68 if k % 4 == 0 else 52) for k in range(16)]
            if pre:
                stabs += [(t + o, p, .5, 96) for o in (0, 2) for p in voicing(ch, 62)]
            if brk:
                keys += [(t + k, tones[k % 4], .9, 70) for k in range(4)]
            if final:
                keys += [(t + o, p, .3, 60) for o in (.5, 2.5) for p in voicing(ch, 62)]
        b0 = bar * 4
        if last:
            drums += [(b0, KICK, 120), (b0, CRASH, 110)]
            continue
        if intro:
            if bar == 3:
                drums += [(b0 + 2 + k * .5, SNARE, 70 + k * 10) for k in range(4)]
            continue
        if verse:
            drums += [(b0, KICK, 116), (b0 + 2, KICK, 110), (b0 + 1, SNARE, 108), (b0 + 3, SNARE, 108)]
            drums += [(b0 + k * .25, HAT, 70 if k % 2 == 0 else 44) for k in range(16)]
        elif pre:
            drums += [(b0, KICK, 116), (b0 + 2, KICK, 110), (b0 + 1, SNARE, 110), (b0 + 3, SNARE, 110)]
            drums += [(b0 + k * .5, HAT, 66) for k in range(8)]
            if bar == 15:
                drums += [(b0 + 2 + k * .25, SNARE, 80 + k * 6) for k in range(8)]
        elif brk:
            drums += [(b0, KICK, 118)]
            if bar % 2 == 1:
                drums += [(b0 + 2, TOM_HI, 96), (b0 + 2.5, TOM_MID, 100), (b0 + 3, TOM_LO, 104), (b0 + 3.5, TOM_LO, 108)]
        else:                                                          # the choruses: four on the floor
            drums += [(b0 + o, KICK, 118) for o in range(4)]
            drums += [(b0 + 1, SNARE, 112), (b0 + 3, SNARE, 112), (b0 + 1, CLAP, 90), (b0 + 3, CLAP, 90)]
            drums += [(b0 + o + .5, OHAT, 76) for o in range(4)]
            if bar in (23, 35):
                drums += [(b0 + 3, TOM_HI, 104), (b0 + 3.25, TOM_MID, 108), (b0 + 3.5, TOM_LO, 112), (b0 + 3.75, TOM_LO, 116)]
        if bar in (4, 12, 16, 24, 28, 32):
            drums.append((b0, CRASH, 102))
    lead = melody(s['lead'], 78)
    ks = dict(PLAY=[(16, 1), (48, 2), (64, 0), (96, 3), (112, 4)],      # BELL EP, BRASS, SYN LEAD, GLASS, FUZZ
              BASS=[(16, 0), (48, 2), (64, 3), (96, 2), (112, 3)],      # PULSE, SUB, DIRT BASS, SUB, DIRT BASS
              PAD=[(0, 2), (16, 1), (48, 0), (64, 3), (96, 2), (112, 3)],  # GLASS PAD, STRINGS, SUPERSAW, GRIT PAD, GLASS PAD, GRIT PAD
              ARP=[(0, 1), (64, 0), (112, 3)],                          # BELL, PLUCK, CRUSH
              LEAD=[(48, 2), (64, 3)],                                  # BRASS LEAD stabs, FUZZ LEAD
              KEYS=[(96, 1), (112, 3)],                                 # TINE, GRIT EP
              DRUMS=[(16, 1), (48, 0), (64, 3), (96, 2), (112, 3)])     # TIGHT, GATED, DIRT, BOOM, DIRT
    return dict(BASS=bass, PAD=pad, ARP=arp, LEAD=stabs + lead, KEYS=keys, DRUMS=drums, KS=ks)


# KIRAMEKI RUSH: arcade J-pop, fast and hard (EXP). The royal road (IV V iii vi) the genre leans on, a hook in the
# intro, a pre-chorus that climbs to the III chord (E major), a busy chorus, a run, the chorus again an octave up.
KIRAMEKI_TEXT = """
0: A5 0 .5 | C6 .5 .5 | G5 1 1 | F5 2 .5 | G5 2.5 .5 | A5 3 1
1: B5 0 .5 | G5 .5 .5 | D5 1 1 | G5 2 .5 | A5 2.5 .5 | B5 3 1
2: C6 0 .5 | B5 .5 .5 | G5 1 .5 | E5 1.5 .5 | G5 2 .5 | B5 2.5 .5 | E5 3 1
3: A5 0 1.5 | G5 1.5 .5 | E5 2 .5 | C5 2.5 1.5
4: E4 0 .5 | E4 .5 .5 | G4 1 .5 | C5 1.5 1 | B4 2.5 .5 | G4 3 1
5: D4 0 .5 | D4 .5 .5 | G4 1 .5 | B4 1.5 1 | A4 2.5 .5 | G4 3 .5 | D4 3.5 .5
6: E4 0 .5 | C4 .5 .5 | E4 1 .5 | A4 1.5 1 | G4 2.5 .5 | E4 3 1
7: G4 0 1.5 | E4 1.5 .5 | D4 2 .5 | E4 2.5 .5 | G4 3 .5 | B4 3.5 .5
8: C5 0 .5 | A4 .5 .5 | F4 1 .5 | A4 1.5 1 | G4 2.5 .5 | F4 3 1
9: E4 0 .5 | G4 .5 .5 | C5 1 1.5 | B4 2.5 .5 | A4 3 .5 | G4 3.5 .5
10: F4 0 .5 | E4 .5 .5 | D4 1 .5 | F4 1.5 .5 | A4 2 1 | C5 3 1
11: B4 0 2 | A4 2 .5 | G4 2.5 .5 | D4 3 1
12: A4 0 1 | A4 1 .5 | G4 1.5 .5 | A4 2 1 | C5 3 1
13: B4 0 1 | B4 1 .5 | A4 1.5 .5 | B4 2 1 | G4 3 1
14: G4 0 .5 | A4 .5 .5 | B4 1 .5 | C5 1.5 .5 | B4 2 .5 | A4 2.5 .5 | G4 3 .5 | E4 3.5 .5
15: B4 0 1.5 | A4 1.5 .5 | B4 2 .5 | E4 2.5 .5 | B4 3 1
16: A5 0 .5 | G5 .5 .5 | A5 1 .5 | C6 1.5 1 | A5 2.5 .5 | G5 3 .5 | F5 3.5 .5
17: G5 0 .5 | D5 .5 .5 | G5 1 .5 | B5 1.5 1 | A5 2.5 .5 | G5 3 .5 | D5 3.5 .5
18: E5 0 .5 | G5 .5 .5 | B5 1 .5 | C6 1.5 .5 | B5 2 .5 | G5 2.5 .5 | E5 3 .5 | G5 3.5 .5
19: A5+C6 0 1.5 | G5 1.5 .5 | E5 2 .5 | G5 2.5 .5 | A5 3 1
20: A5 0 .5 | G5 .5 .5 | A5 1 .5 | C6 1.5 1 | A5 2.5 .5 | C6 3 .5 | A5 3.5 .5
21: B5 0 .5 | A5 .5 .5 | G5 1 .5 | D5 1.5 .5 | G5 2 .5 | A5 2.5 .5 | B5 3 .5 | C6 3.5 .5
22: E5+G5+C6 0 2 | G5 2 .5 | A5 2.5 .5 | B5 3 .5 | C6 3.5 .5
23: C6 0 2 | G5 2 .5 | E5 2.5 .5 | C5 3 1
24: D5 0 .5 | F5 .5 .5 | A5 1 .5 | D5 1.5 .5 | F5 2 .5 | A5 2.5 .5 | C6 3 .5 | A5 3.5 .5
25: E5 0 .5 | G5 .5 .5 | B5 1 .5 | E5 1.5 .5 | G5 2 .5 | B5 2.5 .5 | C6 3 .5 | B5 3.5 .5
26: F5 0 .5 | A5 .5 .5 | C6 1 .5 | A5 1.5 .5 | F5+A5 2 1 | G5 3 .5 | A5 3.5 .5
27: G5+B5 0 1 | D5 1 .5 | G5 1.5 .5 | B5 2 .5 | A5 2.5 .5 | G5 3 1
36: C6+E6+G6 0 3"""


def kirameki_play():
    """the play track: as written, and its chorus (bars 17-24) again an octave up in bars 29-36"""
    notes = melody(KIRAMEKI_TEXT)
    return notes + [(t + 48, p + 12, ln, v) for t, p, ln, v in notes if 64 <= t < 96]


KIRAMEKI_RUSH = dict(
    file='kirameki-rush.mid', title='KIRAMEKI RUSH', bpm=174,
    chords=['F', 'G', 'Em', 'Am'] + ['C', 'G', 'Am', 'Em', 'F', 'C', 'Dm', 'G'] + ['F', 'G', 'Em', 'E']
           + ['F', 'G', 'Em', 'Am', 'F', 'G', 'C', 'C'] + ['Dm', 'Em', 'F', 'G'] + ['F', 'G', 'Em', 'Am', 'F', 'G', 'C', 'C']
           + ['C'],
    phrases=[(2, 3), (8, 9), (14, 15), (18, 19), (22, 23), (26, 27), (30, 31), (34, 35)],
    play=kirameki_play())


def arrange_kirameki_rush(s):
    """arcade J-pop at 174 BPM in C major: a glass pad and a pluck arp under the intro's hook, a verse on bell EP with EP
    stabs and pulse bass, a pre-chorus over four on the floor that climbs to E major, choruses with octave bass, a
    supersaw, a saw lead's long notes and sixteenth arps, a run over rising chords, the last chorus an octave up"""
    bass, pad, arp, keys, lead, drums = [], [], [], [], [], []
    bars = len(s['chords'])
    for bar in range(bars):
        last = bar == bars - 1
        intro, verse, pre = bar < 4, 4 <= bar < 12, 12 <= bar < 16
        chorus, run, final = 16 <= bar < 24, 24 <= bar < 28, 28 <= bar < bars - 1
        big = chorus or final
        for t, ch, ln in segments(s['chords'], bar):
            r = bass_root(ch)
            for p in voicing(ch, 55 if big or run else 52):
                pad.append((t, p, 4 if last else ln, 70 if big else 58))
            if last:
                bass.append((t, r, 3, 112))
            elif intro and bar < 2:
                bass.append((t, r, 3.8, 96))
            elif verse:
                bass += [(t + k * .5, r + (12 if k % 2 else 0), .4, 102 if k % 4 == 0 else 84) for k in range(8)]
            else:                                                       # the octave bass of the genre
                bass += [(t + k * .5, r + (12 if k % 2 else 0), .4, 112 if k % 2 == 0 else 94) for k in range(8)]
            tones = sorted(72 + iv % 12 for iv in CHORD[ch]) + [84 + CHORD[ch][0] % 12]
            if verse:
                arp += [(t + k * .5, tones[k % 4] - 12, .4, 54 if k % 4 == 0 else 44) for k in range(8)]
                keys += [(t + o, p, .3, 64) for o in (.5, 1.5, 2.5, 3.5) for p in voicing(ch, 60)]
            elif not last and not (intro and bar < 2):
                arp += [(t + k * .25, tones[k % 4], .2, 62 if k % 4 == 0 else 48) for k in range(16)]
            if big:
                top = voicing(ch, 64)
                lead += [(t, top[2], 1.9, 64), (t + 2, top[1], 1.9, 60)]
        b0 = bar * 4
        if last:
            drums += [(b0, KICK, 120), (b0, CRASH, 112)]
            continue
        if intro:
            if bar >= 2:
                drums += [(b0 + o, KICK, 112) for o in range(4)] + [(b0 + o + .5, OHAT, 70) for o in range(4)]
            if bar == 3:
                drums += [(b0 + 2 + k * .25, SNARE, 70 + k * 6) for k in range(8)]
            continue
        if verse:
            drums += [(b0, KICK, 116), (b0 + 1.5, KICK, 98), (b0 + 2, KICK, 112), (b0 + 1, SNARE, 106), (b0 + 3, SNARE, 106)]
            drums += [(b0 + k * .25, HAT, 66 if k % 2 == 0 else 40) for k in range(16)]
        elif pre:
            drums += [(b0 + o, KICK, 116) for o in range(4)] + [(b0 + 1, SNARE, 108), (b0 + 3, SNARE, 108)]
            drums += [(b0 + k * .5, HAT, 64) for k in range(8)]
            if bar == 15:
                drums += [(b0 + 2 + k * .25, SNARE, 84 + k * 5) for k in range(8)]
        else:                                                           # the choruses and the run: four on the floor
            drums += [(b0 + o, KICK, 118) for o in range(4)]
            drums += [(b0 + 1, SNARE, 112), (b0 + 3, SNARE, 112), (b0 + 1, CLAP, 92), (b0 + 3, CLAP, 92)]
            drums += [(b0 + o + .5, OHAT, 78) for o in range(4)]
            if run:
                drums += [(b0 + k * .25, HAT, 48) for k in range(16) if k % 2]
            if bar in (23, 27, 35):
                drums += [(b0 + 3, TOM_HI, 104), (b0 + 3.25, TOM_MID, 108), (b0 + 3.5, TOM_LO, 112), (b0 + 3.75, TOM_LO, 116)]
        if bar in (4, 12, 16, 24, 28, 32):
            drums.append((b0, CRASH, 104))
    ks = dict(PLAY=[(0, 0), (16, 1), (48, 3), (64, 0), (96, 2), (112, 0)],   # SYN LEAD, BELL EP, GLASS, SYN LEAD, BRASS, SYN LEAD
              BASS=[(0, 1), (16, 0), (48, 1)],                              # FM BASS, PULSE, FM BASS
              PAD=[(0, 2), (16, 1), (64, 0)],                               # GLASS PAD, STRINGS, SUPERSAW
              ARP=[(0, 0), (16, 1), (48, 0)],                               # PLUCK, BELL, PLUCK
              KEYS=[(16, 0)],                                               # FM EP
              LEAD=[(64, 0)],                                               # SAW LEAD
              DRUMS=[(0, 0), (16, 1), (48, 0)])                             # GATED, TIGHT, GATED
    return dict(BASS=bass, PAD=pad, ARP=arp, LEAD=lead, KEYS=keys, DRUMS=drums, KS=ks)


# YOZORA SPARK: arcade J-pop as KIRAMEKI RUSH, faster and harder (EXP), on the genre's best-loved progressions: the
# Komuro progression (vi IV V I) in the intro and the verse, "Just the Two of Us" (IV III7 vi, v I7) in the
# pre-chorus, the royal road (IV V iii vi) in the chorus, the last chorus a whole step up (C to D major: its melody
# keeps to D E G A B, so it stays on the white keys; the band has the F# and C#), and the arcade's cadence to end on,
# bVI bVII I (Bb C D). Sixteenth pairs on one key and runs make it harder.
YOZORA_TEXT = """
0: E5 0 .5 | A5 .5 .5 | B5 1 .5 | C6 1.5 .5 | B5 2 .5 | A5 2.5 .5 | E5 3 .5 | G5 3.5 .5
1: A5 0 .5 | F5 .5 .5 | A5 1 .5 | C6 1.5 1 | A5 2.5 .5 | G5 3 .5 | F5 3.5 .5
2: G5 0 .5 | B5 .5 .5 | D5 1 .5 | G5 1.5 .5 | B5 2 .25 | A5 2.25 .25 | G5 2.5 .5 | D5 3 1
3: E5+G5 0 1 | C6 1 .5 | B5 1.5 .5 | G5 2 .5 | E5 2.5 .5 | C5 3 1
4: A4 0 .5 | A4 .5 .25 | A4 .75 .25 | C5 1 .5 | B4 1.5 .5 | A4 2 .5 | E4 2.5 .5 | G4 3 .5 | A4 3.5 .5
5: F4 0 .5 | A4 .5 .5 | C5 1 1 | B4 2 .5 | A4 2.5 .5 | F4 3 1
6: G4 0 .5 | G4 .5 .25 | G4 .75 .25 | B4 1 .5 | A4 1.5 .5 | G4 2 .5 | D4 2.5 .5 | G4 3 1
7: E4 0 .5 | G4 .5 .5 | C5 1 1.5 | B4 2.5 .5 | C5 3 .5 | E4 3.5 .5
8: A4 0 .5 | C5 .5 .5 | E4 1 .5 | A4 1.5 .5 | C5 2 .5 | B4 2.5 .25 | A4 2.75 .25 | G4 3 1
9: F4 0 .5 | A4 .5 .5 | C5 1 1 | A4 2 .5 | F4 2.5 .5 | E4 3 1
10: G4 0 1 | B4 1 .5 | A4 1.5 .5 | G4 2 .5 | F4 2.5 .5 | E4 3 .5 | D4 3.5 .5
11: E4 0 .5 | B4 .5 .5 | E4 1 .5 | B4 1.5 .5 | D4 2 .5 | E4 2.5 .5 | B4 3 1
12: A4 0 .5 | C5 .5 .5 | E4 1 .5 | F4 1.5 .5 | A4 2 1 | C5 3 .5 | A4 3.5 .5
13: B4 0 1 | E4 1 .5 | B4 1.5 .5 | A4 2 .5 | B4 2.5 .5 | E4 3 1
14: C5 0 .5 | B4 .5 .5 | A4 1 .5 | E4 1.5 .5 | A4 2 .5 | B4 2.5 .5 | C5 3 1
15: G4 0 .5 | D4 .5 .5 | G4 1 1 | C5 2 .5 | E4 2.5 .5 | G4 3 1
16: A5+C6 0 .5 | A5 .5 .5 | G5 1 .5 | A5 1.5 .5 | C6 2 .5 | A5 2.5 .5 | G5 3 .5 | F5 3.5 .5
17: G5+B5 0 .5 | G5 .5 .5 | D5 1 .5 | G5 1.5 .5 | B5 2 .5 | A5 2.5 .25 | G5 2.75 .25 | D5 3 1
18: E5+G5 0 .5 | B5 .5 .5 | E5 1 .5 | G5 1.5 .5 | B5 2 .5 | C6 2.5 .5 | B5 3 .5 | G5 3.5 .5
19: A5+C6 0 1.5 | G5 1.5 .5 | A5 2 .5 | C6 2.5 .5 | E5 3 1
20: F5+A5 0 .5 | D5 .5 .5 | F5 1 .5 | A5 1.5 .5 | C6 2 .5 | A5 2.5 .5 | F5 3 .5 | D5 3.5 .5
21: G5+B5 0 .5 | D5 .5 .5 | G5 1 .5 | B5 1.5 .5 | A5 2 .25 | B5 2.25 .25 | C6 2.5 .5 | B5 3 .5 | G5 3.5 .5
22: E5+G5+C6 0 2 | G5 2 .5 | A5 2.5 .5 | B5 3 .5 | C6 3.5 .5
23: C6 0 1 | B5 1 .5 | G5 1.5 .5 | E5 2 .5 | D5 2.5 .5 | C5 3 1
24: D5 0 .25 | F5 .25 .25 | A5 .5 .5 | D5 1 .5 | A5 1.5 .5 | C6 2 .5 | A5 2.5 .5 | F5 3 1
25: E5 0 .25 | G5 .25 .25 | B5 .5 .5 | E5 1 .5 | B5 1.5 .5 | C6 2 .5 | B5 2.5 .5 | G5 3 1
26: F5+A5 0 .5 | C6 .5 .5 | A5 1 .5 | F5 1.5 .5 | A5 2 .5 | C6 2.5 .5 | A5 3 1
27: G5+B5 0 .5 | D5 .5 .5 | G5 1 .5 | B5 1.5 .5 | E5+A5 2 1
28: G6+B6 0 .5 | G6 .5 .5 | E6 1 .5 | G6 1.5 .5 | B6 2 .5 | G6 2.5 .5 | E6 3 .5 | D6 3.5 .5
29: E6+A6 0 .5 | E6 .5 .5 | A6 1 .5 | B6 1.5 .5 | A6 2 .25 | B6 2.25 .25 | A6 2.5 .5 | E6 3 1
30: A6 0 .5 | E6 .5 .5 | A6 1 .5 | B6 1.5 .5 | A6 2 1 | E6 3 1
31: D6+B6 0 1.5 | A6 1.5 .5 | B6 2 .5 | D6 2.5 .5 | E6 3 1
32: E6+G6 0 .5 | B6 .5 .5 | G6 1 .5 | E6 1.5 .5 | G6 2 .5 | B6 2.5 .5 | A6 3 .5 | G6 3.5 .5
33: E6+A6 0 .5 | B6 .5 .5 | A6 1 .5 | E6 1.5 .5 | A6 2 .25 | B6 2.25 .25 | A6 2.5 .5 | E6 3 .5 | G6 3.5 .5
34: D6+A6 0 2 | B6 2 .5 | A6 2.5 .5 | G6 3 .5 | E6 3.5 .5
35: D6 0 1 | E6 1 .5 | G6 1.5 .5 | A6 2 1 | B6 3 1
36: D6+F6 0 1 | F6 1 .5 | D6 1.5 .5 | E6+G6 2 1 | G6 3 .5 | A6 3.5 .5
37: D6+A6 0 3"""

YOZORA_SPARK = dict(
    file='yozora-spark.mid', title='YOZORA SPARK', bpm=180,
    chords=['Am', 'F', 'G', 'C'] + ['Am', 'F', 'G', 'C', 'Am', 'F', 'G', 'E'] + ['F', 'E', 'Am', 'Gm C']
           + ['F', 'G', 'Em', 'Am', 'Dm', 'G', 'C', 'C'] + ['Dm', 'Em', 'F', 'G A']
           + ['G', 'A', 'F#m', 'Bm', 'Em', 'A', 'D', 'D'] + ['Bb C', 'D'],
    phrases=[(2, 3), (8, 9), (14, 15), (18, 19), (22, 23), (26, 27), (30, 31), (34, 35)],
    play=YOZORA_TEXT)


def arrange_yozora_spark(s):
    """arcade J-pop at 180 BPM, as KIRAMEKI RUSH: a pluck arp and a glass pad under the intro's hook, a verse on bell EP
    with EP stabs and octave bass, a pre-chorus with a syncopated bass under "Just the Two of Us", choruses on four on
    the floor with a supersaw, a saw lead's long notes and sixteenth arps, a run, the last chorus a whole step up, the
    cadence bVI bVII I and a held D"""
    bass, pad, arp, keys, lead, drums = [], [], [], [], [], []
    bars = len(s['chords'])
    for bar in range(bars):
        end = bar >= bars - 2
        intro, verse, pre = bar < 4, 4 <= bar < 12, 12 <= bar < 16
        chorus, run, final = 16 <= bar < 24, 24 <= bar < 28, 28 <= bar < bars - 2
        big = chorus or final
        for t, ch, ln in segments(s['chords'], bar):
            r, n8, n16 = bass_root(ch), int(round(ln * 2)), int(round(ln * 4))
            for p in voicing(ch, 55 if big or run or end else 52):
                pad.append((t, p, ln if bar < bars - 1 else 4, 72 if big or end else 58))
            if bar == bars - 1:
                bass.append((t, r, 3, 114))
            elif intro and bar < 2:
                bass.append((t, r, ln - .2, 96))
            elif pre:                                                   # the syncopation of "Just the Two of Us"
                bass += [(t + o, r + (12 if o in (.75, 2.75) else 0), .35, 104 if o in (0, 2) else 90)
                         for o in (0, .75, 1.5, 2, 2.75, 3.5) if o < ln]
            else:                                                       # the octave bass
                bass += [(t + k * .5, r + (12 if k % 2 else 0), .4, 112 if k % 2 == 0 else 94) for k in range(n8)]
            tones = sorted(72 + iv % 12 for iv in CHORD[ch]) + [84 + CHORD[ch][0] % 12]
            if verse or pre:
                arp += [(t + k * .5, tones[k % 4] - 12, .4, 54 if k % 4 == 0 else 44) for k in range(n8)]
                keys += [(t + k + .5, p, .3, 64) for k in range(int(ln)) for p in voicing(ch, 60)]
            elif bar < bars - 1 and not (intro and bar < 2):
                arp += [(t + k * .25, tones[k % 4], .2, 62 if k % 4 == 0 else 48) for k in range(n16)]
            if big or end:
                top = voicing(ch, 64)
                lead += [(t, top[2], min(1.9, ln - .1), 64)] + ([(t + 2, top[1], 1.9, 60)] if ln >= 4 else [])
        b0 = bar * 4
        if bar == bars - 1:
            drums += [(b0, KICK, 122), (b0, CRASH, 114)]
            continue
        if intro:
            if bar >= 2:
                drums += [(b0 + o, KICK, 112) for o in range(4)] + [(b0 + o + .5, OHAT, 70) for o in range(4)]
            if bar == 3:
                drums += [(b0 + 2 + k * .25, SNARE, 70 + k * 6) for k in range(8)]
            continue
        if verse:
            drums += [(b0, KICK, 116), (b0 + 1.5, KICK, 98), (b0 + 2, KICK, 112), (b0 + 1, SNARE, 106), (b0 + 3, SNARE, 106)]
            drums += [(b0 + k * .25, HAT, 66 if k % 2 == 0 else 40) for k in range(16)]
        elif pre:
            drums += [(b0, KICK, 116), (b0 + .75, KICK, 96), (b0 + 2, KICK, 112), (b0 + 2.75, KICK, 96),
                      (b0 + 1, SNARE, 108), (b0 + 3, SNARE, 108)] + [(b0 + k * .5, HAT, 64) for k in range(8)]
            if bar == 15:
                drums += [(b0 + 2 + k * .25, SNARE, 84 + k * 5) for k in range(8)]
        else:                                                           # the choruses, the run, the cadence
            drums += [(b0 + o, KICK, 118) for o in range(4)]
            drums += [(b0 + 1, SNARE, 112), (b0 + 3, SNARE, 112), (b0 + 1, CLAP, 92), (b0 + 3, CLAP, 92)]
            drums += [(b0 + o + .5, OHAT, 78) for o in range(4)]
            if run:
                drums += [(b0 + k * .25, HAT, 48) for k in range(16) if k % 2]
            if bar in (23, 27, 35):
                drums += [(b0 + 3, TOM_HI, 104), (b0 + 3.25, TOM_MID, 108), (b0 + 3.5, TOM_LO, 112), (b0 + 3.75, TOM_LO, 116)]
        if bar in (4, 12, 16, 24, 28, 32, 36):
            drums.append((b0, CRASH, 104))
    ks = dict(PLAY=[(0, 0), (16, 1), (48, 3), (64, 0), (96, 2), (112, 0)],   # SYN LEAD, BELL EP, GLASS, SYN LEAD, BRASS, SYN LEAD
              BASS=[(0, 1)],                                                # FM BASS
              PAD=[(0, 2), (16, 1), (64, 0)],                               # GLASS PAD, STRINGS, SUPERSAW
              ARP=[(0, 0), (16, 1), (64, 0)],                               # PLUCK, BELL, PLUCK
              KEYS=[(16, 0)],                                               # FM EP
              LEAD=[(64, 0)],                                               # SAW LEAD
              DRUMS=[(0, 0), (16, 1), (48, 0)])                             # GATED, TIGHT, GATED
    return dict(BASS=bass, PAD=pad, ARP=arp, LEAD=lead, KEYS=keys, DRUMS=drums, KS=ks)


# TURBO NOIR: outrun after Kavinsky's night drives (an original song). A minor at 112 BPM: a robotic, staccato line over a
# pulsing sixteenth bass and a square sequence, a pre-chorus that hangs on E major, a chorus of long synth-brass notes
# over saw chords and a gated snare, a breakdown, the last chorus an octave up on the dirty bass.
TURBO_TEXT = """
0: A4 0 .5 | A4 1 .5 | C5 1.5 .5 | B4 2 1 | E4 3 1
1: A4 0 .5 | A4 1 .5 | C5 1.5 .5 | B4 2 .5 | A4 2.5 .5 | G4 3 1
2: F4 0 .5 | F4 1 .5 | A4 1.5 .5 | G4 2 1 | C4 3 1
3: F4 0 .5 | F4 1 .5 | A4 1.5 .5 | C5 2 1.5 | B4 3.5 .5
4: E4 0 .5 | A4 .5 .5 | E4 1 .5 | C5 1.5 .5 | B4 2 .5 | A4 2.5 .5 | E4 3 1
5: E4 0 .5 | A4 .5 .5 | E4 1 .5 | C5 1.5 .5 | B4 2 1 | G4 3 1
6: F4 0 .5 | A4 .5 .5 | F4 1 .5 | C5 1.5 .5 | B4 2 .5 | A4 2.5 .5 | F4 3 1
7: F4 0 .5 | A4 .5 .5 | F4 1 .5 | C5 1.5 .5 | A4 2 1.5 | E4 3.5 .5
8: G4 0 .5 | C5 .5 .5 | G4 1 .5 | E4 1.5 .5 | G4 2 .5 | A4 2.5 .5 | G4 3 1
9: E4 0 .5 | G4 .5 .5 | C5 1 1 | B4 2 .5 | C5 2.5 .5 | G4 3 1
10: D4 0 .5 | G4 .5 .5 | B4 1 .5 | G4 1.5 .5 | B4 2 .5 | A4 2.5 .5 | G4 3 1
11: B4 0 2 | A4 2 .5 | G4 2.5 .5 | D4 3 1
12: D4+F4 0 1 | A4 1 1 | F4 2 .5 | A4 2.5 .5 | C5 3 1
13: D4+A4 0 1.5 | C5 1.5 .5 | A4 2 1 | F4 3 1
14: E4+B4 0 1.5 | E4 1.5 .5 | B4 2 1 | A4 3 .5 | B4 3.5 .5
15: B4 0 2 | C5 2 .5 | B4 2.5 .5 | E4 3 1
16: A5 0 1.5 | E5 1.5 .5 | A5 2 .5 | C6 2.5 1.5
17: A5 0 1.5 | F5 1.5 .5 | A5 2 .5 | C6 2.5 .5 | B5 3 .5 | A5 3.5 .5
18: G5 0 1.5 | E5 1.5 .5 | G5 2 .5 | C6 2.5 1.5
19: B5 0 1 | A5 1 .5 | G5 1.5 .5 | D5 2 2
20: E5+A5 0 1.5 | C6 1.5 .5 | B5 2 .5 | A5 2.5 .5 | E5 3 1
21: F5+A5 0 1.5 | C6 1.5 .5 | A5 2 .5 | F5 2.5 .5 | A5 3 1
22: E5+B5 0 2 | C6 2 .5 | B5 2.5 .5 | A5 3 .5 | B5 3.5 .5
23: E5+B5 0 3
24: C6 0 2 | B5 2 1 | A5 3 1
25: E5 0 3
26: A5 0 2 | G5 2 1 | F5 3 1
27: F5+A5 0 2
36: E6+A6 0 3"""


def turbo_play():
    """the play track: as written, and its chorus (bars 17-24) again an octave up in bars 29-36"""
    notes = melody(TURBO_TEXT)
    return notes + [(t + 48, p + 12, ln, v) for t, p, ln, v in notes if 64 <= t < 96]


TURBO_NOIR = dict(
    file='turbo-noir.mid', title='TURBO NOIR', bpm=112,
    chords=['Am', 'Am', 'F', 'F'] + ['Am', 'Am', 'F', 'F', 'C', 'C', 'G', 'G'] + ['Dm', 'Dm', 'E', 'E']
           + ['Am', 'F', 'C', 'G', 'Am', 'F', 'E', 'E'] + ['Am', 'Am', 'F', 'F']
           + ['Am', 'F', 'C', 'G', 'Am', 'F', 'E', 'E'] + ['Am'],
    phrases=[(2, 3), (8, 9), (14, 15), (18, 19), (22, 23), (30, 31), (34, 35)],
    play=turbo_play())


def arrange_turbo_noir(s):
    """outrun at 112 BPM in A minor: a glass pad and a bell arp in the intro, a verse on a pulsing sixteenth bass and a
    square sequence over strings, brass stabs on the pre-chorus's E major, choruses on four on the floor with a gated
    snare, saw chords and octave bass, a breakdown on the pad and a kick, the last chorus on the dirty bass"""
    bass, pad, arp, lead, keys, drums = [], [], [], [], [], []
    bars = len(s['chords'])
    for bar in range(bars):
        last = bar == bars - 1
        intro, verse, pre = bar < 4, 4 <= bar < 12, 12 <= bar < 16
        chorus, brk, final = 16 <= bar < 24, 24 <= bar < 28, 28 <= bar < bars - 1
        big = chorus or final
        for t, ch, ln in segments(s['chords'], bar):
            r = bass_root(ch)
            for p in voicing(ch, 55 if big else 52):
                pad.append((t, p, 4 if last else ln, 74 if big else 62))
            tones = sorted(69 + (iv - 9) % 12 for iv in CHORD[ch]) + [81 + (CHORD[ch][0] - 9) % 12]
            if last:
                bass.append((t, r, 3.5, 114))
            elif intro:
                bass.append((t, r, 3.8, 90 if bar < 2 else 100))
                arp += [(t + k * .5, tones[k % 4], .45, 52 if k % 4 == 0 else 42) for k in range(8)]
            elif verse or pre:
                bass += [(t + k * .25, r, .2, 104 if k % 4 == 0 else 84) for k in range(16)]   # the pulse
                if verse:
                    arp += [(t + k * .25, tones[(k * 3) % 4] - 12, .2, 60 if k % 4 == 0 else 46) for k in range(16)]
                else:
                    lead += [(t + o, p, .6, 96) for o in (0, 1.5, 3) for p in voicing(ch, 60)]
            elif brk:
                bass.append((t, r, 3.8, 98))
            else:                                                       # the choruses: octave bass, a pluck sequence
                bass += [(t + k * .5, r + (12 if k % 2 else 0), .42, 114 if k % 2 == 0 else 96) for k in range(8)]
                arp += [(t + k * .25, tones[k % 4], .2, 58 if k % 4 == 0 else 44) for k in range(16)]
                if final:
                    top = voicing(ch, 64)
                    lead += [(t, top[2], 1.9, 62), (t + 2, top[1], 1.9, 58)]
        b0 = bar * 4
        if last:
            drums += [(b0, KICK, 122), (b0, CRASH, 112)]
            continue
        if intro:
            if bar >= 2:
                drums += [(b0, KICK, 110), (b0 + 2, KICK, 106)]
            if bar == 3:
                drums += [(b0 + 3 + k * .25, SNARE, 80 + k * 8) for k in range(4)]
            continue
        if verse or pre:
            drums += [(b0, KICK, 116), (b0 + 2, KICK, 112), (b0 + 2.5, KICK, 96), (b0 + 1, SNARE, 112), (b0 + 3, SNARE, 112)]
            drums += [(b0 + k * .5, HAT, 66 if k % 2 == 0 else 50) for k in range(8)]
            if bar == 15:
                drums += [(b0 + 2 + k * .25, SNARE, 84 + k * 5) for k in range(8)]
        elif brk:
            drums += [(b0, KICK, 112)]
            if bar == 27:
                drums += [(b0 + 2 + k * .25, SNARE, 70 + k * 7) for k in range(8)]
        else:                                                           # the choruses
            drums += [(b0 + o, KICK, 118) for o in range(4)] + [(b0 + 1, SNARE, 116), (b0 + 3, SNARE, 116)]
            drums += [(b0 + 1, CLAP, 90), (b0 + 3, CLAP, 90)] + [(b0 + k * .5, HAT, 70 if k % 2 else 56) for k in range(8)]
            if bar in (23, 35):
                drums += [(b0 + 3, TOM_HI, 104), (b0 + 3.25, TOM_MID, 108), (b0 + 3.5, TOM_LO, 112), (b0 + 3.75, TOM_LO, 116)]
        if bar in (4, 12, 16, 20, 24, 28, 32):
            drums.append((b0, CRASH, 104))
    ks = dict(PLAY=[(0, 0), (64, 2), (96, 3), (112, 2)],                   # SYN LEAD, BRASS, GLASS, BRASS
              BASS=[(0, 2), (16, 0), (64, 1), (96, 2), (112, 3)],          # SUB, PULSE, FM BASS, SUB, DIRT BASS
              PAD=[(0, 2), (16, 1), (64, 0), (96, 2), (112, 0)],           # GLASS PAD, STRINGS, SUPERSAW, GLASS PAD, SUPERSAW
              ARP=[(0, 1), (16, 2), (64, 0)],                              # BELL, SQUARE, PLUCK
              LEAD=[(48, 2), (112, 0)],                                    # BRASS LEAD stabs, SAW LEAD
              DRUMS=[(0, 0)])                                              # GATED
    return dict(BASS=bass, PAD=pad, ARP=arp, LEAD=lead, KEYS=keys, DRUMS=drums, KS=ks)


# DISCO VOLTAGE: French house after Daft Punk (an original song). 123 BPM, A minor with the dorian D major: four on the
# floor, a funky octave bass on the sixteenths, chord stabs on the offbeats, a hook that hops on the sixteenths, disco
# strings and long notes in the breakdown, then the hook again.
DISCO_TEXT = """
0: A4 0 .5 | A4 1 .5 | A4 2 .5 | G4 2.5 .5 | A4 3 1
1: A4 0 .5 | A4 1 .5 | B4 2 .5 | A4 2.5 .5 | E4 3 1
2: A4 0 .5 | C5 .75 .25 | A4 1 .5 | G4 1.5 .5 | E4 2.25 .25 | G4 2.5 .5 | A4 3 1
3: A4 0 .5 | B4 .75 .25 | A4 1 .5 | E4 1.5 .5 | D4 2.25 .25 | E4 2.5 .5 | A4 3 1
4: A4 0 .5 | C5 .75 .25 | A4 1 .5 | G4 1.5 .5 | E4 2.25 .25 | G4 2.5 .5 | A4 3 1
5: A4 0 .5 | B4 .75 .25 | A4 1 .5 | E4 1.5 .5 | D4 2.25 .25 | E4 2.5 .5 | A4 3 1
6: A4 0 .5 | C5 .75 .25 | A4 1 .5 | G4 1.5 .5 | E4 2.25 .25 | G4 2.5 .5 | A4 3 1
7: A4 0 .5 | B4 .75 .25 | A4 1 .5 | E4 1.5 .5 | B4 2 1 | C5 3 .5 | B4 3.5 .5
8: A4 0 .5 | C5 .75 .25 | A4 1 .5 | F4 1.5 .5 | C5 2.25 .25 | A4 2.5 .5 | F4 3 1
9: G4 0 .5 | B4 .75 .25 | G4 1 .5 | D4 1.5 .5 | B4 2.25 .25 | G4 2.5 .5 | A4 3 .5 | B4 3.5 .5
10: C5 0 1 | B4 1 .5 | A4 1.5 .5 | E4 2 .5 | G4 2.5 .5 | A4 3 1
11: A4 0 2 | E4 2 .5 | G4 2.5 .5 | A4 3 1
12: D4+F4 0 .5 | A4 .5 .5 | D4+F4 1.5 .5 | C5 2.5 .5 | A4 3 1
13: E4+G4 0 .5 | B4 .5 .5 | E4+G4 1.5 .5 | B4 2.5 .5 | G4 3 1
14: F4+A4 0 .5 | C5 .5 .5 | F4+A4 1.5 .5 | C5 2.5 .5 | A4 3 1
15: G4+B4 0 .5 | B4 .5 .5 | G4+B4 1.5 .5 | B4 2.5 .5 | G4 3 1
16: A5 0 .5 | C6 .75 .25 | A5 1 .5 | G5 1.5 .5 | E5 2.25 .25 | G5 2.5 .5 | A5 3 .5 | C6 3.5 .5
17: A5 0 .5 | B5 .75 .25 | A5 1 .5 | E5 1.5 .5 | D5 2.25 .25 | E5 2.5 .5 | A5 3 1
18: A5 0 .5 | C6 .75 .25 | A5 1 .5 | G5 1.5 .5 | E5 2.25 .25 | G5 2.5 .5 | A5 3 .5 | C6 3.5 .5
19: B5 0 .5 | A5 .5 .5 | E5 1 .5 | D5 1.5 .5 | E5 2 1 | A5 3 1
20: A5+C6 0 .5 | A5 .75 .25 | F5 1 .5 | C6 1.5 .5 | A5 2.25 .25 | F5 2.5 .5 | A5 3 1
21: G5+B5 0 .5 | G5 .75 .25 | D5 1 .5 | B5 1.5 .5 | G5 2.25 .25 | D5 2.5 .5 | G5 3 1
22: E5+B5 0 1.5 | D5 1.5 .5 | E5 2 1 | B5 3 1
23: B5 0 2 | A5 2 .5 | E5 2.5 .5 | B5 3 1
24: A5 0 2 | C6 2 2
25: A5 0 1 | G5 1 1 | F5 2 2
26: G5 0 2 | B5 2 2
27: B5 0 1 | A5 1 1 | G5 2 2
34: A5+C6 0 1.5 | G5 1.5 .5 | E5 2 .5 | G5 2.5 .5 | A5 3 1
35: A5 0 2 | C6 2 1 | A5 3 1
36: E5+A5 0 3"""


def disco_play():
    """the play track: as written, and the hook of bars 17-22 again in bars 29-34 (the drop)"""
    notes = melody(DISCO_TEXT)
    return notes + [(t + 48, p, ln, v) for t, p, ln, v in notes if 64 <= t < 88]


DISCO_VOLTAGE = dict(
    file='disco-voltage.mid', title='DISCO VOLTAGE', bpm=123,
    chords=['Am', 'D', 'Am', 'D'] + ['Am', 'D', 'Am', 'D', 'F', 'G', 'Am', 'Am'] + ['Dm', 'Em', 'F', 'G']
           + ['Am', 'D', 'Am', 'D', 'F', 'G', 'E', 'E'] + ['F', 'F', 'G', 'G']
           + ['Am', 'D', 'Am', 'D', 'F', 'G', 'Am', 'Am'] + ['Am'],
    phrases=[(2, 3), (6, 7), (10, 11), (14, 15), (18, 19), (22, 23), (30, 31), (34, 35)],
    play=disco_play())


def arrange_disco_voltage(s):
    """French house at 123 BPM: drums and the bass first, the hook over a funky octave bass on the sixteenths and EP
    stabs on the offbeats, a rising run on a pluck arp, the hook up an octave on a supersaw's stabs, a breakdown of
    disco strings and long notes with the kick out, and the drop"""
    bass, pad, arp, keys, lead, drums = [], [], [], [], [], []
    bars = len(s['chords'])
    groove = ((0, 0, .4), (.75, 12, .2), (1.5, 0, .4), (2.25, 0, .2), (2.5, 12, .4), (3.25, 0, .2), (3.5, 7, .4))
    for bar in range(bars):
        last = bar == bars - 1
        intro, a, b = bar < 4, 4 <= bar < 12, 12 <= bar < 16
        c, brk, drop = 16 <= bar < 24, 24 <= bar < 28, 28 <= bar < bars - 1
        for t, ch, ln in segments(s['chords'], bar):
            r = bass_root(ch)
            tones = sorted(69 + (iv - 9) % 12 for iv in CHORD[ch]) + [81 + (CHORD[ch][0] - 9) % 12]
            if last:
                bass.append((t, r, 3, 112))
                pad += [(t, p, 4, 72) for p in voicing(ch, 55)]
                continue
            if brk:
                pad += [(t, p, ln, 76) for p in voicing(ch, 57)]
                bass.append((t, r, ln - .2, 92))
                continue
            bass += [(t + o, r + iv, l, 112 if o in (0, 1.5) else 96) for o, iv, l in groove]   # the funk
            if not intro:
                stab = [(t + o, p, .22, 74) for o in (.5, 1.5, 2.5, 3.5) for p in voicing(ch, 60)]
                (pad if c or drop else keys).extend(stab)
            if b:
                arp += [(t + k * .25, tones[k % 4], .2, 56 if k % 4 == 0 else 44) for k in range(16)]
        b0 = bar * 4
        if last:
            drums += [(b0, KICK, 122), (b0, CRASH, 110)]
            continue
        if brk:
            drums += [(b0 + k * .5 + .5, HAT, 54) for k in range(0, 8, 2)]
            if bar == 27:
                drums += [(b0 + k * .25, SNARE, 60 + k * 4) for k in range(16)]
            continue
        drums += [(b0 + o, KICK, 118) for o in range(4)] + [(b0 + o + .5, OHAT, 74) for o in range(4)]
        drums += [(b0 + k * .25, HAT, 56 if k % 2 == 0 else 38) for k in range(16)]
        if not (intro and bar < 2):
            drums += [(b0 + 1, CLAP, 104), (b0 + 3, CLAP, 104), (b0 + 1, SNARE, 84), (b0 + 3, SNARE, 84)]
        if bar in (4, 16, 28):
            drums.append((b0, CRASH, 104))
    ks = dict(PLAY=[(0, 0), (64, 4), (96, 3), (112, 4)],                   # SYN LEAD, FUZZ, GLASS (the breakdown), FUZZ
              BASS=[(0, 1)],                                               # FM BASS
              PAD=[(0, 0), (96, 1), (112, 0)],                             # SUPERSAW stabs, STRINGS, SUPERSAW
              ARP=[(48, 0)],                                               # PLUCK
              KEYS=[(16, 0)],                                              # FM EP
              DRUMS=[(0, 1)])                                              # TIGHT
    return dict(BASS=bass, PAD=pad, ARP=arp, LEAD=lead, KEYS=keys, DRUMS=drums, KS=ks)


# ---------------------------------------------------------------- four songs for EASY and MED (the first review)
# Each has a sound of its own: a few parts picked for it, not all of them, and one voice for the player all through.

def copy_bars(notes, a, n, to, dp=0):
    """the notes of bars a .. a + n - 1 again from bar `to`, dp semitones up"""
    return [(t - a * 4 + to * 4, p + dp, ln, v) for t, p, ln, v in notes if a * 4 <= t < (a + n) * 4]


# VICTORY LAP: an anthem on brass and strings (an original song). 96 BPM in B flat (written in C, played 2 semitones
# down: `key`). A fanfare, a verse over the strings, a chorus for the whole band, a quiet bridge with a glockenspiel,
# the chorus again with the glockenspiel two octaves over the tune, and timpani to end on. EASY: long notes, one at a
# time, inside one octave.
VICTORY_TEXT = """
2: C4 0 2 | E4 2 1 | G4 3 1
3: A4 0 3 | G4 3 1
4: E4 0 2 | C4 2 1 | E4 3 1
5: D4 0 4
6: E4 0 2 | A4 2 1 | C5 3 1
7: C5 0 3 | A4 3 1
8: G4 0 2 | F4 2 1 | D4 3 1
9: G4 0 4
10: C5 0 3 | A4 3 1
11: G4 0 2 | E4 2 1 | G4 3 1
12: B4 0 2 | A4 2 1 | G4 3 1
13: A4 0 4
14: C5 0 3 | A4 3 1
15: G4 0 2 | E4 2 1 | C5 3 1
16: B4 0 2 | A4 2 1 | B4 3 1
17: C5 0 4
18: E4 0 2 | A4 2 2
19: C5 0 2 | A4 2 2
20: G4 0 2 | E4 2 2
21: D4 0 2 | G4 2 2"""


def victory_play():
    """the play track: as written, and its chorus (bars 11-18) again in bars 23-30"""
    notes = melody(VICTORY_TEXT)
    return notes + copy_bars(notes, 10, 8, 22)


VICTORY_LAP = dict(
    file='victory-lap.mid', title='VICTORY LAP', bpm=96, key=-2,
    chords=['C', 'G'] + ['C', 'F', 'C', 'G', 'Am', 'F', 'G', 'G'] + ['F', 'C', 'G', 'Am', 'F', 'C', 'G', 'C']
           + ['Am', 'F', 'C', 'G'] + ['F', 'C', 'G', 'Am', 'F', 'C', 'G', 'C'] + ['C'],
    phrases=[(2, 3), (6, 7), (10, 11), (14, 15), (18, 19), (22, 23), (26, 27)],
    play=victory_play())


def arrange_victory_lap(s):
    """brass and strings: a fanfare on BRASS LEAD over timpani (BOOM's toms), the verse on STRINGS over a SUB bass, the
    chorus with a marching snare and brass hits, the bridge on a glockenspiel (BELL), the last chorus with the
    glockenspiel two octaves over the tune and the brass hitting twice a bar"""
    bass, pad, arp, lead, drums = [], [], [], [], []
    tune = s['play']
    bars = len(s['chords'])
    for bar in range(bars):
        last = bar == bars - 1
        intro, verse, bridge, final = bar < 2, 2 <= bar < 10, 18 <= bar < 22, 22 <= bar < 30
        for t, ch, ln in segments(s['chords'], bar):
            r, v = bass_root(ch), voicing(ch, 55)                       # the strings: G3..F#4
            if last:
                pad += [(t, p, 4, 86) for p in v + [v[0] + 12]]
                bass.append((t, r, 4, 110))
                lead += [(t, p, 3.5, 92) for p in voicing(ch, 60)]
                continue
            if intro:
                pad += [(t, p, ln, 60 + bar * 8) for p in v]
                bass.append((t, r, ln - .1, 88))
            elif verse:
                pad += [(t, p, ln, 60 if bar < 6 else 66) for p in v]
                bass.append((t, r, ln - .1, 92))
            elif bridge:
                pad += [(t, p, ln, 56) for p in voicing(ch, 52)]
                bass.append((t, r, ln - .1, 84))
                g = voicing(ch, 79)                                     # the glockenspiel: G5..F#6
                arp += [(t + k, p, .9, 56 if k == 0 else 46) for k, p in enumerate(g + [g[0] + 12])]
            else:                                                       # the choruses
                pad += [(t, p, ln, 82 if final else 76) for p in v + [v[-1] + 12]]
                bass += [(t, r, 1.9, 104), (t + 2, r + 7, 1.9, 96)]
                hits = ((0, 1.4), (3, .8)) if final else ((0, 1.4),)
                lead += [(t + o, p, l, 80) for o, l in hits for p in voicing(ch, 60)]
        b0 = bar * 4
        if last:
            drums += [(b0, KICK, 118), (b0, CRASH, 108), (b0, TOM_LO, 112)]
            continue
        if intro:
            if bar == 0:
                drums += [(b0, TOM_LO, 104), (b0, CRASH, 92)]
            else:                                                       # a timpani roll into the verse
                drums += [(b0 + 2 + k * .25, TOM_LO if k < 4 else TOM_MID, 80 + k * 5) for k in range(8)]
            continue
        if verse:
            drums += [(b0, KICK, 88), (b0 + 2, KICK, 80)]
            if bar >= 6:
                drums += [(b0 + 1, SNARE, 70), (b0 + 3, SNARE, 74)]
            if bar == 9:
                drums += [(b0 + 2 + k * .25, SNARE, 70 + k * 5) for k in range(8)]   # the roll into the chorus
        elif bridge:
            drums.append((b0, KICK, 78))
            if bar == 21:
                drums += [(b0 + k * .25, SNARE, 50 + k * 4) for k in range(16)]
        else:
            drums += [(b0, KICK, 112), (b0 + 2, KICK, 104), (b0 + 1, SNARE, 104), (b0 + 3, SNARE, 104),
                      (b0 + 3.5, SNARE, 72), (b0 + 3.75, SNARE, 80)]   # the march's pick-up
            drums += [(b0 + k * .5, HAT, 60 if k % 2 == 0 else 50) for k in range(8)]
            if bar in (17, 29):
                drums += [(b0 + 3 + k * .25, (TOM_HI, TOM_MID, TOM_LO, TOM_LO)[k], 100 + k * 4) for k in range(4)]
        if bar in (2, 10, 14, 22, 26):
            drums.append((b0, CRASH, 100))
    lead += melody('''
0: G4 0 .67 | G4 .67 .33 | C5 1 1 | E5 2 2
1: D5 0 .67 | D5 .67 .33 | B4 1 1 | G4 2 2''', 88)                      # the fanfare
    arp += [(t, p + 24, min(ln, 1), 52) for t, p, ln, v in tune if 22 * 4 <= t < 30 * 4]
    ks = dict(PLAY=[(0, 2)], BASS=[(0, 2)], PAD=[(0, 1)], ARP=[(0, 1)], LEAD=[(0, 2)],   # BRASS, SUB, STRINGS, BELL,
              DRUMS=[(0, 2)])                                                           # BRASS LEAD, BOOM
    return dict(BASS=bass, PAD=pad, ARP=arp, LEAD=lead, DRUMS=drums, KS=ks)


# BUBBLE HOP: a bouncy platform-game tune (an original song). 132 BPM in C major, with a shuffle: the band's eighths
# swing (the second of a pair two thirds of a beat in). The tune bounces like a ball (a note, the same note again on
# the swung eighth, then a step away), bubbles on a pluck answer it, the chorus hops down and up the steps with the
# bubbles echoing each hop, and the second time round a square lead plays along an octave up. EASY: two or three short
# notes a bar inside one octave, and the band fills the rest.
BUBBLE_TEXT = """
2: G4 0 .4 | G4 .67 .3 | E4 1 1
3: A4 0 .4 | A4 .67 .3 | C5 1 1
4: A4 0 .4 | G4 .67 .3 | F4 1 1
5: G4 0 2
6: G4 0 .4 | G4 .67 .3 | E4 1 1
7: A4 0 .4 | A4 .67 .3 | C5 1 1
8: F4 0 .4 | A4 .67 .3 | C5 1 .5 | B4 2 1
9: C5 0 1.5
10: C5 0 .5 | A4 1 .5 | F4 2 .5
11: B4 0 .5 | G4 1 .5 | D4 2 .5
12: E4 0 .5 | G4 1 .5 | B4 2 .5
13: C5 0 2
14: C5 0 .5 | A4 1 .5 | F4 2 .5
15: B4 0 .5 | G4 1 .5 | D4 2 .5
16: E4 0 .5 | G4 .67 .3 | C5 1 1
17: C5 0 1.5"""


def bubble_play():
    """the play track: the bounce and the steps (bars 3-18), both again (bars 19-34), and a last note"""
    notes = melody(BUBBLE_TEXT)
    return notes + copy_bars(notes, 2, 16, 18) + melody('34: C5 0 1')


BUBBLE_HOP = dict(
    file='bubble-hop.mid', title='BUBBLE HOP', bpm=132,
    chords=['C', 'G'] + (['C', 'Am', 'F', 'G', 'C', 'Am', 'F G', 'C'] + ['F', 'G', 'Em', 'Am', 'F', 'G', 'C', 'C']) * 2 + ['C'],
    phrases=[(2, 3), (6, 7), (10, 11), (14, 15), (18, 19), (22, 23), (26, 27), (30, 31)],
    play=bubble_play())


def arrange_bubble_hop(s):
    """a shuffle: a bouncing PULSE bass (root, fifth, octave, fifth, and a swung step into the next chord), TINE on the
    backbeat, bubbles on PLUCK where the tune rests (a swung run up the chord after each bounce, the hops echoed an
    octave up in the chorus), dry drums (TIGHT) with swung hi-hats, and SQUARE LEAD with the tune an octave up the
    second time round"""
    bass, arp, keys, lead, drums = [], [], [], [], []
    tune = s['play']
    chords = s['chords']
    bars = len(chords)
    sw = (0, .67, 1, 1.67, 2, 2.67, 3, 3.67)                            # the shuffle's eighths in a bar
    for bar in range(bars):
        last = bar == bars - 1
        b0 = bar * 4
        notes = [n for n in tune if b0 <= n[0] < b0 + 4]
        for t, ch, ln in segments(chords, bar):
            r, tones = bass_root(ch), voicing(ch, 72)                  # the bubbles: C5..B5
            if last:
                bass.append((t, r, 2, 110))
                keys += [(t, p, 2.5, 66) for p in voicing(ch, 60)]
                arp += [(t + k / 3, p, .3 if k < 3 else 1.5, 72) for k, p in enumerate(tones + [tones[0] + 12])]
                continue
            steps = ((0, 0), (1, 7), (2, 12), (3, 7)) if ln == 4 else ((0, 0), (1, 7))
            bass += [(t + o, r + d, .35, 104 if o in (0, 2) else 88) for o, d in steps]
            keys += [(t + o, p, .3, 54) for o in ((1, 3) if ln == 4 else (1,)) for p in voicing(ch, 60)]
        if last:
            drums += [(b0, KICK, 118), (b0, CRASH, 104)]
            continue
        nxt = bass_root(chords[bar + 1].split()[0])
        bass.append((b0 + 3.67, nxt - 1, .25, 80))                     # the swung step into the next chord
        ch = chords[bar].split()[-1]
        tones = voicing(ch, 72)
        if bar < 2:                                                     # the intro: bubbles up the chord, twice
            arp += [(b0 + o, (tones + [tones[0] + 12])[k % 4] - 12 * (k < 4), .3, 50 + 3 * k) for k, o in enumerate(sw)]
        elif notes and max(n[0] for n in notes) < b0 + 2 and max(n[0] + n[2] for n in notes) <= b0 + 2.01:
            if (bar - 2) % 16 < 8:                                      # after a bounce: a swung run up the chord
                arp += [(b0 + o, p, .28, 60 + 4 * k) for k, (o, p) in enumerate(zip((2, 2.67, 3, 3.67), tones + [tones[0] + 12]))]
            else:                                                       # a rest in the chorus: the run down
                arp += [(b0 + o, p, .28, 64) for o, p in zip((2, 2.67, 3, 3.67), [tones[0] + 12] + tones[::-1])]
        elif (bar - 2) % 16 >= 8 and len(notes) == 3 and all(n[0] - b0 in (0, 1, 2) for n in notes):
            arp += [(b0 + 3 + k / 3, n[1] + 12, .25, 58) for k, n in enumerate(sorted(notes))]   # the hops echoed
        drums += [(b0, KICK, 108), (b0 + 2, KICK, 100), (b0 + 1, SNARE, 84), (b0 + 3, SNARE, 84)]
        drums += [(b0 + o, HAT, 62 if o == int(o) else 44) for o in sw]
        if bar >= 18:
            drums += [(b0 + 1, CLAP, 70), (b0 + 3, CLAP, 70)]
        if bar in (1, 9, 17, 25, 33):
            drums += [(b0 + 3 + k / 3, (TOM_HI, TOM_MID, TOM_LO)[k], 96) for k in range(3)]
        if bar in (10, 18, 26):                                          # (not at bar 3: over the light intro, the FM-1's
            drums.append((b0, CRASH, 96))                               # crash is brighter than the reference's)
    lead += [(t, p + 12, ln, 60) for t, p, ln, v in tune if t >= 18 * 4]   # the second time round
    ks = dict(PLAY=[(0, 3)], BASS=[(0, 0)], ARP=[(0, 0)], KEYS=[(0, 1)], LEAD=[(0, 1)], DRUMS=[(0, 1)])   # GLASS, PULSE,
    return dict(BASS=bass, ARP=arp, KEYS=keys, LEAD=lead, DRUMS=drums, KS=ks)       # PLUCK, TINE, SQUARE LEAD, TIGHT


# PIXEL PARADE: a chiptune march (an original song). 108 BPM in C major. The hook first on a square lead, a verse that
# climbs and comes home, a chorus that marches on repeated notes, both again with the square lead answering and then
# doubling the tune, and a jingle to end on. EASY: quarter and half notes, one at a time, inside one octave.
PIXEL_TEXT = """
4: C4 0 1 | E4 1 1 | G4 2 2
5: G4 0 1 | F4 1 1 | D4 2 2
6: C4 0 1 | E4 1 1 | G4 2 1 | C5 3 1
7: B4 0 2 | G4 2 2
8: A4 0 1 | B4 1 1 | C5 2 2
9: A4 0 1 | G4 1 1 | F4 2 2
10: D4 0 1 | E4 1 1 | F4 2 1 | D4 3 1
11: C4 0 4
12: A4 0 1 | A4 1 1 | C5 2 2
13: B4 0 1 | A4 1 1 | G4 2 2
14: G4 0 1 | G4 1 1 | C5 2 2
15: A4 0 1 | G4 1 1 | E4 2 2
16: A4 0 1 | A4 1 1 | C5 2 2
17: B4 0 1 | C5 1 1 | B4 2 1 | G4 3 1
18: C5 0 1 | G4 1 1 | E4 2 1 | G4 3 1
19: C5 0 4"""


def pixel_play():
    """the play track: the verse and the chorus as written (bars 5-20), and both again in bars 21-36"""
    notes = melody(PIXEL_TEXT)
    return notes + copy_bars(notes, 4, 16, 20)


PIXEL_PARADE = dict(
    file='pixel-parade.mid', title='PIXEL PARADE', bpm=108,
    chords=['F', 'G', 'C', 'Am'] + (['C', 'G', 'C', 'G', 'Am', 'F', 'G', 'C'] + ['F', 'G', 'C', 'Am', 'F', 'G', 'C', 'C']) * 2
           + ['C'],
    phrases=[(4, 5), (8, 9), (12, 13), (16, 17), (20, 21), (24, 25), (28, 29), (32, 33)],
    play=pixel_play())


def arrange_pixel_parade(s):
    """chiptune: a triangle bass (SUB) on the march's oom-pah, square arpeggios (SQUARE: eighths in the verse,
    sixteenths in the chorus), a square lead (SQUARE LEAD) with the hook in the intro, answers in the second verse and
    the tune an octave up in the last chorus, dry drums (TIGHT) with a parade's snare, and a jingle to end on"""
    bass, arp, lead, drums = [], [], [], []
    tune = s['play']
    bars = len(s['chords'])
    for bar in range(bars):
        last = bar == bars - 1
        chorus = 12 <= bar < 20 or 28 <= bar < 36
        for t, ch, ln in segments(s['chords'], bar):
            r, tones = bass_root(ch), voicing(ch, 72)                  # the arpeggio: C5..B5
            if last:
                bass.append((t, r, 2, 110))
                continue
            bass += [(t + k, r + (7 if k % 2 else 0), .45, 104 if k % 2 == 0 else 86) for k in range(int(ln))]
            if chorus:
                seq = tones + [tones[0] + 12]
                arp += [(t + k * .25, seq[k % 4], .2, 52 if k % 4 == 0 else 42) for k in range(int(ln * 4))]
            else:
                seq = (tones[0], tones[1], tones[2], tones[1])
                arp += [(t + k * .5, seq[k % 4], .4, 54 if k % 2 == 0 else 44) for k in range(int(ln * 2))]
        b0 = bar * 4
        if last:
            drums += [(b0, KICK, 118), (b0, CRASH, 106)]
            continue
        if bar < 2:                                                     # the parade's snare alone
            drums += [(b0 + o, SNARE, vel) for o, vel in ((0, 92), (1, 70), (1.5, 70), (2, 92), (3, 70), (3.25, 64),
                                                          (3.5, 76), (3.75, 84))]
            continue
        drums += [(b0, KICK, 110), (b0 + 2, KICK, 104), (b0 + 1, SNARE, 100), (b0 + 3, SNARE, 100)]
        drums += [(b0 + k * .5, HAT, 60 if k % 2 == 0 else 44) for k in range(8)]
        if bar in (3, 11, 19, 27, 35):
            drums += [(b0 + 2 + k * .25, SNARE, 70 + k * 5) for k in range(8)]   # a roll into the next part
        if bar in (4, 12, 20, 28):
            drums.append((b0, CRASH, 100))
    lead += [(t - 48, p + 12, ln, 84) for t, p, ln, v in tune if 12 * 4 <= t < 16 * 4]   # the hook, in the intro
    for t, p, ln, v in tune:                                            # the second verse: answers in the long notes
        if 20 * 4 <= t < 28 * 4 and t % 4 == 2 and ln >= 2:
            before = sorted(n for n in tune if t - 2 <= n[0] < t)
            lead += [(t + .5 + k * .5, n[1] + 12, .4, 66) for k, n in enumerate(before[:2])]
    lead += [(t, p + 12, ln, 70) for t, p, ln, v in tune if 28 * 4 <= t < 36 * 4]   # the last chorus: the tune doubled
    b = (bars - 1) * 4
    lead += [(b + k * .25, p, .22 if k < 3 else 1.5, 90) for k, p in enumerate((72, 76, 79, 84))]   # the jingle
    ks = dict(PLAY=[(0, 0)], BASS=[(0, 2)], ARP=[(0, 2)], LEAD=[(0, 1)], DRUMS=[(0, 1)])   # SYN LEAD, SUB (a triangle),
    return dict(BASS=bass, ARP=arp, LEAD=lead, DRUMS=drums, KS=ks)                         # SQUARE, SQUARE LEAD, TIGHT


# MANGO MOON: tropical pop (an original song). 104 BPM in G major (written in C, played 5 semitones down: `key`). A
# marimba figure from the first bar, a verse that swings down on the 3-3-2 of the tresillo, a chorus an octave up that
# skips on the sixteenths, a FREE SOLO over the marimba, and the chorus again. MED: syncopation, chords of two, hold
# notes, one octave shift.
MANGO_TEXT = """
4: C5 0 1.5 | B4 1.5 1.5 | G4 3 1
5: B4 0 1.5 | A4 1.5 1.5 | E4 3 1
6: A4 0 1.5 | G4 1.5 1.5 | E4 3 .5 | G4 3.5 .5
7: A4 0 3
8: C5 0 1.5 | B4 1.5 1.5 | G4 3 1
9: B4 0 1.5 | A4 1.5 1.5 | G4 3 1
10: E4 0 1.5 | G4 1.5 1.5 | A4 3 .5 | C5 3.5 .5
11: B4 0 2
12: A5 0 .75 | C6 .75 .75 | A5 1.5 1 | F5+A5 2.5 1.5
13: G5 0 .75 | C6 .75 .75 | G5 1.5 1 | E5+G5 2.5 1.5
14: D5 0 .75 | G5 .75 .75 | B5 1.5 1 | A5 2.5 .5 | G5 3 1
15: A5+C6 0 1.5 | G5 1.5 .5 | E5 2 .5 | G5 2.5 .5 | A5 3 1
16: A5 0 .75 | C6 .75 .75 | A5 1.5 1 | F5+A5 2.5 1.5
17: G5 0 .75 | C6 .75 .75 | G5 1.5 1 | E5+G5 2.5 1.5
18: D5 0 .75 | G5 .75 .75 | B5 1.5 1 | C6 2.5 .5 | B5 3 1
19: E5+C6 0 2.5"""


def mango_play():
    """the play track: as written, and its chorus (bars 13-20) again in bars 25-32, after the FREE SOLO"""
    notes = melody(MANGO_TEXT)
    return notes + copy_bars(notes, 12, 8, 24)


MANGO_MOON = dict(
    file='mango-moon.mid', title='MANGO MOON', bpm=104, key=-5,
    chords=['C', 'Em', 'Am', 'F'] + ['C', 'Em', 'Am', 'F', 'C', 'Em', 'Am', 'G'] + ['F', 'C', 'G', 'Am', 'F', 'C', 'G', 'C']
           + ['Am', 'F', 'C', 'G'] + ['F', 'C', 'G', 'Am', 'F', 'C', 'G', 'C'] + ['C'],
    phrases=[(4, 5), (8, 9), (12, 13), (16, 17), (24, 25), (28, 29)],
    solos=[(20, 23)],
    play=mango_play())


def arrange_mango_moon(s):
    """tropical: a marimba (BELL) on a skipping figure from the first bar, a bouncing FM BASS on the tresillo, TINE
    chords (warm halves in the verse, chopped on the offbeats in the chorus), a GLASS PAD under the chorus, and dry
    drums (TIGHT) with a rimshot on the tresillo, claps, and four on the floor in the chorus"""
    bass, pad, arp, keys, drums = [], [], [], [], []
    bars = len(s['chords'])
    for bar in range(bars):
        last = bar == bars - 1
        intro, verse, solo = bar < 4, 4 <= bar < 12, 20 <= bar < 24
        chorus = 12 <= bar < 20 or 24 <= bar < 32
        for t, ch, ln in segments(s['chords'], bar):
            r = bass_root(ch)
            a, b, c = voicing(ch, 60)
            if last:
                arp += [(t + k * .25, p, .3 if k < 3 else 2, 60) for k, p in enumerate((a, b, c, a + 12))]
                bass.append((t, r, 2, 100))
                keys += [(t, p, 3, 56) for p in voicing(ch, 55)]
                continue
            arp += [(t + o, p, .3, 66 if o in (0, 2) else 54) for o, p in ((0, a), (.75, c), (1.5, a + 12), (2, b), (2.75, c),
                                                                       (3.5, b))]
            if bar >= 2:
                bass += [(t + o, r + d, l, 104 if o in (0, 2) else 88) for o, d, l in ((0, 0, .6), (.75, 0, .5), (1.5, 7, .4),
                                                                                    (2, 0, .6), (2.75, 0, .5), (3.5, 12, .4))]
            if chorus:
                keys += [(t + o, p, .25, 54) for o in (.5, 1.5, 2.5, 3.5) for p in voicing(ch, 55)]
                pad += [(t, p, ln, 44) for p in voicing(ch, 64)]
            elif solo:
                keys += [(t, p, 3.8, 46) for p in voicing(ch, 55)]
            elif verse or bar >= 2:
                keys += [(t + o, p, 1.8, 48) for o in (0, 2) for p in voicing(ch, 55)]
        b0 = bar * 4
        if last:
            drums += [(b0, KICK, 112), (b0, CRASH, 96)]
            continue
        rim = [(b0 + o, 37, 64) for o in (.75, 1.5, 2.75, 3.5)]          # 37: a rimshot, on the tresillo
        if intro:
            drums += rim + ([(b0, KICK, 96), (b0 + 2, KICK, 92)] if bar >= 2 else [])
            continue
        if chorus:
            drums += rim + [(b0 + o, KICK, 106) for o in range(4)] + [(b0 + 1, CLAP, 96), (b0 + 3, CLAP, 96)]
            drums += [(b0 + o + .5, OHAT, 60) for o in range(4)] + [(b0 + k * .25, HAT, 36) for k in range(16) if k % 2]
        else:
            drums += rim + [(b0, KICK, 104), (b0 + 2, KICK, 100)] + [(b0 + o + .5, HAT, 54) for o in range(4)]
            if verse:
                drums += [(b0 + 1, CLAP, 80), (b0 + 3, CLAP, 80)]
        if bar == 11:
            drums += [(b0 + 2 + k * .25, 37, 60 + k * 6) for k in range(8)]
        if bar in (19, 31):
            drums += [(b0 + 3 + k * .25, (TOM_HI, TOM_MID, TOM_LO, TOM_LO)[k], 92 + k * 4) for k in range(4)]
        if bar in (12, 24):
            drums.append((b0, CRASH, 96))
    ks = dict(PLAY=[(0, 3)], BASS=[(0, 1)], PAD=[(0, 2)], ARP=[(0, 1)], KEYS=[(0, 1)], DRUMS=[(0, 1)])   # GLASS, FM BASS,
    return dict(BASS=bass, PAD=pad, ARP=arp, KEYS=keys, DRUMS=drums, KS=ks)       # GLASS PAD, BELL, TINE, TIGHT


# COMET RALLY: a race (an original song). 150 BPM in C major. The start lights first (three beeps and a high one), the
# band in at full speed, a verse that drives on the 3-3-2 over an octave bass, a chorus an octave up to shout along
# with, a FREE SOLO for the boost, the chorus again, and the beeps at the finish line. The player's voice is BRASS.
# MED: eighths and syncopation, chords of two, one octave shift.
COMET_TEXT = """
4: C5 0 .75 | G4 .75 .75 | E4 1.5 .5 | G4 2 1
5: A4 0 .75 | G4 .75 .75 | E4 1.5 .5 | C4 2 1
6: F4 0 .75 | A4 .75 .75 | C5 1.5 1.5
7: D4 0 .75 | G4 .75 .75 | B4 1.5 1.5
8: C5 0 .75 | G4 .75 .75 | E4 1.5 .5 | G4 2 1
9: A4 0 .75 | C5 .75 .75 | A4 1.5 .5 | G4 2 1
10: F4 0 .5 | A4 .5 .5 | C5 1 .5 | A4 1.5 .5 | F4 2 1
11: D4 0 .5 | G4 .5 .5 | B4 1 1
12: C6 0 .5 | C6 .5 .5 | A5 1 1.5 | F5 3 .5
13: B5 0 .5 | B5 .5 .5 | G5 1 1.5 | D5 3 .5
14: G5 0 .5 | G5 .5 .5 | E5 1 1 | G5 2 .5 | B5 2.5 1
15: A5+C6 0 2
16: C6 0 .5 | C6 .5 .5 | A5 1 1.5 | F5 3 .5
17: B5 0 .5 | B5 .5 .5 | G5 1 1 | A5 2 .5 | B5 2.5 .5
18: C6 0 1 | G5 1 .5 | E5 1.5 .5 | C5 2 1
19: E5+G5 0 1"""


def comet_play():
    """the play track: as written, and the chorus (bars 13-20) again in bars 25-32, after the FREE SOLO"""
    notes = melody(COMET_TEXT)
    return notes + copy_bars(notes, 12, 8, 24)


COMET_RALLY = dict(
    file='comet-rally.mid', title='COMET RALLY', bpm=150,
    chords=['C', 'C', 'C', 'G'] + ['C', 'Am', 'F', 'G', 'C', 'Am', 'F', 'G'] + ['F', 'G', 'Em', 'Am', 'F', 'G', 'C', 'C']
           + ['C', 'Bb', 'F', 'G'] + ['F', 'G', 'Em', 'Am', 'F', 'G', 'C', 'C'] + ['C'],
    phrases=[(4, 5), (8, 9), (12, 13), (16, 17), (24, 25), (28, 29)],
    solos=[(20, 23)],
    play=comet_play())


def arrange_comet_rally(s):
    """a race: the start lights on SAW LEAD over an engine (the bass revving up), then an FM BASS on driving octaves,
    gated drums (GATED), SAW LEAD hits where the verse's phrases end, a SUPERSAW and a SQUARE arpeggio on the
    sixteenths in the chorus and the boost, and the beeps again at the finish"""
    bass, pad, arp, lead, drums = [], [], [], [], []
    bars = len(s['chords'])
    for bar in range(bars):
        last = bar == bars - 1
        b0 = bar * 4
        verse, solo = 4 <= bar < 12, 20 <= bar < 24
        chorus = 12 <= bar < 20 or 24 <= bar < 32
        for t, ch, ln in segments(s['chords'], bar):
            r, tones = bass_root(ch), voicing(ch, 72)                  # the arpeggio: C5..B5
            if last:
                bass.append((t, r, 2, 112))
                pad += [(t, p, 3, 70) for p in voicing(ch, 60)]
                continue
            if bar < 2:                                                 # the engine, revving up
                bass += [(t + k * .25, r, .2, 40 + bar * 24 + k) for k in range(16)]
                continue
            bass += [(t + k * .5, r + (12 if k % 2 else 0), .4, 106 if k % 2 == 0 else 92) for k in range(8)]
            if chorus or solo:
                pad += [(t, p, ln - .05, 54 if chorus else 48) for p in voicing(ch, 60)]
                seq = tones + [tones[0] + 12]
                arp += [(t + k * .25, seq[k % 4], .2, 50 if k % 4 == 0 else 40) for k in range(16)]
            if verse and bar % 2 == 1:                                  # hits where a phrase ends
                lead += [(t + o, p, .3, 78) for o in (3, 3.5) for p in voicing(ch, 64)]
        if last:
            drums += [(b0, KICK, 120), (b0, CRASH, 110)]
            continue
        if bar < 2:
            if bar == 1:
                drums += [(b0 + 2 + k * .25, SNARE, 60 + k * 7) for k in range(8)]
            continue
        if chorus or solo:
            drums += [(b0 + o, KICK, 112) for o in range(4)] + [(b0 + 1, SNARE, 106), (b0 + 3, SNARE, 106)]
            drums += [(b0 + 1, CLAP, 90), (b0 + 3, CLAP, 90)] + [(b0 + o + .5, OHAT, 62) for o in range(4)]
            if solo:
                drums += [(b0 + k * .25, HAT, 40) for k in range(16) if k % 2]
        else:
            drums += [(b0, KICK, 110), (b0 + 2, KICK, 104), (b0 + 2.5, KICK, 90), (b0 + 1, SNARE, 104), (b0 + 3, SNARE, 104)]
            drums += [(b0 + k * .5, HAT, 60 if k % 2 == 0 else 46) for k in range(8)]
        if bar in (11, 19, 23, 31):
            drums += [(b0 + 3 + k * .25, (TOM_HI, TOM_HI, TOM_MID, TOM_LO)[k], 100 + k * 4) for k in range(4)]
        if bar in (2, 4, 12, 20, 24):
            drums.append((b0, CRASH, 104))
    lead += melody('''
0: C5 0 .3 | C5 2 .3
1: C5 0 .3 | C6 2 2''', 92)                                            # the start lights
    e = (bars - 1) * 4
    lead += [(e + o, p, ln, 92) for o, p, ln in ((0, 72, .3), (.5, 72, .3), (1, 84, 2))]   # and the finish
    ks = dict(PLAY=[(0, 2)], BASS=[(0, 1)], PAD=[(0, 0)], ARP=[(0, 2)], LEAD=[(0, 0)], DRUMS=[(0, 0)])   # BRASS, FM BASS,
    return dict(BASS=bass, PAD=pad, ARP=arp, LEAD=lead, DRUMS=drums, KS=ks)  # SUPERSAW, SQUARE, SAW LEAD, GATED


# GHOST PARTY: a haunted dance (an original song). 124 BPM in E minor (written in A minor, played 5 semitones down:
# `key`), on the chords that walk down to the dominant, Am G F E. An organ, a theremin, a walking bass and a surf
# guitar's fuzz for the player. A verse that tiptoes on the eighths and sighs on F to E, a chorus to sing, a bridge of
# "boo!" stabs under the theremin, and the last chorus an octave up. MED: eighths, chords of two, two octave shifts.
GHOST_TEXT = """
4: A4 0 .5 | E4 .5 .5 | A4 1 .5 | E4 1.5 .5 | C5 2 1 | B4 3 1
5: G4 0 .5 | D4 .5 .5 | G4 1 .5 | D4 1.5 .5 | B4 2 1 | A4 3 1
6: F4 0 .5 | C4 .5 .5 | F4 1 .5 | C4 1.5 .5 | A4 2 1 | G4 3 1
7: F4 0 1 | E4 1 3
8: A4 0 .5 | E4 .5 .5 | A4 1 .5 | E4 1.5 .5 | C5 2 1 | B4 3 1
9: G4 0 .5 | D4 .5 .5 | G4 1 .5 | D4 1.5 .5 | B4 2 1 | C5 3 1
10: A4 0 1 | G4 1 1 | F4 2 1 | A4 3 1
11: F4 0 1 | E4 1 2 | B4 3 1
12: C5 0 2 | A4 2 1 | C5 3 1
13: B4 0 2 | G4 2 1 | B4 3 1
14: A4+C5 0 2 | E4 2 1 | A4 3 1
15: A4 0 3
16: C5 0 2 | A4 2 1 | C5 3 1
17: B4 0 1 | C5 1 1 | B4 2 1 | G4 3 1
18: F4 0 1 | E4 1 3
19: E4+B4 0 1
20: A4+C5 0 1
21: G4+B4 0 1
22: F4+A4 0 1
23: B4 0 1 | F4 2 1 | E4 3 1"""


def ghost_play():
    """the play track: as written; the verse again in bars 25-32 (its last bar without the step up), the chorus an
    octave up in bars 33-40, and a last chord"""
    notes = melody(GHOST_TEXT)
    return (notes + copy_bars(notes, 4, 7, 24) + melody('31: F4 0 1 | E4 1 2') + copy_bars(notes, 12, 8, 32, 12)
            + melody('40: A5+C6 0 3'))


GHOST_PARTY = dict(
    file='ghost-party.mid', title='GHOST PARTY', bpm=124, key=-5,
    chords=['Am', 'Am', 'F', 'E'] + ['Am', 'G', 'F', 'E'] * 2 + ['F', 'G', 'Am', 'Am', 'F', 'G', 'E', 'E'] + ['Am', 'G', 'F', 'E']
           + ['Am', 'G', 'F', 'E'] * 2 + ['F', 'G', 'Am', 'Am', 'F', 'G', 'E', 'E'] + ['Am'],
    phrases=[(4, 5), (8, 9), (12, 13), (16, 17), (24, 25), (28, 29), (32, 33), (36, 37)],
    play=ghost_play())


def arrange_ghost_party(s):
    """a haunted dance: an ORGAN (a tremolo in the intro, stabs on the offbeats in the verse, held in the chorus), a
    walking FM BASS, a theremin (SQUARE LEAD and its vibrato) wailing in the intro and the bridge, and dry drums
    (TIGHT) with jungle toms; the player's voice is FUZZ, a surf guitar's"""
    bass, keys, lead, drums = [], [], [], []
    bars = len(s['chords'])
    for bar in range(bars):
        last = bar == bars - 1
        intro, bridge = bar < 4, 20 <= bar < 24
        verse = 4 <= bar < 12 or 24 <= bar < 32
        chorus = 12 <= bar < 20 or 32 <= bar < 40
        for t, ch, ln in segments(s['chords'], bar):
            r, v = bass_root(ch), voicing(ch, 57)                       # the organ: A3..G#4
            if last:
                keys += [(t, p, 4, 74) for p in v + [v[0] + 12]]
                bass.append((t, r, 3, 108))
                continue
            if intro:
                keys += [(t + k * .5, p, .45, 58 if k % 2 == 0 else 50) for k in range(int(ln * 2)) for p in v]
            elif verse:
                keys += [(t + o, p, .3, 66) for o in (.5, 1.5, 2.5, 3.5) for p in v]
            elif chorus:
                keys += [(t, p, ln - .1, 62) for p in v + [v[0] + 12]]
            else:
                keys += [(t, p, ln - .1, 50) for p in v]
            if bar < 2:
                continue
            if bridge:
                bass.append((t, r, ln - .2, 96))
            else:
                bass += [(t + k, r + d, .8, 104 if k % 2 == 0 else 90) for k, d in enumerate((0, 7, 12, 7))]
        b0 = bar * 4
        if last:
            drums += [(b0, KICK, 120), (b0, CRASH, 110), (b0, TOM_LO, 110)]
            continue
        jungle = [(b0 + o, TOM_LO if lo else TOM_MID, 96 if o in (0, 2) else 80) for o, lo in ((0, 1), (.75, 1), (1.5, 0),
                                                                                             (2, 1), (2.75, 1), (3.5, 0))]
        if intro or bridge:
            drums += (jungle if bar >= 2 else []) + ([(b0, KICK, 100)] if bridge else [])
            continue
        drums += [(b0, KICK, 110), (b0 + 2, KICK, 104), (b0 + 2.5, KICK, 90), (b0 + 1, SNARE, 104), (b0 + 3, SNARE, 104)]
        if chorus:
            drums += [(b0 + o + .5, OHAT, 62) for o in range(4)] + [(b0 + o, HAT, 54) for o in range(4)]
        else:
            drums += [(b0 + k * .5, HAT, 58 if k % 2 == 0 else 44) for k in range(8)]
        if bar in (11, 19, 31, 39):
            drums += [(b0 + 3 + k * .25, (TOM_HI, TOM_MID, TOM_LO, TOM_LO)[k], 100 + k * 4) for k in range(4)]
        if bar in (4, 12, 24, 32):
            drums.append((b0, CRASH, 104))
    lead += melody('''
0: E5 0 4
1: F5 0 1 | E5 1 3
2: A5 0 4
3: G#5 0 2 | E5 2 2
20: E5 0 4
21: D5 0 2 | B4 2 2
22: C5 0 4
23: B4 0 2 | G#4 2 2''', 76)                                            # the theremin
    ks = dict(PLAY=[(0, 4)], BASS=[(0, 1)], KEYS=[(0, 2)], LEAD=[(0, 1)], DRUMS=[(0, 1)])   # FUZZ, FM BASS, ORGAN,
    return dict(BASS=bass, KEYS=keys, LEAD=lead, DRUMS=drums, KS=ks)                       # SQUARE LEAD, TIGHT


# ---------------------------------------------------------------- a standard MIDI file, format 1

def vlq(n):
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    return bytes(reversed(out))


def chunk(tag, data):
    return tag + struct.pack('>I', len(data)) + data


def mtrk(name, events):
    """events: (tick, order, bytes); note-offs (order 0) before CCs (1) before note-ons (2) on the same tick"""
    evs = [(0, -1, b'\xff\x03' + vlq(len(name)) + name.encode('ascii'))] + sorted(events, key=lambda e: (e[0], e[1]))
    out, last = b'', 0
    for tick, _, data in evs:
        out += vlq(tick - last) + data
        last = tick
    return chunk(b'MTrk', out + b'\x00\xff\x2f\x00')


def note_events(ch, notes, drum=False):
    evs = []
    for t, p, ln, v in notes:
        on, off = round(t * PPQ), round((t + (ln if not drum else .125)) * PPQ)
        evs += [(on, 2, bytes([0x90 | ch, p, v])), (off, 0, bytes([0x80 | ch, p, 0]))]
    return evs


def keyswitch_events(ch, switches):
    """a keyswitch is a short note 0-11, sorted before the notes on the same tick"""
    evs = []
    for beat, index in switches:
        tick = round(beat * PPQ)
        evs += [(tick, 1, bytes([0x90 | ch, index, 100])), (tick + PPQ // 8, 0, bytes([0x80 | ch, index, 0]))]
    return evs


def write_song(s, parts):
    us = round(60_000_000 / s['bpm'])
    conductor = [(0, 0, b'\xff\x51\x03' + us.to_bytes(3, 'big')), (0, 0, b'\xff\x58\x04\x04\x02\x18\x08')]
    if s.get('level'):                    # (D13: the level comes from the notes; a LEVEL marker only to override them)
        mark = ('LEVEL ' + s['level']).encode('ascii')
        conductor.append((0, 0, b'\xff\x06' + vlq(len(mark)) + mark))
    tracks = [mtrk(s['title'], conductor)]
    k = s.get('key', 0)                   # (written in C or A minor, played `key` semitones away; the drums stay)
    tune = s['play'] if isinstance(s['play'], list) else melody(s['play'])
    play = note_events(CH['PLAY'], [(t, p + k, ln, v) for t, p, ln, v in tune])
    play += note_events(CH['PLAY'], [(a * 4, OP_NOTE, (b - a + 1) * 4, 100) for a, b in s['phrases']])   # OP phrases: B-1, held
    play += note_events(CH['PLAY'], [(a * 4, SOLO_NOTE, (b - a + 1) * 4, 100) for a, b in s.get('solos', [])])   # FREE SOLO: A#-1, held
    ks = parts.get('KS', {})
    tracks.append(mtrk('PLAY', play + keyswitch_events(CH['PLAY'], ks.get('PLAY', []))))
    for name in ('BASS', 'PAD', 'ARP', 'LEAD', 'KEYS', 'DRUMS'):
        if parts.get(name):
            drum = name == 'DRUMS'
            notes = [(t, p, .125, v) for t, p, v in parts[name]] if drum else [(t, p + k, ln, v) for t, p, ln, v in parts[name]]
            tracks.append(mtrk(name, note_events(CH[name], notes, drum) + keyswitch_events(CH[name], ks.get(name, []))))
    return chunk(b'MThd', struct.pack('>HHH', 1, len(tracks), PPQ)) + b''.join(tracks)


def main():
    os.makedirs(os.path.join(HERE, 'songs'), exist_ok=True)
    files = []
    for s, arrange in ((FIRST_LIGHT, arrange_first_light), (VICTORY_LAP, arrange_victory_lap),     # the list: from the
                       (BUBBLE_HOP, arrange_bubble_hop), (PIXEL_PARADE, arrange_pixel_parade),      # easiest songs to
                       (CHROME_HORIZON, arrange_chrome_horizon), (MANGO_MOON, arrange_mango_moon),  # the hardest (D21,
                       (COMET_RALLY, arrange_comet_rally), (NEON_CARRIER, arrange_neon_carrier),    # D22)
                       (GHOST_PARTY, arrange_ghost_party), (TURBO_NOIR, arrange_turbo_noir),
                       (ENGINE_TOUR, arrange_engine_tour), (DISCO_VOLTAGE, arrange_disco_voltage),
                       (KIRAMEKI_RUSH, arrange_kirameki_rush), (YOZORA_SPARK, arrange_yozora_spark)):
        data = write_song(s, arrange(s))
        with open(os.path.join(HERE, 'songs', s['file']), 'wb') as f:
            f.write(data)
        files.append({'file': s['file'], 'data': base64.b64encode(data).decode()})
        print(f"songs/{s['file']}: {len(data)} bytes")
    ref = os.path.join(HERE, 'reference', 'vavehero.html')
    html = open(ref, encoding='utf-8').read()
    block = '/*@SONGS*/window.VAVEHERO_SONGS = ' + json.dumps(files) + ';/*SONGS@*/'
    new, n = re.subn(r'/\*@SONGS\*/.*?/\*SONGS@\*/', lambda m: block, html, flags=re.S)
    if n != 1:
        raise SystemExit('reference/vavehero.html has no songs block (/*@SONGS*/ ... /*SONGS@*/)')
    if new != html:
        open(ref, 'w', encoding='utf-8').write(new)
        print('reference/vavehero.html: songs block updated')


if __name__ == '__main__':
    main()
