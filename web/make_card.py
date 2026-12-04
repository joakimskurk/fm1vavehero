#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Joakim (joakimskurk)
"""The Firmware Hub's card picture (docs/screens/card.png, named in fmhub.json): the firmware's title screen, pixel for
pixel at twice its size (480 x 480: the hub wants a square PNG of 240 to 1024 pixels, 300 KB at most), without the
version in its top right corner (the host build's "vdev"; the hub shows the release's own).

  python3 web/make_card.py [SPLASH.png] [OUT.png]

SPLASH is a 240 x 240 picture of the title screen from the host build (tests/run_host.sh), by default
docs/screens/fw-splash.png."""
import os
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
VER_BOX = (203, 0, 238, 14)                       # the version's letters and their outline (x0, y0, x1, y1)


def main(splash, out):
    im = Image.open(splash).convert("RGB")
    if im.size != (240, 240):
        raise SystemExit(f"{splash}: {im.size[0]} x {im.size[1]}, not the screen's 240 x 240")
    px = im.load()
    x0, y0, x1, y1 = VER_BOX
    for y in range(y0, y1):                       # the sky behind it: each row's colour just left of the letters
        c = px[x0 - 4, y]
        for x in range(x0, x1):
            px[x, y] = c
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
