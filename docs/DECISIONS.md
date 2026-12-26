# Decisions

A decision is recorded here with its date and reason, so that the code and the reference can be checked against it.
It overrides the concept where they disagree.

## D1 (2026-11-07): only the white keys are played

**Decision.** The note charts only have notes on white keys, and the lanes on the screen are one per white key. The
black keys are still shown on the screen where they sit, in the upper row of the key strip (the play screen's strip
is gone since D17), but they have no function. During a song they give no note, no score, no penalty and no sound.

*Adjusted the same day (REF 0.1.2).* For a short while the strip showed only the white keys. The black row is back
because it makes it easier to see where you are on the keyboard. The decision was about the function, not the display.

**Why.**

- The screen is built for it. Eight lanes, one per white key, are easy to read on 240 pixels. Black notes on the
  dividing lines were the messiest part of the highway.
- On the FM-1 the black keys sit in a separate upper row, not between the white ones as on a piano. Hitting them at
  speed is not the same as playing piano.
- With one function per key, playing, there is nothing to remember. The strip still shows the black keys, so that
  the screen looks like the keyboard.

**What it costs.** Notes outside the scale disappear. This is made up for with transposition per song, so that the
white keys follow the song's key and mode. Three notes in NEON CARRIER were rewritten: D#4 became D4, G#4 became A4
and F#5 became D5.

**Checked by.** `buildChart` stops with an error if a note chart has a black key. `tests/reference.cjs` checks that
no note chart has black keys, and that a black key in the middle of a song does not change the combo or the judgement.

## D2 (2026-11-07): SPREAD, every other white key

**Decision.** A setting, SPREAD, puts the eight lanes on every other white key: F3 A3 C4 E4 G4 B4 D5 F5, with one
unused white key between each. The lanes and the music are the same. Only which physical key plays each lane
changes. The keys in between have no function, like the black ones (D1). SPREAD is turned on and off with GLO (`Q`
in the reference), is saved, and cannot be changed in the middle of a song.

**Why.** The silicone keys on the FM-1 are small. With large fingers it is easy to hit the neighbouring key. With one
key of space between them, the distance between the lanes becomes about twice as large. It fills almost the whole
keyboard: 15 of 16 white keys.

