#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Joakim (joakimskurk)
# The gameplay video (the site; the hub shows the promo film, tools/video/promo): a minute of VaveHero as it runs on an FM-1, recorded in fm1-emu from
# the release package itself, unchanged. The title screen, the song list, then a song played on the keys from start
# to its results: every note pressed on time by a key script (tools/video/video_keys.c), not AUTO, so what the
# firmware shows and plays is what a player's presses get. The screen, the sound and the key LEDs are fm1-emu's.
#   tools/video/make_video.sh build/vavehero-0.5.fwsc 0.5 [OUT.mp4]     (OUT: docs/video/vavehero.mp4, and poster.jpg by it)
#   SONG      the song's place in the list (default 10: KIRAMEKI RUSH, EXP: the whole song fits in a minute)
#   ELF       the package's own build, for its symbols (default build/vavehero.elf: build it as the package was built)
#   FM1_EMU_SRC  fm1-emu's checkout (default ~/fm1-emu: tools/emu_ci.sh's), copied to build/video/fm1-emu with one
#             hunk added: each LED's share of the time lit, logged at each snapshot (work/leds.txt)
# Two runs: the calibration (to the song's start: where its beat 0 is on the clock a key is judged by), then the take.
# fm1-emu runs some 20 times slower than the FM-1: the take takes about 25 minutes.
set -e
cd "$(dirname "$0")/../.."
PKG="$1"; VER="$2"; OUT="${3:-docs/video/vavehero.mp4}"
[ -f "$PKG" ] && [ -n "$VER" ] || { sed -n '4,15p' "$0"; exit 2; }
SONG="${SONG:-10}"
PKG_ABS="$(cd "$(dirname "$PKG")" && pwd)/$(basename "$PKG")"
ELF="${ELF:-build/vavehero.elf}"
SRC="${FM1_EMU_SRC:-$HOME/fm1-emu}"
NM="${JIELI_TOOLCHAIN:-$HOME/.jieli/toolchain}/pi32v2/bin/nm"
V=build/video
mkdir -p "$V"

# fm1-emu with the LED log
if [ ! -x "$V/fm1-emu/target/release/fm1-emu" ]; then
    [ -d "$SRC/crates/fm1-emu" ] || { echo "make_video: no fm1-emu checkout in $SRC (tools/emu_ci.sh makes one)"; exit 1; }
    rm -rf "$V/fm1-emu" && cp -a "$SRC" "$V/fm1-emu"
    python3 - "$V/fm1-emu/crates/fm1-emu/src/main.rs" <<'EOF'
import sys
from pathlib import Path
p = Path(sys.argv[1]); s = p.read_text()
at = '                        let _ = fm1_soc::write_bmp(&format!("work/lcd_{at}.bmp"), &soc.lcd.fb, soc.lcd.inverted);\n'
if s.count(at) != 1:
    sys.exit("make_video: fm1-emu's snapshot is not where it was (c7e47c4): the LED log cannot go in")
p.write_text(s.replace(at, at + '''                        // (VaveHero's video: each LED's share of the time lit since the last snapshot)
                        let l = soc.periph.led_take();
                        let line: Vec<String> = l.iter().map(|v| format!("{v:.3}")).collect();
                        use std::io::Write as _;
                        if let Ok(mut f) = std::fs::OpenOptions::new().create(true).append(true).open("work/leds.txt") {
                            let _ = writeln!(f, "{at} {}", line.join(" "));
                        }
'''))
EOF
    (cd "$V/fm1-emu" && cargo build -q --release -p fm1-emu)
fi
EMU="$PWD/$V/fm1-emu/target/release/fm1-emu"

# the way to the song: the title screen, PLAY, SELECT down to it a click at a time, PLAY
NAV="2600:PLAY"; t=3200; i=0
while [ $i -lt "$SONG" ]; do NAV="$NAV,$t:enc0:+1"; t=$((t + 400)); i=$((i + 1)); done
START=$((t + 400)); NAV="$NAV,$START:PLAY"

