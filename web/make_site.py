#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""VaveHero's site (GitHub Pages): its page, its installer in the browser, the firmware, the game in the browser.

  index.html                    web/index.html with fm1pkg.js, fm1ota.js (SLOOP's, unchanged), vhsong.js (your own
                                songs, D20: tools/vhsong.mjs web) and the metadata inlined: the installer (Web MIDI,
                                Chrome or Edge), your songs on the FM-1 (shown from release 0.6 on, SONGS_FROM, and
                                in every dev build), the number of built-in songs (eight before 0.6). Four tabs in
                                one page (D23): Home, Install, My songs, How to play (web/cheat.html's sheet)
  firmware/vavehero-VER.fwsc    the package the page installs (its SHA-256 in the page: a damaged download is
                                never offered)
  play.html                     the reference (reference/vavehero.html): the game in the browser, no FM-1 needed
  cheat.html                    the cheat sheet (web/cheat.html): the keys, the buttons, the scoring (fmhub.json's "cheat")
  screens/                      the pictures (assets/vavehero-logo.png, docs/screens, the link preview web/og.png)
                                and the videos (docs/video: the film from tools/video/promo, a song played from
                                tools/video/make_video.sh)
  .nojekyll                     (served as it is)

  python3 web/make_site.py build/vavehero.fwsc VERSION OUT_DIR [--dev]

--dev: the test page (CI puts it at /dev/: the branch's newest build, for trying it on your own FM-1 before a
release): a banner that says so, and kept out of search engines. Nothing links to it.

The package must be a VaveHero one: its identity FM-1_95N (a release FM-1_955, D24; 0.6 was FM-1_956), its Felucca
update loader in it (which the installer talks to). Made after FM-1 Clock's web/make_site.py, itself after SLOOP's (Copyright (C) 2026 Leo Kuroshita
(@kurogedelic), Hügelton Instruments; isod89).
"""
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BLOCKS, BLK, KEEP = 20, 0x30, 0x2F
SONGS_FROM = (0, 6)                                 # the first release with your own songs (D20), and fourteen built-in songs (D21, D22)
OLD_NSONG = 8                                       # the built-in songs before it
WORDS = {8: "eight", 9: "nine", 10: "ten", 11: "eleven", 12: "twelve", 13: "thirteen", 14: "fourteen", 15: "fifteen", 16: "sixteen"}
PICTURES = {"assets/vavehero-logo.png": "logo.png", "docs/screens/splash.gif": "splash.gif",
            "docs/screens/fw-play.png": "play.png", "docs/screens/fw-songs.png": "songs.png",
            "docs/screens/fw-results.png": "results.png", "docs/screens/fw-midi.png": "midi.png",
            "web/og.png": "og.png",                     # the link preview (web/make_og.py)
            "docs/video/vavehero.mp4": "vavehero.mp4", "docs/video/poster.jpg": "video.jpg",   # (tools/video)
            "docs/video/promo.mp4": "promo.mp4", "docs/video/promo.jpg": "promo.jpg"}           # (tools/video/promo)


def product_of(raw):
    """the package identity: one marker byte after each of the first 20 blocks (fm1pkg.js productOf)"""
    return "".join(chr((m - i - 1) & 0xFF) for i in range(BLOCKS) if (m := raw[i * BLK + KEEP]) != 0x7D)


def takes_songs(version):
    """your own songs (D20) are in VaveHero from SONGS_FROM on, and in every build of the branch (dev-..., test): the page
    shows its song library only with a package that takes them"""
    m = re.fullmatch(r"(\d+)\.(\d+)(?:\.\d+)?", version)
    return not m or (int(m.group(1)), int(m.group(2))) >= SONGS_FROM


def nsong(version):
    """the built-in songs in that release: OLD_NSONG before SONGS_FROM, KF_NSONG (firmware/gen/kf_songs.h) from it on"""
    if not takes_songs(version):
        return OLD_NSONG
    h = (ROOT / "firmware" / "gen" / "kf_songs.h").read_text(encoding="utf-8")
    return int(re.search(r"^#define KF_NSONG (\d+)u$", h, re.M).group(1))


def strip_module(src):
    src = re.sub(r"^export\s+", "", src, flags=re.M)
    return re.sub(r"^import .*?;\n", "", src, flags=re.M)


DEV_BANNER = ('<p class="early" role="note" style="border-color: var(--amber)"><b style="color: var(--amber)">Test '
              'build {version}.</b> The newest build of the work branch, not a release: for trying what is new on your '
              'own FM-1. The release is on <a href="../">the main page</a>.</p>')


def between(text, a, b):
    """what stands between two marks, each there once"""
    if text.count(a) != 1 or text.count(b) != 1:
        raise SystemExit(f"web/cheat.html must hold {a} and {b} once")
    return text[text.index(a) + len(a):text.index(b)].strip("\n")


def main(pkg, version, out, dev=False):
    pkg, out = Path(pkg), Path(out)
    raw = pkg.read_bytes()
    product = product_of(raw)
    if not re.fullmatch(r"FM-1_95\d", product):
        raise SystemExit(f"{pkg}: identity {product!r} is not VaveHero's (FM-1_95N)")
    if b"FELUCCA-LOADER-1" not in raw:
        raise SystemExit(f"{pkg}: no Felucca update loader in it: the installer could not write it")
    name = f"vavehero-{re.sub(r'[^A-Za-z0-9.-]', '-', version)}.fwsc"
    meta = json.dumps({"version": version, "product": product, "pkg": "firmware/" + name,
                       "sha256": hashlib.sha256(raw).hexdigest(), "size": len(raw), "songs": takes_songs(version)})
    lib = "\n".join(strip_module((HERE / f).read_text(encoding="utf-8")) for f in ("fm1pkg.js", "fm1ota.js", "vhsong.js"))
    html = (HERE / "index.html").read_text(encoding="utf-8")
    for mark in ("/*LIB*/", "/*META*/", "/*SHEETCSS*/", "<!--SHEET-->"):
        if html.count(mark) != 1:
            raise SystemExit(f"web/index.html must hold {mark} once")
    html = html.replace("/*LIB*/", lib).replace("/*META*/", meta)
    cheat = (HERE / "cheat.html").read_text(encoding="utf-8")      # How to play: the cheat sheet, written once
    html = html.replace("/*SHEETCSS*/", between(cheat, "/*SHEETCSS*/", "/*END SHEETCSS*/"))
    html = html.replace("<!--SHEET-->", between(cheat, "<!--SHEET-->", "<!--END SHEET-->"))
    n = nsong(version)
    html = html.replace("{{NSONG}}", str(n)).replace("{{NSONG_WORD}}", WORDS[n])
    if dev:
        html = html.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<meta name="robots" content="noindex">', 1)
        html = html.replace("<main>", "<main>\n  " + DEV_BANNER.format(version=version), 1)
    if out.exists():
        shutil.rmtree(out)
    (out / "firmware").mkdir(parents=True)
    (out / "screens").mkdir()
    shutil.copy(pkg, out / "firmware" / name)
    for src, dst in PICTURES.items():
        shutil.copy(ROOT / src, out / "screens" / dst)
    shutil.copy(ROOT / "reference" / "vavehero.html", out / "play.html")
    shutil.copy(HERE / "cheat.html", out / "cheat.html")
    (out / "index.html").write_text(html, encoding="utf-8")
    (out / ".nojekyll").write_text("")
    print(f"site: {out}: index.html ({len(html)} B), firmware/{name} ({len(raw)} B, {product}), play.html, cheat.html, "
          f"{len(PICTURES)} pictures")


if __name__ == "__main__":
    argv = [a for a in sys.argv[1:] if a != "--dev"]
    if len(argv) != 3:
        sys.exit(__doc__)
    main(*argv, dev="--dev" in sys.argv[1:])