**What it looks like.** The key strip on the screen showed the used keys under the lanes and a dark, unused key
between each (since D17 the play screen has the lanes' buttons on the hit line instead). The LEDs and the letter hints in the panel follow the used keys. SPREAD applies only to the person
playing, so in a match one player can have SPREAD on and the other not.

**Checked by.** `tests/reference.cjs` plays NEON CARRIER with SPREAD on autoplay (100 %). It also checks that the
LEDs light only on the SPREAD keys, that a key between two used ones does nothing, and that F3 plays the first lane.

## D3 (2026-11-07): the songs are MIDI files, one instrument per channel

**Decision.** A song is a standard MIDI file (format 0 or 1). Channel 1 is the play track. Channels 2 BASS, 3 PAD,
4 ARP, 5 LEAD, 6 KEYS and 10 DRUMS (General MIDI) are the band. Channel 16 is reserved for LINK. Note 11 (B-1) on
channel 1, held over the phrase, marks OP phrases (changed from CC 85 the same day, see D6). The import transposes the
play track to white keys (D1) and adds octave shifts; the file's LEVEL marker gives the song its level (D12). The built-in songs are made the same way
(`tools/songs.py` writes `songs/*.mid`) and go through the same import. The full rule is in [songs.md](songs.md).

**Why.** It should be possible to make songs entirely in a DAW, with tools that already exist. One channel per
instrument is common MIDI practice, and the same channel layout works both for files and for live MIDI. When the DAW
plays into the reference, the reference becomes a sound module where you hear the song as in the game.

**Checked by.** `tests/reference.cjs`: the built-in files give the same note charts and octave shifts as before. A
test song in E minor (format 0, running status) is transposed, gets octave shifts, and is played 100 % on autoplay.
The report mentions the chromatic note, the fourth chord note, channel 7 and channel 16. Live MIDI goes to the right
part per channel.

## D4 (2026-11-07): the audio engine is synthwave

**Decision.** The audio engine is made for synthwave and retrowave: sawtooth pads with chorus, pulsing bass,
arpeggio with tempo delay (dotted eighth), lead with vibrato, FM piano, gated reverb on snare and clap, syndrum toms
and a dark hall. The player's voice can be SYN LEAD (default), BELL EP, BRASS or GLASS.

**Levels.** Measured in the chorus of NEON CARRIER, each part alone: the player's voice −20 to −22 dB RMS, drums −21,
bass −24.5, pad and arpeggio −30. The whole mix has a peak value of 0.75. The player's voice should sit on top or
level with the drums. That check is repeated when the sound changes.

**What it costs.** Many oscillators per note (four per pad note). On the FM-1 the engine must be built in fixed point
and measured in fm1-emu. If it is too heavy, the pad voices and the hall are simplified first.

## D5 (2026-11-07): MIDI MODE, the DAW straight into the FM-1 while the song is made

**Decision.** The FM-1 has its own mode for making songs: MIDI MODE, at the bottom of the song list. The DAW is
connected to the FM-1 over USB-C, and each track is sent on its own channel as in D3. The mode has two variants, and
PLAY switches between them:

- **LIVE:** the FM-1 is a sound module. Each channel is played at once by its instrument. The screen shows activity
  per channel, the tempo from the MIDI clock, and bar and beat. Notes on channel 1 light up the key LEDs, and notes
  on black keys are flagged in red (D1).
- **PREVIEW:** everything is delayed by one bar, as far as the highway looks ahead. Channel 1 falls down the highway
  as it will in the game, with octave shifts. The band plays in time with the highway, and you can play along and be
  judged. Black notes are shown as red marks and are not counted.

The FM-1's keys are sent out on channel 1 in both variants, so the DAW can record the play track. Without a MIDI
clock, the tempo from KNOB 3 (BPM) is used. MIDI MODE and LINK are mutually exclusive, because both use the MIDI
clock and START/STOP.

**Why.** The fastest way to make a playable song is to hear it on the FM-1 and see the play track on the highway
while writing it. PREVIEW answers the question "can this be played?" without exporting the file.

**What it costs.** Dinghy does not pass Song Position Pointer through. If the DAW starts in the middle of the song,
the FM-1 counts bars from where it started, not from the song's bar. PREVIEW lags one bar behind the DAW, so the
DAW's own sound must be off, or it must play MIDI only.

**Checked by.** `tests/reference.cjs`, with the tests described in [reference/README.md](../reference/README.md).

## D6 (2026-11-07): several patches per instrument, chosen with keyswitch notes

**Decision.** Each instrument has several patches: PLAY 4, BASS, PAD, ARP, LEAD, KEYS 3 each, and the drums 3 kits.
Notes 0–11 (C-1 to B-1) on the instrument's channel choose the patch, with note 0 as patch 1. The note is never
heard, and applies until the next keyswitch note. On channel 1 it chooses the player's voice when TONE is set to
SONG, which is the default. It works the same in MIDI files, in live MIDI and in MIDI MODE. The table is in
[songs.md](songs.md).

**Why.** One sound per instrument quickly gets monotonous over a whole song. Keyswitch notes are how sample
libraries switch articulation, so they are familiar from the DAW. Notes 0–11 are not used for music, so they do not
collide with anything.
**Notes only (adjusted the same day).** Program Change and CC are not used, neither for patches nor for OP phrases
(which are now note 11 on channel 1). Everything in a song can then be drawn in the piano roll, and that is the least
demanding way to make a song.

**Levels.** Each patch is measured alone (four notes, or a drum pattern). Within the same instrument the patches are
within ±2 dB of each other, so a switch does not become a jump in volume. The chorus of NEON CARRIER, with FM BASS
and the BELL arpeggio, has the same balance as in D4.

**Checked by.** `tests/reference.cjs`, with the tests described in [reference/README.md](../reference/README.md).

## D7 (2026-11-07): dirtier sound, with GRIT

**Decision.** The audio engine should be able to sound dirty and French (Kavinsky, Justice), not just polished:

- **GRIT** (0–100, default 70) controls three things on the whole mix: pumping, where the band ducks on every kick
  (sidechain), saturation and glue on the whole mix, and crunch on the drum bus. At 0 the sound is clean as before.
- **One dirty patch per instrument,** with distortion after the filter, and some with a crushed copy (bitcrush):
  FUZZ (player voice), DIRT BASS, GRIT PAD, CRUSH (arpeggio), FUZZ LEAD and GRIT EP. The drum kit is called DIRT. They
  sit on the next free keyswitch note, which is note 4 on channel 1 and note 3 on the others.
- **Drier mix:** the hall is lowered from 0.55 to 0.4.
- The player's voice does not pump, so it always sits clear above the band.

**Levels.** Each dirty patch is within ±2 dB of its siblings. The exception is the DIRT kit, which is within the
range of the other drum kits. In the dirty last chorus of CHROME HORIZON the player sits at −18.5 dB and the drums at
−18.7 dB, the bass 3.3 dB below, and keys, arpeggio and pad further back. With GRIT 70 the mix gets about 2 dB
denser, with a lower peak level, and no song clips at 0, 70 or 100.

**For the FM-1.** Distortion, bitcrush and pumping are cheap in fixed point, much cheaper than a large reverb. The
dirt is the easiest part to port.

**Checked by.** `tests/reference.cjs`, with the tests described in [reference/README.md](../reference/README.md).

## D8 (2026-11-07): the firmware's sound, where it differs from the reference

**Decision.** The audio engine in the firmware (`firmware/src/kf_engine.h`) should sound like the reference, and it
is checked against the reference's own renders. It differs from the reference only on these points, because the FM-1
cannot afford the rest:

- **Oscillator budget of 48.** When the voices need more oscillators than that, the quietest release tails fade out
  over 25 ms. A release tail that stands alone, for example at the end of a song, is allowed to ring out fully.
  Otherwise release tails end 40 dB below their peak, while the reference lets them run for six time constants.
- **The reverb is an FDN** with four lines behind four diffusers, not a 2.8 s convolution. The energy is calibrated
  against the reference. The gated reverb is an FDN behind a gate that the snare and the clap open.
- **FM voices with integer ratios** (ORGAN, FM EP, TINE, FM BASS, BELL EP, GRIT EP, GLASS PAD) start the modulators
  at a fixed phase that gives the reference's average level. In the reference the phase follows the note's start
  time, and the level varies by up to 4 dB from note to note.
- **The compressor** follows Chromium's curve (measured with `tools/ref_tour.cjs --comp`), but without the 6 ms
  lookahead delay.

**Why.** The heaviest spot in the songs (bars 41–44 in ENGINE TOUR) cost 76 oscillators per frame without a budget,
because the pads have long release tails. With the budget the sound uses 31.6 % of the chip, and 34.0 % with the
game around it (measured in fm1-emu). A 2.8 s convolution is far beyond what the chip can do.

**Checked by.** `tests/run_vavehero.sh`: all 25 patches and 4 drum kits within 1.5 dB and 25 % brightness of the
reference, most within 0.3 dB, and every fourth bar of the first 30 seconds of the songs within 1.1 dB. The
exception is the verses of KIRAMEKI RUSH and YOZORA SPARK, up to 3.0 dB louder on the FM-1: there FM EP and BELL EP
repeat the same notes fast, and how their phases meet differs by chance (the FM point above;
`tests/kf/parity-allow.txt`).
`tools/emu_cpu.sh` in CI fails if the heaviest spot uses more than 45 % of the chip.

## D9 (2026-11-07): the game is called VaveHero

**Decision.** The game is called VaveHero, after M-VAVE and "hero" from the genre. The working title KEYFALL is gone
from file names, screens, firmware and documents. The screen shows VAVEHERO, with VAVE in white and HERO in cyan,
because the large font only has capital letters. The firmware is called `vavehero.fwsc`, the app
`firmware/src/vavehero.c`, the reference `reference/vavehero.html`, and the package identity is still `FM-1_95N`.

**What it costs.** Settings saved in flash by an earlier build are reset, because the storage now has its own marker
(`STORE_MAGIC` "VHRO"). The same goes for what the reference has saved in the browser, including your own songs,
because the storage keys are now named `vavehero.*`. Internal names in the code (`kf_`, `kg_`, `ks_` and
`window.KF`) are kept, so that the code is not changed just for the sake of the name.

**To check before a release.** "Hero" in Guitar Hero is Activision's trademark, as the concept already mentioned.
VaveHero is a separate name, but it should be reviewed before the game is published on Firmware Hub.

## D10 (2026-11-07): the title screen's synthwave across the whole game

**Decision.** The title screen's look is used throughout the game, not the other way around. That covers the chrome
logo, the sunset, the mountains with neon edges, the neon floor and violet night.

- **The colours:** the neutral colours have moved from navy blue to violet night (P in the reference, `K_*` in
  `kf_gfx.h`). Magenta neon (`#ff4fd8`) is the horizon line, and the grid is `#ff3df0`.
- **The highway:** the highway lies on the title screen's floor. The grid continues the highway's lines beyond its
  edges toward the same vanishing point, and the beat lines run across the whole floor, so it moves in time. The
  edges glow magenta. The far end fades into the floor's haze, not into black. Above the highway the sunset is
  squeezed into 20 rows: the glow, a few stars and the mountains. It is made by `tools/gen_splash.py` (`KF_SKY`) and
  has the neon horizon beneath it.
- **The title screen:** the floor is the game's own highway as the road into the sunset, and it plays itself. The
  lanes, the beat lines, the notes, the hit line with flashes and the keys look as they do in the game, in a loop at
  125 BPM. FX DEMO and the version are at the top.
- **The menus:** the song list, the results screen and MIDI MODE sit in the night sky with stars. The heading has
  the neon horizon beneath it, the progress bar is the sunset from magenta to gold, and the selected row has neon
  that fades toward the right.
- **Chrome:** the big words (the song title at the start, the countdown, FULL COMBO, CLEAR, PAUSE) and the grade on
  the results screen are in the logo's chrome (`ktext_chrome`, `textChrome`). OP BOOST is gold, as before.

**The logo** has less black now. The black band in the middle of the chrome was a bug: the gradient turned black
past the last stop. The edge and the outline are now violet instead of almost black.

**What it costs.** Drawing has not become more expensive. Text now skips empty glyph bytes, and an outline is used
only where the background requires it (the score over the sky and the hit words). Callgrind on the same script
(`-Os`) gives this: the game screen costs about 7 % less per frame in the DEMO (ENGINE TOUR from bar 41) and about
15 % less over all of `tests/kf/game.txt`. The title screen costs about 35 % less. The sky uses 9.6 KB of flash.

## D11 (2026-11-08): the screen gets only what changed; Dinghy stays at 0.5

**Decision.** The screen is sent in parts: only the blocks of a row that changed since the last frame, as rectangles.
The SPI clock stays at Dinghy's 12 MHz until a faster one has been tried on a real FM-1. Dinghy stays at 0.5, its
newest version. VaveHero's two fixes in its platform stay here (`PLATFORM.md`); whether Dinghy wants them is
for its author to say, and is talked over with him directly.

**Why.** Dinghy drives the screen at 12 MHz, and a whole 240 × 240 frame is 921 600 bits: 77 ms, at most 13 frames
per second. fm1-emu with the screen timed (`FM1_LCD_TIMED=1`) showed it: 80 ms between frames. Most of a frame stays as
it was, though: the lanes, the sky, the strips. In the DEMO about a third of the rows change a frame, and in them
about a third of the width.

- **How:** each row has 8 blocks of 30 px with a hash each (FNV-1a), in `vavehero.c`'s `send_changed`. A row's
  changed blocks make its span, and rows with the same span make one rectangle. A rectangle narrower than the screen is
  copied into one of two staging buffers before its DMA, so the next one is filled while the last one goes out.
- **The heal band:** 4 rows a frame go out whole as well, walking round the screen. Whatever else the screen shows
  (the update screen's text, a hash that matched by chance) is gone within a few seconds.
- **Checked:** on the host the panel shows exactly the canvas after every one of 7 200 frames (the game, the results
  and two random scripts). All screenshots are the same pixel for pixel.
- **Measured in fm1-emu with the screen timed:** the DEMO went from 12 to 60 frames per second (16.0 ms between frames
  at the median), and MIDI MODE keeps its 30. CI runs the timing guard (`tools/emu_timing.py`) with the screen timed.

**The clock.** `LCD_BAUD` can be lowered: 2 is 20 MHz, 1 is 30 MHz. The panel is an ST7789 class, which is usually
specified up to about 60 MHz. Neither Dinghy nor the FM-1's own firmware says what this board takes, and a wrong
clock gives a broken picture. So the speed is tried on hardware before it changes.

**Also from the timed and strict runs** (fm1-live with `FM1_STRICT=1`: measured cycles per instruction and the flash
cache's misses). The tables the audio interrupt reads every frame, the sine table and the drive curves, are copied
into RAM at the start, and so is the sky over the highway (11 KB of RAM, 10 KB of the pool). The flash cache's misses
in the DEMO fell from 145 305 to 25 293. The audio interrupt's share of the cycles fell from 38.5 % to 36.6 %. The
sound is the same, byte for byte.

**What you see against what you hear.** A press is judged by the sound: the scan stamps the key, and the frame being
heard then (`heard_now`: the audio clock, less the 512 frames between a block and the speaker, less the player's own
latency) is held against the note. The screen does not come into it. But a frame shows the song as it was when its
drawing started, and the hit line's rows go out among its last. Before the changes above that was 60–80 ms behind
the sound, and a player who played by eye was judged late. Now the play is drawn ahead (`kg.vpos`, `vis_lead_us` in
`vavehero.c`): by how long the last frames took from the start of the drawing until their last rows went to the DMA,
smoothed. fm1-emu with the screen timed measures it at about 13 ms in the DEMO. The panel's own refresh (an ST7789
redraws at about 60 Hz) is not in it: that, and the rest, is the calibration's (the latency setting, from the average
timing of a round).

**Dinghy.** Upstream's newest commit is `ea1b6bf`, the tag `v0.5`, and every Dinghy file here is that one,
except VaveHero's own changes (`PLATFORM.md`). Two of those changes would help every Dinghy app: `usb_retry` without
its 25 ms busy wait, and the `FM1_NOTE_EDGE` hook. Nothing is sent to Dinghy from here: the project talks with its
author directly.


## D12 (2026-11-08): a song has one level, and it is fixed

**Decision.** As on the Japanese arcade machines, a song's level belongs to the song: EASY, MED, HARD or EXP, one of
them, chosen by whoever made it. The player chooses the song, not the level. A song is one chart, its play track as
written; there is no thinned-out EASY copy any more. The level is a marker in the MIDI file, a marker or text meta
event `LEVEL EASY`, `LEVEL MED`, `LEVEL HARD` or `LEVEL EXP` ([songs.md](songs.md)). A file without one is MED, and
the import report says how to choose.

What the level does:

- **EASY:** the right note in any octave counts, and the octave shifts happen by themselves.
- **MED, HARD, EXP:** the right note in the right octave, and the player follows the shifts with OCT− and OCT+. HARD
  and EXP are ratings for songs with more and faster notes, more chords and more shifts; the rules are MED's.

The built-in songs (then): FIRST LIGHT is EASY, NEON CARRIER and CHROME HORIZON are MED, ENGINE TOUR is HARD.

(Changed the same day by D13: the level is counted from the notes over time, and a marker only overrides that.)

**Why.** A level made by a program out of someone's song was a thinned copy of it: the notes on the beat, the top
note of a chord. It played like another, weaker song. With the level fixed, the one who writes the song decides how
it should feel to play, and the list of songs becomes a ladder from easy to hard. The level is also a promise: a MED
song is MED wherever it is played, and two players over LINK always play the same chart.

**What changed.**

- KNOB 1 does nothing on SONGS, and its label there is empty. The songs screen lights the song's own level and dims
  the other three. The reference's left and right arrows still turn KNOB 1 (MIDI MODE's MODE).
