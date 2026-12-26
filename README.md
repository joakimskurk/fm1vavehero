<p align="center"><img src="assets/vavehero-logo.png" width="480" alt="VaveHero"></p>
<p align="center">
  <a href="https://thefirmwarehub.com/firmware/vavehero/"><img src="https://img.shields.io/badge/install-The%20Firmware%20Hub-ff4fd8?style=for-the-badge" alt="Install on The Firmware Hub"></a>
  <a href="https://joakimskurk.github.io/fm1vavehero/"><img src="https://img.shields.io/badge/install-from%20the%20browser-5fe3ff?style=for-the-badge" alt="Install from the browser"></a>
  <a href="https://joakimskurk.github.io/fm1vavehero/play.html"><img src="https://img.shields.io/badge/play-without%20an%20FM--1-ffb347?style=for-the-badge" alt="Play it in the browser"></a>
  <a href="https://joakimskurk.github.io/fm1vavehero/cheat.html"><img src="https://img.shields.io/badge/cheat-sheet-6ee7a0?style=for-the-badge" alt="The cheat sheet"></a>
</p>

# VaveHero for M-VAVE FM-1

I've always loved rhythm games. Countless hours with apps, in Japanese arcades and with Clone Hero, so this had
to happen.

VaveHero takes this to the FM-1. Notes come down a neon highway, you play them on the white keys while the key LEDs
show what is coming, and a synthwave band plays along.

