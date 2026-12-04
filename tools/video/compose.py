#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Joakim (joakimskurk)
"""The video's frames and sound (tools/video/make_video.sh): fm1-emu's take, unchanged, laid out at 1280 x 720.
The FM-1's screen (each snapshot, twice its size, pixel for pixel) over its keyboard and four of its buttons; their
LEDs as fm1-emu measured them between two snapshots (each LED's share of the time lit: fully lit is 1/11, the
matrix's columns), the keys and buttons down as the key script pressed them; the sound is the take's own.

  python3 tools/video/compose.py WORK KEYS WAV WAV_END_MS TITLE LEVEL VERSION OUT.mp4 [POSTER.jpg@MS]

WORK is fm1-emu's work/ (lcd_MS.bmp and leds.txt, a line per snapshot), KEYS the key script, WAV the take's sound
and WAV_END_MS when the take ended (its --ms): the sound's last sample. The video starts with the first lit screen.
POSTER: the frame nearest MS, also as a picture (the video's poster on the site)."""
import re
import subprocess
import sys
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent.parent
W, H, FPS = 1280, 720, 30
LANE = ['#2ee6c8', '#3fc1ff', '#5b9bff', '#8b7dff', '#b86cff', '#ff5fc8', '#ff7a59', '#ffb43d']   # the game's
LAYOUT = [7, 9, 11, 12, 14, 16, 18, 19]          # lane -> key: C4..C5 (kf_game.h KG_LAYOUT, as a fresh FM-1 starts)
WHITE = [0, 2, 4, 6, 7, 9, 11, 12, 14, 16, 18, 19, 21, 23, 24, 26]   # the white keys among the 27, F3..G5
BLACK = [1, 3, 5, 8, 10, 13, 15, 17, 20, 22, 25]
BTN = {'OCTDN': 0, 'OCTUP': 1, 'FX': 2, 'PLAY': 12}   # fm1-emu's key ids: their LEDs
LABEL = {'OCTDN': 'OCT−', 'OCTUP': 'OCT+', 'FX': 'FX', 'PLAY': 'PLAY'}
FONTS = '/usr/share/fonts/opentype/inter/'


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def font(name, size):
    try:
        return ImageFont.truetype(FONTS + name, size)
    except OSError:
        return ImageFont.load_default(size)


def presses(path):
    """the key script's presses: (from, to, name) in ms; a button is down 150 ms (fm1-emu's)"""
    out = []
    for it in Path(path).read_text().strip().split(','):
        when, what = it.split(':', 1)
        if what.lower().startswith('enc'):
            continue
        a, _, b = when.partition('-')
        out.append((int(a), int(b) if b else int(a) + 150, what.upper()))
    return out


def background(title, level, version):
    """the night sky, the screen's frame and glow, the logo, the words"""
    bg = Image.new('RGB', (W, H))
    d = ImageDraw.Draw(bg)
    top, mid, bot = rgb('#07021a'), rgb('#2a0c50'), rgb('#0c041e')
    for y in range(H):
        a, b, f = (top, mid, y / 470) if y < 470 else (mid, bot, (y - 470) / (H - 470))
        d.line([(0, y), (W, y)], fill=tuple(round(a[i] + (b[i] - a[i]) * f) for i in range(3)))
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rectangle([394, 16, 886, 508], fill=rgb('#ff4fd8') + (120,))
    glow = glow.filter(ImageFilter.GaussianBlur(18))
    bg.paste(glow, (0, 0), glow)
    d = ImageDraw.Draw(bg)
    d.rectangle([397, 19, 882, 504], fill=(0, 0, 0), outline=rgb('#47226f'), width=2)
    logo = Image.open(ROOT / 'assets/vavehero-logo.png').convert('RGBA')
    logo = logo.resize((330, round(logo.height * 330 / logo.width)), Image.LANCZOS)
    bg.paste(logo, (36, 120), logo)
    big, small = font('Inter-SemiBold.otf', 22), font('Inter-Regular.otf', 18)
    y = 134 + logo.height
    d.text((40, y), 'A rhythm game for the', font=small, fill=rgb('#a58ccc'))
    d.text((40, y + 24), 'M-VAVE FM-1', font=big, fill=rgb('#f4eefa'))
    d.text((912, 150), title, font=big, fill=rgb('#f4eefa'))
    d.text((912, 178), f'{level} · played on the keys', font=small, fill=rgb('#a58ccc'))
    for i, ln in enumerate(["The FM-1's own screen, sound", 'and key LEDs, recorded in the', 'fm1-emu emulator from the',
                            f'{version} release package.']):
        d.text((912, 236 + 23 * i), ln, font=small, fill=rgb('#a58ccc'))
    return bg