- The best result is kept per song. Its key is the same as before, the song's hash and its level, so a result saved
  at the level the song now has is still its result.
- LINK no longer sends LEVEL (CC 103): both players play the song at its own level. A CC 103 from an older version is
  ignored ([link.md](link.md)).
- The firmware's songs carry one chart each (`firmware/gen/kf_songs.h`: `chart`, `nchart` and `level`), about 2 KB
  less flash. `kg_start` and `song_start` take no level; the rules read it from the song.

## D13 (2026-11-08): the level is counted from the notes over time

**Decision.** A song's level (D12) is counted from how many notes come how fast: notes a second at the song's own
tempo, every note of a chord counted. Two numbers: over the whole song, from its first note to the end of its last,
and over its busiest four bars (16 beats from any note on). The rating is 0.3 × the whole + 0.7 × the busiest, to one decimal.

| Rating | Level |
|---|---|
| under 1.6 | EASY |
| 1.6 to 2.7 | MED |
| 2.7 to 3.8 | HARD |
| 3.8 and up | EXP |

A `LEVEL` marker in the file (D12) still sets the level, for a song that is harder or easier than its notes a second
say. The import report gives the rating and both numbers, shows the notes a second bar by bar with the busiest four
bars marked, and says when a marker overrides them.

The built-in songs carry no marker any more. Their notes give them the levels they had: FIRST LIGHT 1.4 EASY, CHROME
HORIZON 1.8 MED, NEON CARRIER 2.5 MED, ENGINE TOUR 2.9 HARD. The songs added later have no marker either:
TURBO NOIR 2.8 HARD, DISCO VOLTAGE 3.7 HARD, KIRAMEKI RUSH 5.3 EXP, YOZORA SPARK 6.3 EXP.