**Play your own songs:** connect the FM-1 to [the VaveHero page](https://joakimskurk.github.io/fm1vavehero/#own) and
swap any of the fourteen songs for your own MIDI file. [How it works](#your-own-songs).

> **A beta.** It has been played on a real FM-1, and it is tested in CI and in an FM-1 emulator, but it is still
> new: install it at your own risk. Its fourteen songs are generated demo songs, made to try the game out; real songs
> are welcome, and you can swap any of them for your own. **Testers wanted:** have an FM-1? Tell us how it went in
> an [issue](https://github.com/joakimskurk/fm1vavehero/issues).

<p align="center"><img src="docs/screens/splash.gif" width="360" alt="The title screen: the chrome logo VAVEHERO over a striped sun and mountains, and the game's highway as the road into the sunset"></p>

## Install

Open **[the VaveHero page](https://joakimskurk.github.io/fm1vavehero/)** in Chrome or Edge, connect the FM-1 with a
USB cable, and press Install. The page installs the newest [release](https://github.com/joakimskurk/fm1vavehero/releases);
its `.fwsc` is there too, for other installers. VaveHero is on
[The Firmware Hub](https://thefirmwarehub.com/firmware/vavehero/) too, and its card there comes from
[`fmhub.json`](fmhub.json).

If the FM-1 will not start, hold **OCT−** while switching it on and install again. To go back to the official
firmware, use M-VAVE's updater M-UPGRADE; if its sounds look wrong afterwards, use Reset Patches in its System menu
(VaveHero keeps its settings where the official firmware keeps some of its own). To move on to another custom
firmware, go back to the official one first.

## Play it in the browser

No FM-1? [Play it in the browser](https://joakimskurk.github.io/fm1vavehero/play.html). The lanes are on
`A S D F G H J K`, OCT− and OCT+ on `Z` and `X`, and FX on the space bar. A MIDI keyboard works too, in Chrome and
Edge.

## Playing it

<p align="center"><a href="https://joakimskurk.github.io/fm1vavehero/screens/vavehero.mp4"><img src="docs/video/poster.jpg" width="640" alt="The video: VaveHero on the FM-1's screen over its keyboard, in OP BOOST"></a><br>
<sub>▶ <a href="https://joakimskurk.github.io/fm1vavehero/screens/vavehero.mp4">A minute of KIRAMEKI RUSH (EXP)</a>, played on the keys: the FM-1's own screen, sound and key LEDs, recorded in fm1-emu from the release package</sub></p>

| | |
|---|---|
| PLAY | Start a song, or pause it. On the title screen, FX plays a demo. |
| SELECT | Pick a song. Each song has its own level, from EASY to EXP. |
| KNOB 1 | On the song list: KEYS, the lanes' keys moved along the keyboard, up to 4 white keys either way (the LEDs show where). |
| In a song | A bar of hi-hat counts you in. Play the notes on the white keys C4–C5. OCT− and OCT+ when the song changes octave, FX for OP BOOST, HOME to quit. |
| FREE SOLO | Where the highway lights up, every key is yours: play what you like. |
| KNOB 2–4 | Your sound; KNOB 3 the tempo on the song list (below 100 % it is practice, not kept) and the note speed in a song; the mix. |
| ALGORITHM | GRIT: how dirty the sound is. |
| GLO | SPREAD: every other white key, for big fingers. In a song too. |
| SEQ | AUTO: the song plays itself. |
| MIDI MODE | The last song in the list: the FM-1 as a sound module for your DAW. |

Every button and knob, the scoring and the browser's keys on one page:
[the cheat sheet](https://joakimskurk.github.io/fm1vavehero/cheat.html).

<p align="center">
  <img src="docs/screens/fw-songs.png" width="200" alt="The song list">
  <img src="docs/screens/fw-play.png" width="200" alt="A song in play">
  <img src="docs/screens/fw-results.png" width="200" alt="The results">
  <img src="docs/screens/fw-midi.png" width="200" alt="MIDI MODE">
</p>

## Your own songs

The FM-1's song list is yours:

1. Leave the FM-1 on its song list, connected with a USB cable.
2. Open [My songs](https://joakimskurk.github.io/fm1vavehero/#own) on the VaveHero page, in Chrome or Edge, and press
   **Connect**. You see every song on your FM-1.
3. **Swap** any song for your own MIDI file, the built-in ones too, or drop the file on the song. Add songs, take them
   out, put them back and change the order. The FM-1 follows as you go.

The page keeps your MIDI files in your browser for next time. Nothing is uploaded.

<p align="center"><img src="docs/screens/fw-own.png" width="200" alt="The end of the song list: ADD OR SWAP SONGS AT joakimskurk.github.io/fm1vavehero"><br>
<sub>The FM-1 says so too, at the end of its song list</sub></p>

There is room for 18 songs of your own, fewer if they are long. They stay on the FM-1 when it is switched off, and a
built-in song you take out is never lost ([D20, D22](docs/DECISIONS.md)).

A song is an ordinary MIDI file: channel 1 is the part you play, and the other channels are the band. Load it into
the browser version to get a report and play it right away. How to make one: [docs/songs.md](docs/songs.md). The
built-in songs in [songs/](songs/) work as templates.

Made one you like? Send it in, in an [issue](https://github.com/joakimskurk/fm1vavehero/issues) or a pull request to
`songs/`, and it may become one of the built-in songs. Only songs of your own, not covers, and say that it may be
shared under the GPL-3.0.

## For developers

```sh
make test          # the host tests, no FM-1 needed
make fw            # build/vavehero.fwsc: needs JieLi's toolchain and the AC79 SDK (below)
```

To build the package yourself (Linux x86-64; on macOS each tool runs in Docker):

```sh
pip3 install Pillow mido python-rtmidi
tools/get_toolchain.sh             # JieLi's toolchain into ~/.jieli (or set JIELI_TOOLCHAIN)
git clone --depth 1 --branch AC79NN_SDK_V1.2.1_2023-12-13 \
  https://gitee.com/Jieli-Tech/fw-AC79_AIoT_SDK.git ~/fw-AC79_AIoT_SDK    # or set AC79_SDK
./build.sh                         # build/vavehero.fwsc
python3 tools/fm1_install.py build/vavehero.fwsc    # install over USB (--info: the FM-1's identity)
```

CI builds the package on every push, runs the tests and times the game in fm1-emu.

| | |
|---|---|
| [reference/](reference/) | The browser version: the ground truth the firmware follows |
| [firmware/](firmware/), [PLATFORM.md](PLATFORM.md) | The firmware (Dinghy 0.6.1's platform and the app `src/vavehero.c`), and what was changed in Dinghy |
| [docs/DECISIONS.md](docs/DECISIONS.md) | The design decisions |
| [docs/fm1-budget.md](docs/fm1-budget.md) | What fits on the FM-1: memory, CPU and the measurements |
| [docs/link.md](docs/link.md) | Two players (LINK), in the browser version for now |
| [tools/video/](tools/video/) | The video: a release package played on the keys in fm1-emu, its screen, sound and LEDs |
| [tools/video/promo/](tools/video/promo/) | The promo film: an FM-1 in 3D playing the firmware's own screens and sound, cut to COMET RALLY |
| [ROADMAP.md](ROADMAP.md) | The plan |

## Credits

- [Dinghy](https://github.com/zvenson/dinghy) by **zvenson**: the platform VaveHero is built on, and
  [fm1-build](https://github.com/zvenson/fm1-build) for CI.
- [h1](https://github.com/jakehandy/h1) by **Jake Handy**: the newer FM-1s' screen settings, through Dinghy 0.6.1.
- [Felucca](https://github.com/hugelton/Felucca) by **Leo Kuroshita** (Hügelton Instruments) and
  [SLOOP](https://github.com/isod89/sloop-fm1) by **isod89**: the platform under Dinghy, and the browser installer.
- [fm1-emu](https://github.com/joakimeriksson/fm1-emu) by **joakimeriksson**: the FM-1 emulator it is tested in.
- [MvaveFM1-Designer](https://github.com/Quixotic7/MvaveFM1-Designer) by **Quixotic7**: the panel's measurements.
- The fonts Terminus and Inter (Rasmus Andersson), both SIL OFL 1.1.

Free software under the GPL-3.0 ([LICENSE](LICENSE); who made what: [LICENSING.md](LICENSING.md)). The songs are
original demo songs, generated by `tools/songs.py`. A fan project, not an official M-VAVE product. More FM-1 firmware in the same family:
[RoboSeq](https://github.com/joakimskurk/fm1roboseq), [Star Distroyer](https://github.com/joakimskurk/fm1stardistroyer)
and [SkurkyMello](https://github.com/joakimskurk/fm1mello).
