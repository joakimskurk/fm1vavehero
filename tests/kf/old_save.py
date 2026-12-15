#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# A save from VaveHero 0.5 (16 bests) read by this one (32): its settings and its results stay, and the next save is in
# the new layout. Runs build/host/vavehero (tests/run_host.sh builds it) with tests/host.c's HOST_SETTINGS files.
#   python3 tests/kf/old_save.py
import os, re, struct, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
H = open(os.path.join(ROOT, "firmware/gen/kf_songs.h")).read()
songs = re.findall(r'\{"([A-Z ]+)", "[a-z-]+\.mid", \d+u, \d+u, \d+, -?\d+, -?\d+, (\d), (\d+),', H)
key = {t: int(h) | int(lv) << 14 for t, lv, h in songs}
HEAD = struct.Struct("<8B2h")                       # pad0 speed tone mix grit spread sel zpb, offset shift
head = (0, 100, 2, 40, 55, 0, 1, 5, -12, 1)
bests = [(key["FIRST LIGHT"], 912), (key["DISCO VOLTAGE"], 801)]
old = HEAD.pack(*head) + struct.pack("<16H", *([k for k, _ in bests] + [0xFFFF] * 14)) \
    + struct.pack("<16h", *([a for _, a in bests] + [-1] * 14))
assert len(old) == 76
with tempfile.TemporaryDirectory() as d:
    src, out, script = (os.path.join(d, n) for n in ("old.bin", "new.bin", "s.txt"))
    open(src, "wb").write(old)
    open(script, "w").write("1500 enc 5 1\n6000 end\n")    # KNOB 4 (MIX) a step up: the settings are saved 2 s later
    env = dict(os.environ, HOST_SETTINGS=src, HOST_SETTINGS_OUT=out)
    subprocess.run([os.path.join(ROOT, "build/host/vavehero"), os.path.join(d, "o"), script], env=env, check=True,
                   stdout=subprocess.DEVNULL)
    new = open(out, "rb").read() if os.path.exists(out) else b""
bad = 0
def check(ok, what):
    global bad
    print(("ok   " if ok else "FAIL ") + what)
    bad += not ok
check(len(new) == 12 + 4 * 32, f"the next save is in the new layout, 32 bests ({len(new)} B)")
if len(new) == 140:
    h = HEAD.unpack(new[:12])
    check(h[:3] + h[4:] == head[:3] + head[4:] and h[3] == head[3] + 10,
          f"the settings kept (speed, tone, grit, sel, note speed, offset, keys) and MIX turned one step: {h}")
    hs, acc = struct.unpack("<32H", new[12:76]), struct.unpack("<32h", new[76:140])
    check(hs[:2] == tuple(k for k, _ in bests) and acc[:2] == tuple(a for _, a in bests),
          "the best results kept (FIRST LIGHT 91.2 %, DISCO VOLTAGE 80.1 %)")
    check(all(x == 0xFFFF for x in hs[2:]) and all(x == -1 for x in acc[2:]), "the other places empty")
sys.exit(1 if bad else 0)
