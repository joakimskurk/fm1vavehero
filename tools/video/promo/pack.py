# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Joakim (joakimskurk)
"""takes/NAME/f-NNNNN.ppm (240 x 240) -> takes/NAME/NNNNN.png, the .ppm gone"""
import sys, glob, os
from multiprocessing import Pool
from PIL import Image
def one(f):
    n = f.rsplit('-', 1)[1][:5]; Image.open(f).save(os.path.join(os.path.dirname(f), n + '.png'), compress_level=1); os.remove(f)
if __name__ == '__main__':
    for d in sys.argv[1:]:
        with Pool(4) as p: p.map(one, glob.glob(d + '/f-*.ppm'), chunksize=64)
