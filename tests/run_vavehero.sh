#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# VaveHero's own host tests (no FM-1, no JieLi toolchain): the app compiles cleanly for the host and plays, the
# engine against the reference (every patch's level and brightness, tests/kf/parity.py), the worst case renders
# without clipping, the tables are what the reference makes. Dinghy's own tests: tests/run_tests.sh (after
# ./build.sh). The engine's cost on the chip: tools/emu_cpu.sh (fm1-emu, CI).
set -e
cd "$(dirname "$0")/.."
OUT=build/host
mkdir -p "$OUT" build/audio
fail=0
run() { echo "== $1"; shift; "$@" || fail=1; }

if command -v node >/dev/null 2>&1; then
    run "firmware/gen/kf_tables.h is what tools/gen_kf_tables.mjs makes from the reference" node tools/gen_kf_tables.mjs --check
    run "firmware/gen/kf_songs.h is what the reference's import makes of songs/ (tools/mid2vavehero.mjs)" node tools/mid2vavehero.mjs --check
    run "web/vhsong.js is what tools/vhsong.mjs makes of the reference's import and tools/vhsong_lib.mjs (D20)" node tools/vhsong.mjs web --check
    run "the built-in songs packed as your own songs are (D20: tools/vhsong.mjs builtins)" sh -c "node tools/vhsong.mjs builtins build/vhs >/dev/null"
fi
if python3 -c 'import numpy' 2>/dev/null && [ -f "${INTER:-/usr/share/fonts/opentype/inter/InterDisplay-BlackItalic.otf}" ]; then
    run "firmware/gen/kf_splash.h is what tools/gen_splash.py draws" python3 tools/gen_splash.py --check
fi
run "no difference of fm1_micros() in the app: it wraps at 178.9 s, not at 2^32 (subtract fm1_ticks(), then divide)" \
    sh -c "! grep -n 'fm1_micros() *-' firmware/src/*.c firmware/src/*.h"
run "vavehero.c compiles for the host without a warning (-Werror)" \
    cc -O2 -Wall -Werror -Wno-unused-function -DDINGHY_HOST -DAPP_VER='"test"' -Ifirmware/hal -Ifirmware/src -Ifirmware/gen \
       -o "$OUT/vavehero-werror" firmware/src/vavehero.c
if command -v clang >/dev/null 2>&1; then           # (the chip's compiler is a clang: its warnings, e.g. a constant that does not fit)
    run "vavehero.c with clang, as the chip's compiler sees it (-Werror)" \
        clang -O2 -Wall -Werror -Wno-unused-function -DDINGHY_HOST -DAPP_VER='"test"' -Ifirmware/hal -Ifirmware/src -Ifirmware/gen \
           -o "$OUT/vavehero-clang" firmware/src/vavehero.c
fi
run "the engine alone compiles without a warning (-Wextra -Werror)" \
    cc -O2 -Wall -Wextra -Werror -Wno-unused-function -Ifirmware/src -Ifirmware/gen -o build/kf_render tests/kf/kf_render.c -lm
run "the engine tour: every patch and kit" sh -c "build/kf_render tour build/audio/kf-tour.wav build/audio/kf-tour.json >/dev/null"
run "the engine against the reference: levels within 1.5 dB, brightness within 25 %" python3 tests/kf/parity.py build/audio/kf-tour.json tests/kf/ref-tour.json
NSONG=$(sed -n 's/^#define KF_NSONG \([0-9]*\)u$/\1/p' firmware/gen/kf_songs.h)
for i in $(seq 0 $((NSONG - 1))); do                 # every built-in song (its reference: tools/ref_tour.cjs --songs)
    run "song $i, its first 30 s against the reference's renderSong: every 4 bars within 1.5 dB (or tests/kf/parity-allow.txt)" sh -c \
        "build/kf_render song $i 30 build/audio/kf-song$i.wav build/audio/kf-song$i.json >/dev/null && python3 tests/kf/parity.py build/audio/kf-song$i.json tests/kf/ref-song$i.json -q"
