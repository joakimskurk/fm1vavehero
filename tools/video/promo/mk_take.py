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
    W = [7, 9, 11, 12, 14, 16, 18, 19, 21, 23, 24, 26]           # C4 D E F G A B C5 D E F G5
    run = [(0,0),(.5,2),(1,4),(1.5,7),(2,9),(2.5,7),(3,4),(3.25,5),(3.5,4),(3.75,2),
           (4,6),(4.5,4),(5,6),(5.5,8),(6,10),(6.5,8),(7,6),(7.25,7),(7.5,8),(7.75,9),
           (8,10),(8.5,9),(9,7),(9.5,5),(10,3),(10.5,5),(11,7),(11.25,8),(11.5,9),(11.75,10),
           (12,11),(12.25,9),(12.5,8),(12.75,7),(13,9),(13.25,8),(13.5,6),(13.75,4),(14,6),(14.5,8),(15,4)]
    for i, (b, k) in enumerate(run):
        on = beat0 + 512 / 44.1 + (80 + b) * 400; nxt = run[i + 1][0] if i + 1 < len(run) else b + .75
        ev += [(round(on), 1, W[k]), (round(on + (nxt - b) * 400 * .85), 0, W[k])]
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
