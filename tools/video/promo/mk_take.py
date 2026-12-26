# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Joakim (joakimskurk)
"""A take: a song played on the keys by the script of tools/video/video_keys.c, in the host build of the firmware.
   mk_take.py NAME SONG_INDEX FPS [END_MS_AFTER_RESULTS]"""
import re, subprocess, sys, os
name, song, fps = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); tail = int(sys.argv[4]) if len(sys.argv) > 4 else 5000
os.makedirs(f'takes/{name}', exist_ok=True)
head = ['300 btn 12'] + ([f'500 enc 0 {song}'] if song else []) + ['1000 btn 12']
open('cal.txt', 'w').write('\n'.join(head + ['3000 end']) + '\n')
r = subprocess.run(['./take', 'takes/cal', 'cal.txt'], capture_output=True, text=True)
t0, fpt, af, am = map(int, re.search(r'CAL t0=(\d+) fpt=(\d+) au_frames=(\d+) au_ms=(\d+)', r.stderr).groups())
k = subprocess.run(['./keys', str(song), str(t0), str(fpt), str(af), str(am)], capture_output=True, text=True)
print(k.stderr.strip()); end = int(re.search(r'results at about (\d+) ms', k.stderr).group(1))
ev = []
for w in k.stdout.strip().split(','):
    t, what = w.split(':')
    if what[0] == 'n': a, b = map(int, t.split('-')); n = int(what[1:]); ev += [(a, 1, n), (b, 0, n)]
    else: ev.append((int(t), 2, {'OCTDN': 0, 'OCTUP': 1, 'FX': 2}[what]))
beat0 = am + ((t0 - af) / 44.1)
if name == 'comet':
    N = dict(C4=7, D4=9, E4=11, F4=12, G4=14, A4=16, Bb4=17, B4=18, C5=19, D5=21, E5=23, F5=24, G5=26)   # its keys
    run = [(float(o), N[n]) for bar in (                         # over the solo's chords: a Bb, not a B, in the second bar
        '0 C4  .5 E4  1 G4  1.5 C5  2 E5  2.5 C5  3 G4  3.25 A4  3.5 G4  3.75 E4',                      # C
        '4 F4  4.5 Bb4  5 D5  5.5 Bb4  6 F5  6.5 D5  7 Bb4  7.25 C5  7.5 D5  7.75 C5',                  # Bb
        '8 A4  8.5 C5  9 F5  9.5 C5  10 A4  10.5 F4  11 A4  11.25 C5  11.5 D5  11.75 F5',               # F
        '12 G5  12.5 D5  12.75 B4  13 D5  13.25 B4  13.5 A4  13.75 G4  14 B4  14.5 D5  15 G5')          # G
        for o, n in zip(bar.split()[::2], bar.split()[1::2])]
    for i, (b, k) in enumerate(run):
        on = beat0 + 512 / 44.1 + (80 + b) * 400; nxt = run[i + 1][0] if i + 1 < len(run) else b + .75
        ev += [(round(on), 1, k), (round(on + (nxt - b) * 400 * .85), 0, k)]
out, held = list(head), {}
for t, kind, n in sorted(ev):
    if kind == 2: out.append(f'{t} btn {n}'); continue
    held[n] = held.get(n, 0) + (1 if kind else -1)
    out.append(f'{t} keys {sum(1 << i for i, c in held.items() if c > 0):#x}')
out.append(f'{end + tail} end'); out = sorted(out, key=lambda l: int(l.split()[0]))
open(f'takes/{name}.txt', 'w').write('\n'.join(out) + '\n')
r = subprocess.run(['./take', f'takes/{name}/f', f'takes/{name}.txt', str(fps)], capture_output=True, text=True)
beat0 = am + ((t0 - af) / 44.1)                      # the host's ms when beat 0 is rendered into the WAV
print('beat 0 rendered at ms', round(beat0, 1), 'bpm', round(44100 * 60 / (96 * fpt / 65536), 3), 'end', end + tail)
import json
json.dump({'beat0_ms': beat0, 'beat0_frame': t0, 'bpm': 44100 * 60 / (96 * fpt / 65536), 'fps': fps}, open(f'takes/{name}/info.json', 'w'))
