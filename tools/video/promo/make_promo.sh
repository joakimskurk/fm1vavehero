#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Joakim (joakimskurk)
# The promo film: VaveHero on a pink FM-1 in 3D, cut to COMET RALLY. 47 s, 1080p, 60 frames a second, wide and for phones.
#   tools/video/promo/make_promo.sh 0.6        (the version the title screen shows) -> build/promo/VaveHero-promo-*.mp4
#   mk_take.py, own.mjs   what the screen shows and the FM-1 plays: every song played on the keys in the host build of
#                         the firmware (take.c, tests/host.c), and a list filling up with songs of the player's own
#   device.js, stage.js   the FM-1 (its colours: COLORS, measured from pictures) and the neon night round it, three.js
#   film.js               the cut: the shots by the bar, the words, the light; window.frame(n) draws frame n
#   sound.py              the take's own sound, cut as the film is, with a few hits and risers of ours under the cuts
#   render.cjs            the frames, in headless Chromium: "0.5,12.3" draws a few seconds only, to look at
# Needs Playwright with its Chromium, ffmpeg, Python with numpy and Pillow, the Inter Display fonts (FONTS), some 3 GB.
# About 20 minutes a format on 4 cores. The FM-1 and its name belong to M-VAVE; this is a player's film, not theirs.
set -e
cd "$(dirname "$0")/../../.."
VER="${1:?the version, as 0.6}"; FONTS="${FONTS:-/usr/share/fonts/opentype/inter}"; B=build/promo
mkdir -p $B/fonts $B/takes
cp tools/video/promo/* assets/vavehero-logo.png $B/; cp web/vhsong.js $B/vhsong_web.mjs
for f in BlackItalic Black Bold Medium; do cp "$FONTS/InterDisplay-$f.otf" $B/fonts/; done
cc -O2 -w -DDINGHY_HOST -DAPP_VER="\"$VER\"" -Ifirmware/hal -Ifirmware/src -Ifirmware/gen -Itests -o $B/take $B/take.c
cc -O2 -w -Ifirmware/src -Ifirmware/gen -o $B/keys tools/video/video_keys.c -lm
cd $B
[ -d node_modules/three ] || npm install --no-save --no-package-lock --prefix . three@0.188.0 @fontsource/oxanium@5
python3 mk_take.py comet 6 60 6000; python3 pack.py takes/comet
i=0; for n in first victory bubble pixel chrome mango - neon ghost turbo engine disco kirameki yozora; do
    [ $n = - ] || { python3 mk_take.py $n $i 30 500; python3 pack.py takes/$n; }; i=$((i+1)); done
node own.mjs; mkdir -p takes/own; ./take takes/own/f takes/own.txt 30 >/dev/null 2>&1; python3 pack.py takes/own
python3 sound.py
[ -z "$TAKES_ONLY" ] || exit 0
film() {
    for k in 0 1 2; do node render.cjs "$1" "$2" "$3" 60 813$k all:$k/3 & done; wait
    ffmpeg -v error -y -framerate 60 -i "$1/%05d.jpg" -i film.wav -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -af volume=-2.9dB \
        -c:v libx264 -preset medium -crf 18 -profile:v high -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 256k -movflags +faststart -shortest "VaveHero-promo-$1.mp4"
}
film wide 1920 1080; film phone 1080 1920
# The Firmware Hub's (fmhub.json's "video"): the wide one, 30 frames a second and some 25 MB
ffmpeg -v error -y -i VaveHero-promo-wide.mp4 -vf "hqdn3d=4:3:6:6,format=yuv420p" -r 30 -c:v libx264 -preset medium -crf 28 -profile:v high \
    -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 160k -movflags +faststart ../../docs/video/promo.mp4
ffmpeg -v error -y -ss 6 -i VaveHero-promo-wide.mp4 -frames:v 1 -vf scale=1280:720 -q:v 3 ../../docs/video/promo.jpg   # (its still, on the page)