# the calibration: the run to just after PLAY, and the firmware's clock and song as they are then (--dump)
addr() { "$NM" "$ELF" | awk -v s="$1" '$3 == s { print $1 }'; }
A_MS=$(addr fm1_ms); A_AF=$(addr au_frames); A_AM=$(addr au_ms); A_T0=$(addr kf_seq.1); A_FPT=$(addr kf_seq.2)
[ -n "$A_MS" ] && [ -n "$A_AF" ] && [ -n "$A_AM" ] && [ -n "$A_T0" ] && [ -n "$A_FPT" ] || { echo "make_video: the symbols are not in $ELF"; exit 1; }
LO=$(printf '%s\n' "$A_MS" "$A_AF" "$A_AM" "$A_T0" "$A_FPT" | sort | head -1)
HI=$(printf '%s\n' "$A_MS" "$A_AF" "$A_AM" "$A_T0" "$A_FPT" | sort | tail -1)
N=$(( (0x$HI - 0x$LO) / 4 + 1 ))
rm -rf "$V/cal" && mkdir -p "$V/cal/work"
(cd "$V/cal" && FM1_LCD_TIMED=1 "$EMU" --fwsc "$PKG_ABS" --ms $((START + 800)) --keys "$NAV" --dump "$LO" "$N" > cal.log 2>&1)
word() { python3 - "$V/cal/cal.log" "$1" <<'EOF'
import re, sys
want = int(sys.argv[2], 16)
for ln in open(sys.argv[1]):
    m = re.match(r"\s+0x([0-9a-f]+): (.*)", ln)
    if m:
        a = int(m.group(1), 16)
        for i, w in enumerate(m.group(2).split()):
            if a + 4 * i == want:
                print(int(w, 16)); sys.exit(0)
sys.exit("make_video: no word at %x in the dump" % want)
EOF
}
cc -O2 -Wall -Wno-unused-function -Ifirmware/src -Ifirmware/gen -o "$V/video_keys" tools/video/video_keys.c -lm
"$V/video_keys" "$SONG" "$(word "$A_T0")" "$(word "$A_FPT")" "$(word "$A_AF")" "$(word "$A_AM")" > "$V/song.keys" 2> "$V/keys.log"
cat "$V/keys.log"
END=$(sed -n 's/.*the results at about \([0-9]*\) ms.*/\1/p' "$V/keys.log")
END=$((END + 5000))                              # (the results, a few seconds)
TITLE=$(sed -n 's/^video_keys: \([^,]*\), \([A-Z]*\),.*/\1/p' "$V/keys.log")
LEVEL=$(sed -n 's/^video_keys: \([^,]*\), \([A-Z]*\),.*/\2/p' "$V/keys.log")
echo "$NAV,$(cat "$V/song.keys")" > "$V/take.keys"
[ "${STOP:-}" = keys ] && { echo "make_video: the key script: $V/take.keys"; exit 0; }

# the take: a snapshot every 1/30 s, the LEDs with it, the sound
SNAPS=$(python3 -c "print(','.join(str(400 + round(k * 1000 / 30)) for k in range(int(($END - 400) * 30 / 1000) + 1)))")
rm -rf "$V/take" && mkdir -p "$V/take/work"
echo "make_video: the take, $((END / 1000)) s on the FM-1's clock (fm1-emu: about $((END / 1000 * 20 / 60)) minutes)"
(cd "$V/take" && FM1_LCD_TIMED=1 "$EMU" --fwsc "$PKG_ABS" --ms "$END" --keys "$(cat ../take.keys)" --snap "$SNAPS" \
    --wav take.wav > take.log 2>&1)
mkdir -p "$(dirname "$OUT")"
FX=$(tr ',' '\n' < "$V/song.keys" | sed -n 's/^\([0-9]*\):FX$/\1/p')
POSTER_MS=$(( ${FX:-$(( (START + END) / 2 - 2500 ))} + 2500 ))   # (the poster: in OP BOOST, or the middle)
python3 tools/video/compose.py "$V/take/work" "$V/take.keys" "$V/take/take.wav" "$END" "$TITLE" "$LEVEL" "v$VER" "$OUT" \
    "$(dirname "$OUT")/poster.jpg@$POSTER_MS"
ls -l "$OUT" "$(dirname "$OUT")/poster.jpg"
