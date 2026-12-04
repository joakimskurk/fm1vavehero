#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Joakim (joakimskurk)
"""The Firmware Hub's card picture (docs/screens/card.png, named in fmhub.json): the firmware's title screen, pixel for
pixel at twice its size (480 x 480: the hub wants a square PNG of 240 to 1024 pixels, 300 KB at most), without its
top row: FX DEMO (a hint for the FM-1, not for a picture) and the version (the host build's "vdev"; the hub shows the
release's own). Under them is the splash art, as the firmware has it (firmware/gen/kf_splash.h), pixel for pixel.

  python3 web/make_card.py [SPLASH.png] [OUT.png]

SPLASH is a 240 x 240 picture of the title screen from the host build (tests/run_host.sh), by default
docs/screens/fw-splash.png."""
import os
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
TOP = 14                                          # the top row's words (FX DEMO, the version) and their outline


def without_top_row(im):
    """the screen without FX DEMO and the version: the rows they are in, as the splash art has them. The firmware
    copies the art (KF_SPLASH, RGB565 byte-swapped as the canvas keeps it) to the top of the screen and writes the two
    words over it; nothing else is drawn there. The colours as the host build's screenshots have them
    (c * 255 / max)."""
    t = (ROOT / "firmware/gen/kf_splash.h").read_text()
    w = int(re.search(r"#define KF_SPLASH_W (\d+)u", t).group(1))
    body = re.search(r"KF_SPLASH\[\d+\] = \{(.*?)\};", t, re.S).group(1)
    art = [int(v) for v in body.split(",") if v.strip()]
    if w != 240 or len(art) < 240 * TOP:
        raise SystemExit("firmware/gen/kf_splash.h: not the 240-wide splash art")
    im = im.copy()
    px = im.load()
    for y in range(TOP):
        for x in range(240):
            c = art[y * 240 + x]
            c = ((c & 0xFF) << 8) | (c >> 8)
            px[x, y] = ((c >> 11) * 255 // 31, ((c >> 5) & 63) * 255 // 63, (c & 31) * 255 // 31)
    return im


def main(splash, out):
    im = Image.open(splash).convert("RGB")
    if im.size != (240, 240):
        raise SystemExit(f"{splash}: {im.size[0]} x {im.size[1]}, not the screen's 240 x 240")
    im = without_top_row(im)
    im.resize((480, 480), Image.NEAREST).save(out, optimize=True)
    size = os.path.getsize(out)
    if size > 300 * 1024:
        raise SystemExit(f"{out}: {size} B, over the hub's 300 KB")
    print(f"card: {out} (480 x 480, {size} B)")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) > 2 or any(x.startswith("-") for x in a):
        sys.exit(__doc__)
    main(a[0] if a else ROOT / "docs/screens/fw-splash.png", a[1] if len(a) > 1 else ROOT / "docs/screens/card.png")