def main(work, keys, wav, wav_end_ms, title, level, version, out, poster=None):
    work = Path(work)
    leds = {}
    for ln in (work / 'leds.txt').read_text().splitlines():
        p = ln.split()
        leds[int(p[0])] = [float(x) for x in p[1:]]
    ts = sorted(leds)
    while ts and Image.open(work / f'lcd_{ts[0]}.bmp').convert('L').getextrema()[1] < 16:
        ts.pop(0)                                # (the screen still dark: the FM-1 starting)
    full_k = max(v for l in leds.values() for v in l[14:41]) or 1.0
    full_b = max(l[i] for l in leds.values() for i in BTN.values()) or 1.0
    down = presses(keys)
    bg = background(title, level, version)
    KW, KX, KY, KH, BW, BH = 56, (W - 16 * 56) // 2, 530, 168, 34, 102
    xs = {k: KX + i * KW for i, k in enumerate(WHITE)}
    xs.update({k: KX + (WHITE.index(k - 1) + 1) * KW - BW // 2 - 2 for k in BLACK})
    lane_of = {k: i for i, k in enumerate(LAYOUT)}
    boxes = {'OCTDN': (36, 560, 150, 610), 'OCTUP': (36, 626, 150, 676), 'FX': (W - 150, 560, W - 36, 610),
             'PLAY': (W - 150, 626, W - 36, 676)}
    fb = font('Inter-SemiBold.otf', 17)
    with wave.open(wav) as w:
        a0 = wav_end_ms - w.getnframes() * 1000 / w.getframerate()   # the ms of the sound's first sample
    dur = len(ts) / FPS
    off = a0 - ts[0]
    shift = f'adelay={round(off)}|{round(off)},' if off > 0 else f'atrim=start={-off / 1000:.4f},asetpts=PTS-STARTPTS,'
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                           '-r', str(FPS), '-i', '-', '-i', wav, '-map', '0:v', '-map', '1:a', '-t', f'{dur:.3f}',
                           '-vf', f'fade=in:0:9,fade=out:{len(ts) - 18}:18',
                           '-af', shift + f'afade=in:st=0:d=0.3,afade=out:st={dur - 0.6:.2f}:d=0.6',
                           '-c:v', 'libx264', '-preset', 'slow', '-crf', '24', '-tune', 'animation', '-pix_fmt', 'yuv420p',
                           '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', str(out)], stdin=subprocess.PIPE)
    pt = min(ts, key=lambda t: abs(t - poster[1])) if poster else None
    for t in ts:
        fr = bg.copy()
        fr.paste(Image.open(work / f'lcd_{t}.bmp').convert('RGB').resize((480, 480), Image.NEAREST), (400, 22))
        lay, gl = Image.new('RGBA', (W, H), (0, 0, 0, 0)), Image.new('RGBA', (W, H), (0, 0, 0, 0))
        dl, dg = ImageDraw.Draw(lay), ImageDraw.Draw(gl)
        led = leds[t]
        for k in WHITE + BLACK:                  # (the black keys over the white)
            black, x = k in BLACK, xs[k]
            w, h = (BW, BH) if black else (KW - 4, KH)
            on = any(a <= t < b for a, b, n in down if n == f'N{k}')
            col = rgb(LANE[lane_of[k]]) if k in lane_of else rgb('#f4eefa')
            dy = 3 if on else 0
            dl.rounded_rectangle([x + 2, KY + dy, x + w, KY + h + dy], radius=6, width=2,
                                 fill=col + (255,) if on else (18, 6, 31, 255) if black else (34, 16, 62, 255),
                                 outline=col + (255,) if on else (71, 34, 111, 255))
            if k in lane_of and not on:          # the lane's colour at the key's foot
                dl.rounded_rectangle([x + 8, KY + h - 9, x + w - 6, KY + h - 5], radius=2, fill=col + (150,))
            lv = min(1.0, led[14 + k] / full_k) ** 0.4
            if lv > 0.05:
                cx, cy = x + 2 + w // 2, KY + dy + (h - 22 if black else h - 40)
                a = round(255 * lv)
                dg.ellipse([cx - 24, cy - 16, cx + 24, cy + 16], fill=(255, 225, 245, a))
                dl.rounded_rectangle([cx - 13, cy - 5, cx + 13, cy + 5], radius=5, fill=(255, 250, 255, max(a, 70)))
        for name, (x0, y0, x1, y1) in boxes.items():
            on = any(a <= t < b for a, b, n in down if n == name)
            lv = min(1.0, led[BTN[name]] / full_b) ** 0.4
            dy = 3 if on else 0
            dl.rounded_rectangle([x0, y0 + dy, x1, y1 + dy], radius=8, width=2, outline=(71, 34, 111, 255),
                                 fill=(255, 79, 216, 255) if on else (34, 16, 62, 255))
            if lv > 0.05:
                dg.rounded_rectangle([x0 - 4, y0 - 4 + dy, x1 + 4, y1 + 4 + dy], radius=10, fill=(255, 179, 71, round(200 * lv)))
                dl.rounded_rectangle([x0 + 10, y0 + 8 + dy, x0 + 26, y0 + 14 + dy], radius=3, fill=(255, 200, 120, 255))
            tw = dl.textlength(LABEL[name], font=fb)
            dl.text(((x0 + x1 - tw) / 2, y0 + 14 + dy), LABEL[name], font=fb,
                    fill=(26, 4, 48, 255) if on else (244, 238, 250, 255))
        gl = gl.filter(ImageFilter.GaussianBlur(8))
        fr.paste(gl, (0, 0), gl)
        fr.paste(lay, (0, 0), lay)
        ff.stdin.write(fr.tobytes())
        if poster and t == pt:
            fr.save(poster[0], quality=88, optimize=True)
    ff.stdin.close()
    if ff.wait():
        sys.exit('compose: ffmpeg failed')
    print(f'compose: {out}: {len(ts)} frames from {ts[0]} ms, {dur:.1f} s, the sound from {a0:.0f} ms')


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) not in (8, 9) or not re.fullmatch(r'\d+', a[3]) or (len(a) == 9 and not re.fullmatch(r'.+@\d+', a[8])):
        sys.exit(__doc__)
    main(a[0], a[1], a[2], int(a[3]), a[4], a[5], a[6], a[7], (a[8].rsplit('@', 1)[0], int(a[8].rsplit('@', 1)[1])) if len(a) == 9 else None)