**Why.** The level should say what the song asks of the hands, and the same way for every song, whoever made it.
Notes over time is what the hands feel. The busiest stretch counts most, because that is where a song is lost; the
whole song keeps one hard fill from making a calm song HARD. A song maker gets a level without having to choose one,
and sees why it came out that way.

**Not counted (yet):** the octave shifts, the chords' shapes, the jumps between lanes. Notes a second came first
because they are easy to understand and to check. If playtests show songs at the wrong level, the next things to
count are those.

**SPEED** (the practice tempo) does not change a song's level: the level is the song's at its own tempo.

## D14 (2026-11-09): FREE SOLO, and the count beside the highway

**Decision.** A song can have FREE SOLO sections. Its maker marks one with note 10 (A#-1) on channel 1, held over
the solo, as an OP phrase is marked with note 11. In a solo:

- The stretch of the highway lights up in neon, with FREE SOLO at its start, so it is seen coming. When it reaches the
  line, the hit line turns neon, every key LED glows, and a banner says FREE SOLO, EVERY KEY IS YOURS.
- **Every key plays**, all 27, the black ones too, at its own pitch in the song's key: the same transpose as the play
  track, so the white keys stay in the key the song was written in.
- **Nothing is judged:** no score, no WRONG, the combo kept. A note at a solo's edge is judged as ever, even when it is
  pressed a little early, inside the solo.
- The play track's notes inside a solo are not in the chart (the import report says how many). An octave shift
  inside a solo is not judged: it happens by itself, marked AUTO. OCT− and OCT+ move the solo's octave freely, and
  when the solo ends the octave is the song's again.
- The song lasts at least to its last solo's end, and a solo is part of the song's identity (LINK, below).

CHROME HORIZON has one, over its breakdown (bars 25–28).

**Why.** A rhythm game asks you to follow; a solo lets you play. On a synth with keys that is the point of it, and a
song can give the player a few bars of their own without leaving the game.

**The count** before the first note is no longer a band across the middle of the highway, where it hid the first notes
on their way down. It counts to the song's first note (4, 3, 2, 1) beside the highway, on the right. The title banner
at the start goes as soon as the first note comes onto the highway.

**Found on the way:** the firmware's autoplay (AUTO and the DEMO) did not let go of most of the notes it played. It
looked for them from the window's first note, which has passed a short note before its release comes, so the key
stayed lit and its voice on. It now has its own first note to let go of. `tests/kf/kf_game_test.c` checks that no key is
left sounding after a song on autoplay.

**Checked afterwards** (two reviews, one of the firmware and one of the reference, each with its own test programs):

- A jump of two octaves into the phrase after a solo put its second shift after the phrase's first note, and the
  song would not start. Every shift now lands before the note it is for, a jump of several octaves too.
- A shift inside a solo could give a MISS. It now happens by itself (above).
- AUTO's and the DEMO's results were kept as best results in the reference; on the FM-1 they never were. Now neither
  keeps them.
- A solo at the end of a song was cut off: the song's end now counts its solos.
- The LEVEL marker as some DAWs write it (a NUL at its end, `LEVEL_HARD`) is understood.
- The song's identity now covers its level and its solos, so two players over LINK always play the same game. LINK's
  protocol is version 2: no CC 103.
- The firmware: a MIDI note held across an octave shift kept sounding (its note-off went to another key); a MIDI
  note just after a shift was judged in the player's octave rather than the song's; pausing during a hold and letting
  go gave the full hold; an autoplay note's release could cut the next note on the same key; the SEQ LED was off in
  the DEMO; turns of a knob that a screen did not read were applied on the next screen. All fixed, with tests where
  the rules can show it.
- KNOB 2 (TONE) and KNOB 4 (MIX) work during a song on the FM-1 too, as in the reference, and KNOB 3 shows the speed.

**From RetroDash** (nasonliu's rhythm game built on VaveHero, tried on a real FM-1, where it played 200 notes over
USB MIDI with no miss): the FM-1's TIMER4 counts 24 MHz and wraps every 178.9 s, so `fm1_micros()` (the count
divided by 24) wraps there too, not at 2^32, and a difference across the wrap is wrong. RetroDash's screen froze on
it. VaveHero's frames run on `fm1_ms` and did not, but its measure of the drawing's lead (`vis_lead_us`, D11) took a
difference of `fm1_micros()`: once every three minutes the notes were drawn up to 5 ms early for a moment. It now
subtracts the ticks first, and the host tests refuse a difference of `fm1_micros()` in the app.

