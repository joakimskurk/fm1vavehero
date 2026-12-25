# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Joakim (joakimskurk)
"""The film's sound: the FM-1's own output of the take, cut as the film is, with a few hits and risers of our own under the cuts"""
import json, wave, numpy as np
SR = 44100; BAR = 1.6; EDIT = [(0, 0, 4), (4, 4, 3), (7, 11, 1), (8, 12, 12), (20, 24, 9)]; END = 47.2
w = wave.open('takes/comet/f.wav'); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2) / 32768; B0 = json.load(open('takes/comet/info.json'))['beat0_frame']
o = np.zeros((int(END * SR), 2)); F = int(.006 * SR)
for f, s, n in EDIT:
    a = int(f * BAR * SR) - (F if f else 0); b = min(len(o), int((f + n) * BAR * SR)); k = B0 + int(s * BAR * SR) - (F if f else 0); g = x[k:k + b - a].copy()
    if f: g[:F] *= np.linspace(0, 1, F)[:, None]
    if b < len(o): g[-F:] *= np.linspace(1, 0, F)[:, None]
    o[a:a + len(g)] += g
rng = np.random.default_rng(7)
def lp(v, fc):                                       # a one-pole low-pass whose corner may move
    y = np.zeros_like(v); z = 0.; a = 1 - np.exp(-2 * np.pi * np.broadcast_to(fc, v.shape) / SR)
    for i in range(len(v)): z += a[i] * (v[i] - z); y[i] = z
    return y
def add(t, v, g, pan=0.):
    i = int(t * SR); 
    if i < 0: v = v[-i:]; i = 0
    v = v[:len(o) - i]; o[i:i + len(v), 0] += v * g * (1 - max(0, pan)); o[i:i + len(v), 1] += v * g * (1 + min(0, pan))
def boom(d=1.4, f0=110, f1=34):
    t = np.arange(int(d * SR)) / SR; f = f1 + (f0 - f1) * np.exp(-t * 16); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 3.4) + .35 * lp(rng.standard_normal(len(t)), 900) * np.exp(-t * 9)
def riser(d):
    t = np.linspace(0, 1, int(d * SR)); n = rng.standard_normal(len(t)); y = lp(n, 300 + 9000 * t ** 2.2); y -= lp(y, 150 + 2500 * t ** 2); return y * t ** 2.6
def whoosh(d=.34):
    t = np.linspace(0, 1, int(d * SR)); n = rng.standard_normal(len(t)); y = lp(n, 400 + 6000 * np.sin(np.pi * t * .8) ** 2); y -= lp(y, 300); return y * np.sin(np.pi * t ** 1.8) ** 2
def zap(p):
    t = np.arange(int(.22 * SR)) / SR; f = p * (1 + 2.2 * np.exp(-t * 34)); return np.sin(2 * np.pi * np.cumsum(f) / SR + 1.4 * np.exp(-t * 20) * np.sin(4 * np.pi * np.cumsum(f) / SR)) * np.exp(-t * 17)
add(2.4, riser(.8), .24); add(3.2, boom(2.2), .55)
for i in range(3): add(i * .8, boom(.7, 90, 42), .34)
add(11.2 - .9, riser(.9), .16); add(12.8 + 14 * .4, boom(1.2), .38); add(12.8, boom(.8), .3)
for b in (4, 5, 6, 7): add(b * BAR - .24, whoosh(), .22, (-1) ** b * .5)
for i in range(6): add(19.2 + (i + 1) * .4, zap([660, 740, 880, 990, 1110, 1320][i]), .16, (-1) ** i * .4); add(19.2 + (i + 1) * .4 - .3, whoosh(.36), .14, (-1) ** i * .6)
add(25.6 - 1.2, riser(1.2), .2); add(25.6, boom(1.6), .42); add(32 - 1.0, riser(1.0), .22); add(32, boom(1.0), .36); add(38.4 - .8, riser(.8), .24); add(38.4, boom(1.4), .42); add(44.8 + .4, boom(1.8), .4)
fo = int(.7 * SR); o[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.5
o = np.tanh(o / np.abs(o).max() * 1.35); o /= np.abs(o).max() * 1.05
v = wave.open('film.wav', 'wb'); v.setnchannels(2); v.setsampwidth(2); v.setframerate(SR); v.writeframes((o * 32767).astype('<i2').tobytes())