done
run "the worst case (kf_bench.h: ENGINE TOUR from bar 41) renders" build/kf_render stress build/audio/kf-stress.wav
run "the worst case does not clip" python3 - <<'PY'
import struct, sys
d = open("build/audio/kf-stress.wav", "rb").read()[44:]
x = struct.unpack("<%dh" % (len(d) // 2), d)
peak = max(abs(v) for v in x) / 32768
print("  peak %.3f" % peak)
sys.exit(0 if peak < 0.999 else 1)
PY
run "the rules compile without a warning (-Wextra -Werror)" \
    cc -O1 -Wall -Wextra -Werror -Wno-unused-function -Ifirmware/src -Ifirmware/gen -o build/kf_game_test tests/kf/kf_game_test.c
run "the rules: every song on autoplay 100 %, late, wrong, black and outside keys, a broken hold" build/kf_game_test
if [ -f build/vhs/song0.vhs ]; then
    run "your own songs (kf_lib.h) compile without a warning (-Wextra -Werror)" \
        cc -O1 -Wall -Wextra -Werror -Wno-unused-function -Ifirmware/src -Ifirmware/gen -o build/kf_lib_test tests/kf/kf_lib_test.c
    run "your own songs (D20): the packed built-in songs read as the firmware's tables, the link, damaged songs played" \
        sh -c "build/kf_lib_test build/vhs build/vhs/extreme.vhs | tail -4"
fi
run "every release has the identity The Firmware Hub knows, FM-1_955 (D24); a dev build another" python3 -B -c "
import sys; sys.path.insert(0, 'tools'); import build
assert [build.identity('fm1', v) for v in ('0.5', '0.6.1', '0.7', '1.0-beta')] == ['FM-1_955'] * 4 and build.identity('fm1') == 'FM-1_950' and build.identity('smk37', '0.6.1') == 'SMK-37 Pro_956'"
run "the app on the host: the default script" sh tests/run_host.sh
run "a save from 0.5 (16 bests) read into 32 places: its settings and results kept, saved anew" python3 tests/kf/old_save.py
run "the game on the host: splash, DEMO, songs, a song, MIDI MODE" sh tests/run_host.sh tests/kf/game.txt
run "the screens are there" sh -c 'for t in 600 2500 7400 10543 17143 17943; do test -s build/host/vavehero-$t.png || exit 1; done'
run "a song on AUTO to its results, again, back to the songs" sh tests/run_host.sh tests/kf/results.txt
run "the results' screen is there" test -s build/host/vavehero-44500.png
run "CHROME HORIZON on AUTO: the count beside the highway, its FREE SOLO (D14) with every key open" sh -c \
    "sh tests/run_host.sh tests/kf/solo.txt >/dev/null && for t in 11348 57498 59558 60708; do test -s build/host/vavehero-\$t.png || exit 1; done"
run "D18: KNOB 3 in a song is the note speed: the same moment drawn at 1X and 1.5X differs" sh -c \
    "sh tests/run_host.sh tests/kf/notes-1x.txt >/dev/null && cp build/host/vavehero-7000.png build/host/notes-1x.png && sh tests/run_host.sh tests/kf/notes-15x.txt >/dev/null && ! cmp -s build/host/vavehero-7000.png build/host/notes-1x.png"
run "D19: KNOB 1 moves the keys, GLO in a song (SPREAD on and off on AUTO)" sh -c \
    "sh tests/run_host.sh tests/kf/keys.txt >/dev/null && for t in 700 9300 16300; do test -s build/host/vavehero-\$t.png || exit 1; done"
if [ -f build/vhs/extreme.vhs ]; then
    run "your own songs in the app (D20, D22): a .mid sent over the link, listed, played to its results, BUSY, deleted, the safe start, the list changed" \
        sh -c "node tests/kf/own_app.mjs build/host/vavehero build/host/own build/vhs/extreme.vhs"
fi
run "the sound file is there and not empty" test -s "$OUT/vavehero.wav"
if [ -f build/vavehero.fwsc ]; then                 # (CI builds the package before the tests)
    run "the site (web/make_site.py): the page with the installer, the package, the game in the browser, the cheat sheet, the video, the link preview" sh -c \
        "python3 web/make_site.py build/vavehero.fwsc test build/site-test >/dev/null && test -s build/site-test/index.html && test -s build/site-test/play.html && test -s build/site-test/cheat.html && test -s build/site-test/screens/vavehero.mp4 && test -s build/site-test/screens/promo.mp4 && test -s build/site-test/screens/promo.jpg && test -s build/site-test/screens/og.png && grep -q 'property=.og:image. content=.https://.*/screens/og.png' build/site-test/index.html && grep -q 'id=.ack.' build/site-test/index.html && grep -q 'disabled = on || !image || !\$(.ack.).checked' build/site-test/index.html && grep -q 'const VHSONG = ' build/site-test/index.html && ! grep -q '/\*META\*/\|/\*LIB\*/\|/\*SHEETCSS\*/\|<!--SHEET-->\|{{NSONG' build/site-test/index.html && grep -q 'OP BOOST, when all six OPs are lit' build/site-test/index.html && grep -q '<b>$NSONG</b><span>songs' build/site-test/index.html && ! grep -q 'noindex' build/site-test/index.html"
    run "the test page (/dev/: make_site.py --dev): its banner, kept out of search engines" sh -c \
        "python3 web/make_site.py build/vavehero.fwsc dev-test build/site-dev --dev >/dev/null && grep -q 'name=.robots. content=.noindex.' build/site-dev/index.html && grep -q 'Test build dev-test\.' build/site-dev/index.html && grep -q '\"songs\": true' build/site-dev/index.html"
    if node -e "require('playwright')" 2>/dev/null; then
        run "the FM-1's end of the song link on stdin (tests/kf/kl_serve.c: kf_lib.h as it is) compiles without a warning" \
            cc -O1 -Wall -Wextra -Werror -Wno-unused-function -Ifirmware/src -Ifirmware/gen -o build/kl_serve tests/kf/kl_serve.c
        run "the page (D20, D22, D23, Chromium): the tabs, the files kept, the song list: connect, pick, send, move, take out, put back, swap, BUSY, full, reset, the safe start, an older VaveHero; none shown for 0.5" \
            sh -c "python3 web/make_site.py build/vavehero.fwsc 0.5 build/site-old >/dev/null && grep -q '\"songs\": false' build/site-old/index.html && grep -q '<b>8</b><span>songs' build/site-old/index.html && grep -q '\"songs\": true' build/site-test/index.html &&
                   node tests/kf/own_page.mjs \"\$PWD/build/site-test\" build/kl_serve build/site-test-own \"\$PWD/build/site-old\" >build/site-test-own.txt 2>&1 || { grep -v '^ok\|kl_serve: event' build/site-test-own.txt | tail -20; exit 1; }"
    fi
fi

# the sanitizers: the whole app, through every script and two random ones (tests/kf/fuzz.py: buttons, encoders, keys,
# MIDI of every kind), with AddressSanitizer and UndefinedBehaviorSanitizer; any out-of-bounds access, overflow or
# undefined shift stops the run
SAN="-fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer -g -O1"
mkdir -p build/san
if echo 'int main(void) { return 0; }' | gcc $SAN -x c - -o build/san/probe 2>/dev/null && build/san/probe; then
    run "the app built with the sanitizers" \
        gcc $SAN -Wall -Wno-unused-function -DDINGHY_HOST -DAPP_VER='"san"' -Ifirmware/hal -Ifirmware/src -Ifirmware/gen \
            -o build/san/vavehero firmware/src/vavehero.c
    for s in default tests/kf/game.txt tests/kf/results.txt tests/kf/solo.txt tests/kf/keys.txt fuzz:1 fuzz:2; do
        case $s in
            default) arg= ;;
            fuzz:*) python3 tests/kf/fuzz.py "${s#fuzz:}" 45 > "build/san/fuzz${s#fuzz:}.txt"; arg="build/san/fuzz${s#fuzz:}.txt" ;;
            *) arg=$s ;;
        esac
        run "under the sanitizers: ${s}" sh -c "build/san/vavehero build/san/run ${arg} >/dev/null 2>build/san/err.txt || { tail -30 build/san/err.txt; exit 1; }"
    done
    rm -f build/san/run-*.ppm build/san/run.wav
    if [ -f build/vhs/extreme.vhs ]; then
        run "under the sanitizers: your own songs in the app (tests/kf/own_app.mjs: the extreme song too)" sh -c \
            "node tests/kf/own_app.mjs build/san/vavehero build/san/own build/vhs/extreme.vhs >build/san/own.txt 2>&1 || { tail -30 build/san/own.txt; exit 1; }"
        run "under the sanitizers: your own songs, 6000 damaged ones played (tests/kf/kf_lib_test.c)" sh -c "
            gcc $SAN -Wall -Wno-unused-function -Ifirmware/src -Ifirmware/gen -o build/san/kf_lib_test tests/kf/kf_lib_test.c &&
            build/san/kf_lib_test build/vhs build/san/extreme.vhs 6000 >build/san/lib.txt 2>&1 || { tail -30 build/san/lib.txt; exit 1; }"
        rm -f build/san/own-*.ppm build/san/own*.wav
    fi
    run "the engine and the rules with the sanitizers: the patch tour, the worst case, every song on autoplay" sh -c "
        gcc $SAN -Wall -Wno-unused-function -Ifirmware/src -Ifirmware/gen -o build/san/kf_render tests/kf/kf_render.c -lm &&
        gcc $SAN -Wall -Wno-unused-function -Ifirmware/src -Ifirmware/gen -o build/san/kf_game_test tests/kf/kf_game_test.c &&
        build/san/kf_render tour build/san/tour.wav build/san/tour.json >/dev/null &&
        build/san/kf_render stress build/san/stress.wav >/dev/null &&
        build/san/kf_game_test >/dev/null"
    rm -f build/san/*.wav
else
    echo "== (no sanitizers here: gcc -fsanitize=address,undefined does not build or run)"
fi

[ $fail = 0 ] && echo "run_vavehero: all passed" || { echo "run_vavehero: FAILED"; exit 1; }