## D15 (2026-11-14): a bar of hi-hat before every song

**Decision.** Every song starts with a count-in: one bar (four beats) of a closed hi-hat, one on each beat, at the
song's tempo and speed, in the kit its drums start on. Beat 0, where the song and its band begin, comes after it. The
first notes are on the highway during the count-in, and the count beside it (4, 3, 2, 1) goes with the hi-hat when
the song's first note is on beat 0. The DEMO has none: it starts in the middle of ENGINE TOUR. Two players over LINK
both count in, so they stay together.

**Why.** KIRAMEKI RUSH and YOZORA SPARK begin on their first beat. Without a count-in their first notes came onto the
highway already at the line, and could not be played. A song maker should not have to leave an empty bar for it; a
bar of hi-hat is what a band does anyway.

**How.** The reference: `COUNT_IN` in `startSong`, the hats from its scheduler. The firmware: `kg_count_in` after
`kg_start` moves beat 0 a bar later and the sequencer posts the hats (`kf_seq_count_in`); a position before beat 0 is
negative, and the beat lines are drawn there too. Checked by `tests/kf/kf_game_test.c` (four hats a beat apart, beat 0
a bar later, every song on autoplay from the count-in) and `tests/reference.cjs`.

## D16 (2026-11-14): below 100 % speed is practice

**Decision.** A result counts, as the song's best and for its medals, only at full speed (SPEED 100 %) and without
AUTO. Below 100 % it is practice: the results show the score and the accuracy as ever, with PRACTICE and the speed
where NEW BEST would be, and nothing is kept. Over LINK both players play at P1's speed, so the match is fair at any
speed, but a practice match is not kept either.

**Why.** At a lower speed a song is far easier: the same notes come further apart. A best taken at 50 % was worth as
much as one at 100 % and gave the same medals, so turning the speed down was the way to a high score.

**Checked by.** `tests/kf/kf_game_test.c` (`kg_counts`: 100 % counts, 80 % and AUTO do not) and `tests/reference.cjs`
(a result at 80 % is not kept).

## D17 (2026-11-16): the lanes' buttons on the hit line

**Decision.** The play screen has no keys under the highway any more. Each lane has a button on the hit line, the
notes' target: a ring in the lane's colour with the line through it (the line is gold in OP BOOST and neon in a FREE
SOLO, as before). A button lights only while its key is down, whiter than a note, so a note in its button is not
taken for a key. A note in its button is the moment to press. What comes next is shown on the FM-1's key LEDs only,
as before. Without the keys' rows the hit line is 22 px lower (y 212), and the highway that much longer. MIDI MODE's
own screen keeps its keys, since it shows what the DAW plays. The splash's highway has the same buttons on its line,
lit as its notes hit them (`docs/screens/splash.gif`, the link preview `web/og.png`).

**Why.** The keys under the highway lit up for the notes coming. That drew the eye away from the highway, and the
LEDs on the keyboard already do it. A target on the line itself also shows when to press: when the note is in the
button.

The key strip of D1 (the black keys in the upper row) and D2 (SPREAD's used and idle keys) is gone from the play
screen with it; the LEDs still follow SPREAD.

## D18 (2026-11-16): KNOB 3 is the note speed in a song

**Decision.** On the song list KNOB 3 is SPEED, the song's tempo from 50 to 100 %, chosen before the song starts;
below 100 % it is practice (D16), and the list, the song's title banner and the results say PRACTICE. In a song
KNOB 3 is NOTES, the note speed: how fast the notes come down the highway, 0.75X, 1X, 1.25X or 1.5X. It changes how
far ahead the notes are seen, not the tempo or the timing, and it is kept with the settings. Before, KNOB 3 in a song
only showed the speed, which could not be changed there.

**Why.** The speed on the play screen was hard to understand: it looked like something to turn, and turning it did
nothing. The note speed is what a player wants to change while playing: faster notes are further apart and easier
to read in a dense song, slower ones give more time to see them coming.

**How.** The reference: `setZpb` and the panel's Note speed. The firmware: `ks_zq` in `kf_screens.h` (the depth of a
time scaled by it), kept in a byte of the settings that was padding (a save from before reads as 1X and keeps the
rest). Checked by `tests/reference.cjs` and, on the host, `tests/kf/notes-1x.txt` against `tests/kf/notes-15x.txt`.

## D19 (2026-11-18): GLO in a song, and the keys moved along the keyboard

**Decision.** GLO switches SPREAD during a song too, not only on the song list. Every key is let go first (AUTO's
too), so nothing is left sounding or held on a key that no longer plays its lane; a hold that was down ends there.
KNOB 1 on the song list is KEYS: the eight white keys the lanes are on, C4 to C5, move along the keyboard by up to 4
white keys either way (F3 to F4 at the far left, G4 to G5 at the far right). The notes the lanes play stay the same;
only the keys under the fingers move. The key LEDs on the song list show where they are. SPREAD needs 15 of the 16
white keys, so it starts on F3, or on G3 when the keys are moved right. The setting is kept with the others, in a
field that was padding (0 in an older save).

**Why.** Played on a real FM-1 (the beta): a player wants to switch SPREAD without leaving the song, and the keys in
the middle of the keyboard are not under the screen. Moving them lets the hands sit under what they are reading.

**Checked by.** `tests/kf/kf_game_test.c` (the moved layouts; NEON CARRIER at 100 % on F3 to F4; ENGINE TOUR on AUTO
with GLO twice: no miss, no shift missed, nothing left sounding) and `tests/reference.cjs`.

## D20 (2026-12-05): your own songs on the FM-1, from the install page

**Decision.** A player puts their own songs on the FM-1 from the install page: Connect, pick a `.mid`, Send. The page
turns the file into the chart the firmware plays, in the browser, with the browser version's own import
(`web/vhsong.js`, made by `tools/vhsong.mjs web` from the reference and `tools/vhsong_lib.mjs`), and sends it over the
same USB MIDI port the installer uses, as SysEx (`firmware/src/kf_lib.h`: HELLO, BEGIN, DATA, COMMIT, DELETE). The
FM-1 keeps up to eight songs in Dinghy's slots (16 KB each; a song over that takes two side by side), and lists them
after the built-in songs, with violet numbers. (18 songs, in the player's own order, since D22.) A song sent again with the same title replaces itself. The best scores
of a song are kept by its identity and level, as for the built-in songs.

The song (VHS1) is the firmware's own tables, little-endian, with a 64-byte header, so it is played where it lies, in
one 32 KB buffer (the one song that plays, or the one that comes in). A note's OP phrase is in bits 1-7 of its flags,
not 4-7, so a song may have 64 phrases, not 15: the import makes a phrase every four bars, and a song of four minutes
has more than 15 (the built-in songs' tables are made the same way, by the same code).

**Safe.** Nothing on the page is trusted by the FM-1, and nothing it saves can stop it from starting:

- Every song is checked in full (`kl_check`: its size, header, title, tempo, every note, every band event and
  keyswitch, the octaves, phrases and solos against the game's own limits) before it is saved, with a CRC-32 over the
  wire, and again every time it is read from flash, before the game sees a byte of it. A song that fails is not shown.
  The page runs the same check first (`checkSong`), so it says what is wrong before it sends.
- It is saved only through the slots (`slots_save`), inside the store's allow-list (`FL_RANGE_OK`, and the RAM flash
  driver's own guard), header last, then read back and checked again. A cut save reads as nothing saved. The FM-1
  never saves over another song (ROOM), and nothing is received while a song plays (BUSY).
- If the FM-1 crashed within 30 s of its last start (Dinghy's boot guard), it starts without reading the slots at all
  ("OWN SONGS OFF"); the page says so and offers to remove them all. The OCT− rescue (the update loader) is untouched.
- Damaged songs that the check lets through are played to their end under the sanitizers (`tests/kf/kf_lib_test.c`:
  thousands of mutants of every built-in song), and the worst a song can be (every limit at once) is timed on the
  emulated chip (`tools/emu_timing.py --own`).

**Why.** Players want their own songs on the FM-1, not only in the browser. The page already talks to the FM-1 for the
install, and the browser version's import already makes the chart, so one import serves both, and a song plays the
same in the browser and on the FM-1. A ringtone-like text format was looked at and left: it loses the velocities, the
patch changes, the holds and a quarter of the notes, and is no smaller than the chart.

**Checked by.** `tests/kf/kf_lib_test.c` (the built-in songs packed by the page's code read as exactly the firmware's
tables; the link; 20,000 random frames; the mutants), `tests/kf/own_app.mjs` (the whole app on the host: a `.mid` sent,
listed, played to its results, BUSY, deleted, the safe start), `tests/kf/own_page.mjs` (the page itself in Chromium,
its Web MIDI wired to the firmware's own `kf_lib.h` in `tests/kf/kl_serve.c`: connect, send, send again, full,
remove, the safe start, an older VaveHero, another firmware), and fm1-emu (the package itself: songs sent over its USB
and kept across a restart; `tools/emu_timing.py --own`: a long song of 880 notes at 60 frames a second and its audio
at most 20 % of a block; the extreme song at about 20 frames a second, its audio at most 45 %, no frame later than the
93 ms the band is posted ahead).

## D21 (2026-12-15): more EASY and MED songs, playful and each with a sound of its own, the list from the easiest to the hardest

**Decision.** Four new built-in songs, two EASY and two MED, so the list has 3 EASY, 4 MED, 3 HARD and 2 EXP songs (it
had 1, 2, 3 and 2). They are playful and lean on game music: each is built on one idea and a few sounds picked for
it, not a tour of every part and patch, and the player plays one voice all through the song:

| Song | Level | Its sound | The player's voice |
|---|---|---|---|
| BUBBLE HOP | EASY | A platform game's bouncy tune in a shuffle: a bouncing bass, bubbles that answer the tune | GLASS |
| PIXEL PARADE | EASY | A chiptune march: a triangle bass, square arpeggios, a square lead | SYN LEAD |
| COMET RALLY | MED | A race: the start lights, driving octaves, gated drums, a FREE SOLO for the boost | BRASS |
| GHOST PARTY | MED | A haunted dance: an organ, a walking bass, a theremin, jungle toms | FUZZ |

A tune first, and one that moves: short notes that bounce, repeat and answer each other, the band answering in the
rests, a chorus to sing, around a minute and a bit. The EASY songs keep to one octave, one note at a time, two or three
a bar; the MED ones add syncopation, chords of two and an octave shift or two. Their levels come from their notes over
time (D13), like every song's: BUBBLE HOP 1.5, PIXEL PARADE 1.5, COMET RALLY 2.5, GHOST PARTY 2.5. (A first VICTORY
LAP, an anthem at 96 BPM, and MANGO MOON, tropical pop at 104, were too slow and long-drawn: replaced before a
release. They came back beside the new ones in D22.)

The song list now goes from the easiest song to the hardest (by level, then by its rating), so a new player finds
the easy ones at the top: FIRST LIGHT, BUBBLE HOP, PIXEL PARADE, CHROME HORIZON, COMET RALLY, NEON CARRIER, GHOST
PARTY, TURBO NOIR, ENGINE TOUR, DISCO VOLTAGE, KIRAMEKI RUSH, YOZORA SPARK. A song's best results stay with it (they
are kept by its identity, not its place in the list). The FM-1 keeps 32 best results, not 16 (twelve built-in songs
and eight of your own need 20); a save from 0.5 is read into the new one with its settings and results. (Back on
0.5, the newer save is not read: 0.5 starts with its defaults.)

**Why.** The first review: "Actually a fun music game for kids, nice melodic songs. A bit too involved on expert mode
to make any score, so would be nice if more songs were available on easy and med modes." The songs before were made to
show the game and the engine (ENGINE TOUR plays all 29 sounds), and most of them did everything at once. A song that
does one thing well is easier to tell apart and to remember, and an easy song is where a new player, a child too,
starts.

**Checked by.** `tests/kf/kf_game_test.c` (every song on autoplay at 100 %, the list's levels in order),
`tests/reference.cjs` (the same in the browser version), `tests/run_vavehero.sh` (every song's first 30 s against the
reference's sound), `tests/kf/old_save.py` (a 0.5 save read into 32 places: its settings and results kept).

## D22 (2026-12-25): the song list is the player's

**Decision.** The install page shows the whole song list on the FM-1, and the player changes all of it there: swap any
song for a MIDI file, the built-in ones too, take songs out, put them back, move them. The FM-1 has 18 places for songs
of your own (it had eight), more than there are built-in songs, so every one of them can be swapped.

The FM-1 starts with fourteen built-in songs: VICTORY LAP (EASY) and MANGO MOON (MED), left out in D21, are back, since a
player who does not like a song can now take it out. In order: FIRST LIGHT, VICTORY LAP, BUBBLE HOP, PIXEL PARADE,
CHROME HORIZON, MANGO MOON, COMET RALLY, NEON CARRIER, GHOST PARTY, TURBO NOIR, ENGINE TOUR, DISCO VOLTAGE, KIRAMEKI
RUSH, YOZORA SPARK. With 18 of your own that is 32, as many as the FM-1 keeps best results for. Below the last row of
its song list the FM-1 says where to change it: "ADD OR SWAP SONGS AT" and the page's address. (Not in the browser
version, which loads a `.mid` on its own page.)

The built-in songs stay in the firmware. Taking one out only hides it, so it can always be put back, and **Back to the
original list** undoes everything but the songs sent. A song of your own that is removed is deleted.

The list is kept in flash (blob 0) as an order of keys, one for each song: its hash, whether it is your own, whether it
is hidden (`kf_lib.h`: `kl_list_t`, `kl_order_build`). Each song is there once whatever the saved list holds: a key
without a song is passed over, and a song the list does not name comes last. So a song just sent shows up at the end,
and so will a built-in song that is new in a later version. Without a saved list the songs are as before: the built-in
ones, then your own.

The link's version is 2: SONGS reads every song in pages, LIST reads, sets or resets the list. HELLO no longer carries
the slots. The page says so if the VaveHero on the FM-1 is older. A song with the same notes to play as a built-in one
is no longer refused, so a remix of a built-in song can take its place.

**Safe.** As in D20. After a start that crashed, the saved list is not read either: the FM-1 shows the built-in songs
as they came, and the only change it takes is a slot emptied or the list put back as it came. While a song plays the
list cannot be changed (BUSY). The 18 slots fill FL_DATA (0x97000 to 0xDEFFF); the update's staging area starts after
it, at 0xE0000. Other firmwares keep their data in the same area, as before with eight slots: what they find there
that is not theirs they must pass over, and so does VaveHero.

**Why.** The user, 2026-12-25: the song list should be as open as possible, and one should be able to change out every
song. Players who have learned the built-in songs, or do not care for them, can make VaveHero their own.

**Connect.** Connect on the page stayed off after an install until the page was loaded again; it now comes back on.
The page also asks the browser for its MIDI ports anew if it does not find the FM-1, and says so when it is unplugged.

**Checked by.** `tests/kf/kf_lib_test.c` (the list set, saved, read back, reset, refused in a song and in the safe
start; 20,000 random saved lists, each song there once), `tests/kf/own_app.mjs` (the whole app: the tune first, alone,
no song at all, the list as it came), `tests/kf/own_page.mjs` (the page in Chromium: move, drag, take out, put back,
swap, every built-in song out, reset, Send all, and Connect after an install that stopped and after a replug).

## D23 (2026-12-26): the page has tabs, and My songs is where songs are managed

**Decision.** The page is one page with four tabs: Home, Install, My songs and How to play. It had grown into one long
page with the song list in the middle of it, and the song list is what a player comes back for.

- The tab is in the address (`#home`, `#install`, `#own`, `#play`), so links, Back and a reload work, and the old links
  still do (`#songs` is a place in My songs, `#video` one in How to play). They are one page and not four, so the FM-1
  stays connected, and an install goes on, whichever tab is open; the bar shows both.
- **My songs** has the FM-1's list on the left and the player's MIDI files on the right. Connect, what the FM-1 last said
  and the room left stay in view. Swap offers the files on the page, or a new one. A file dropped on a song swaps it, a
  file dropped anywhere else is added, and Send connects first if it has to.
- **The files are kept in the browser** (IndexedDB) until they are taken off the page: the FM-1 cannot give a song back
  as a MIDI file, and swapping back and forth should not mean looking for the file each time. Nothing is uploaded.
  Without IndexedDB the page works as before and says the files are not kept.
- **How to play** is the cheat sheet itself: `web/make_site.py` puts the sheet and its styles from `web/cheat.html` into
  the page, so the controls are written once. `cheat.html` stays, for printing and for The Firmware Hub's link.

A swap or a removal still asks before a song of the player's own leaves the FM-1 by a drop or by Remove. A built-in song
is only hidden (D22), so it does not ask.

## D24 (2026-12-26): every release has the same identity, FM-1_955

**Decision.** A release's package identity is `FM-1_955`, whatever its version. It used to end in the minor version
(`FM-1_95N`), so 0.6 came out as `FM-1_956`.

The Firmware Hub offers a new release only if its identity is the one it knows the project by. For VaveHero that is
`FM-1_955`, from 0.5, so the hub kept offering 0.5 when 0.6 came out. `FM-1_956` is also another firmware's number there
(Alter-FM1), and so are 957 to 959.

The version is still on the title screen and in the file's name. Dev builds stay `FM-1_950`. The page still knows an FM-1
with 0.6 on it (`FM-1_956`) as VaveHero, and an update over it is as any other.
