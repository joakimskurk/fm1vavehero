# The Firmware Hub checklist

Everything that went into getting VaveHero ready for [The Firmware Hub](https://thefirmwarehub.com/), as a list you
can copy into another FM-1 firmware project. Tick it off from the top. The right-hand column says where VaveHero
does it, so there is something to copy from.

The hub's own rules are on its [submit page](https://thefirmwarehub.com/submit/). If they say something else than
this list, the hub is right.

## 1. What the hub requires

All of these, or it is not listed.

| | What | How VaveHero does it |
|---|---|---|
| [ ] | **Open source.** An open licence (GPL-3.0, MPL-2.0, …) and a `LICENSE` file. The whole source in the repository, readable on GitHub at each release's tag. A source ZIP in the release is not enough. | `LICENSE` (GPL-3.0) |
| [ ] | **A GitHub release** with the `.fwsc` attached. A tag like `v0.5`. A `0.x`, beta, alpha or rc version gets a beta tag on the card. | Releases v0.1 … v0.5, each with `vavehero-X.Y.fwsc` and `SHA256SUMS` |
| [ ] | **Its own identity** (`FM-1_` number) that no other firmware uses. Not the one of the template you started from (Dinghy is `FM-1_99N`, Felucca `FM-1_900`/`FM-1_980`). Check it under "Is my identity free?" on the submit page. Version digits in it are fine, as long as the part in front stays yours. Keep the form `FM-1_9` + two digits, so web installers can finish an install that was cut off. | `FM-1_95N`, N = the minor version (v0.5 is `FM-1_955`): `tools/build.py` |
| [ ] | **The update loader** in the package, so players can leave the firmware again. | Comes with Dinghy: `firmware/loader/` |
| [ ] | **The newer flash chip.** FM-1s sold since autumn 2026 have a UC25HQ80 (`0xB36014`) instead of the P25Q80 (`0x856014`). Accept both, in the app and in the update loader (`ldr_flash_known`). Search the source for `0x856014`. Dinghy 0.6.1, sloopDX and OberVave 3.3.1 have it. | Dinghy 0.6.1 |
| [ ] | **Tested on a real FM-1.** Install it from the official firmware (V15). Install it from another custom firmware. Leave it again. Check that it shows the right USB identity. "It builds" or "it runs in the emulator" is not enough. | Done by hand, before each release |
| [ ] | **An `fmhub.json`** in the repository's root: see section 2. | `fmhub.json` |
| [ ] | **Sounds you may share**, only if it carries samples, banks, ROMs or recordings (every `.wav .aif .flac .mp3 .ogg .syx .sf2` in the repository counts). Then a `sounds` line says where they come from. No sounds? Leave the line out, or say so. | All sounds are synthesised: `"sounds": "none – all synthesised"`. The songs are original. |
| [ ] | **Yours** (new firmwares only). Your own firmware name, maker name, README title and links, not another maker's. After you submit, put the `verify` code from the mail into `fmhub.json`. | Not needed: VaveHero was already on the hub |

## 2. fmhub.json

The hub reads it from the default branch every three hours. Edit it and push: the card follows by itself, with no
mail and no approval.

```json
{
  "what": "What it is and what you can do with it, in two or three plain sentences.",
  "displayname": "MyFirmware",
  "author": "yourname",
  "kinds": ["other"],
  "image": "docs/screens/card.png",
  "color": "#FF4FD8",
  "sounds": "none",
  "play": "https://you.github.io/yours/play.html",
  "editor": "https://you.github.io/yours/editor/",
  "cheat": "https://you.github.io/yours/cheat.html",
  "video": "https://raw.githubusercontent.com/you/yours/HEAD/docs/video/yours.mp4"
}
```

- [ ] Use only these keys: `what displayname author kinds play editor cheat image color sounds video verify devices smk37`.
  A key the hub does not know and it ignores the whole file.
- [ ] `what`: plain English, at most 300 characters (longer is cut at a word). No HTML, code or links. No advertising.
- [ ] `displayname`: optional, at most 40 characters. `author`: optional, at most 60.
- [ ] `kinds`: one of `synth groove drums chords tracker other`.
- [ ] `image`: a file in the repository. Square, 240 × 240 to 1024 × 1024, PNG, WebP or JPEG, at most 300 KB. Best: a
  capture of the screen. (VaveHero: the title screen at twice its size, without the version: `web/make_card.py`.)
- [ ] `color`: `#RRGGBB`, bright enough for the hub's dark page. A very dark one is refused.
- [ ] `play`, `editor`, `cheat`: optional `https://` links. `cheat` may be a web page or a PDF.
- [ ] `video`: optional, the firmware in about 60 seconds. YouTube, Vimeo, or an `.mp4` link.
- [ ] Open every link in a private browser window. They must work for someone who is not logged in.
- [ ] Check the file with the hub's checker: <https://thefirmwarehub.com/kb/#fmhub>.
- [ ] Using an AI to help with it? Give it the hub's `fmhub.md` (linked on the submit page).

## 3. The GitHub repository page

- [ ] **About** (the cog next to "About" on the repository's front page):
  - Description: one or two sentences, the same idea as `what`.
  - Website: the GitHub Pages address, or tick "Use your GitHub Pages website".
  - Topics, e.g. `firmware fm-1 fm1 m-vave` plus what it is (`synthesizer`, `sequencer`, `game`, `midi`, …).
- [ ] **Social preview** (Settings → General → Social preview): a 1280 × 640 picture (1200 × 630 works too). It is
  what shows when someone shares the link. (VaveHero: `web/og.png`, made by `web/make_og.py`.)
- [ ] **Issues** switched on, and a line in the README asking testers to report there.
- [ ] **README**, from the top:
  - The logo, and a row of badges (see below).
  - What it is, in a few lines.
  - A beta note if it is new: tested how, install at your own risk, testers wanted.
  - A picture or GIF of the screen.
  - **Install**: the hub, the browser installer, the `.fwsc` on the releases page for other installers.
  - **Getting back**: hold OCT− while switching on and install again if it will not start; M-UPGRADE back to the
    official firmware; Reset Patches if sounds look wrong afterwards.
  - Play it in the browser, the controls, a link to the cheat sheet, the video.
  - Built on (Dinghy, …), credits, the licence.

Badges (shields.io; change the colours and links):

```html
<p align="center">
  <a href="https://thefirmwarehub.com/firmware/YOURS/"><img src="https://img.shields.io/badge/install-The%20Firmware%20Hub-ff4fd8?style=for-the-badge" alt="Install on The Firmware Hub"></a>
  <a href="https://you.github.io/yours/"><img src="https://img.shields.io/badge/install-from%20the%20browser-5fe3ff?style=for-the-badge" alt="Install from the browser"></a>
  <a href="https://you.github.io/yours/play.html"><img src="https://img.shields.io/badge/play-without%20an%20FM--1-ffb347?style=for-the-badge" alt="Play it in the browser"></a>
  <a href="https://you.github.io/yours/cheat.html"><img src="https://img.shields.io/badge/cheat-sheet-6ee7a0?style=for-the-badge" alt="The cheat sheet"></a>
</p>
```

In a badge, a space is `%20` and a dash is `--`. Add the hub badge only once the firmware is on the hub.

## 4. Built from source on GitHub (signed)

The card then says "Built from source on GitHub": GitHub built the package from the tagged source and signed it.
Five minutes, once.

- [ ] `.github/workflows/build.yml` calls `zvenson/fm1-build/.github/workflows/build.yml@v1`, with the permissions
  `contents: write`, `id-token: write` and `attestations: write`. (VaveHero: `.github/workflows/build.yml`.)
- [ ] A tag `vX.Y` builds the release package and publishes the release. Never upload a package built on your own
  computer: it is not signed.
- [ ] CI is green on the default branch before you tag.

## 5. The site (GitHub Pages)

- [ ] Switch Pages on once: Settings → Pages → Build and deployment → Source: **GitHub Actions**.
- [ ] `index.html`: what it is, pictures, an **Install** button (Web MIDI: Chrome or Edge) that installs the newest
  release, the controls, how to get back. (VaveHero: `web/index.html`, `web/fm1ota.js`, `web/fm1pkg.js`,
  `web/make_site.py`.)
- [ ] `play.html`: the firmware in the browser, if you have one (`play` in `fmhub.json`).
- [ ] `cheat.html`: a cheat sheet that also prints well on A4 (`cheat`). (VaveHero: `web/cheat.html`, two pages.)
- [ ] A link preview: `og:title`, `og:description`, `og:image` in the page's `<head>`.
- [ ] The video on the page too, if you have one.
- [ ] Link only to places the firmware really is.

## 6. The video (optional)

About a minute of the firmware running. No other FM-1 card had one when VaveHero added it.

- [ ] An `.mp4` (H.264 and AAC, with `+faststart` so it starts at once), about 60 s and a few MB. Or YouTube or Vimeo.
- [ ] In the repository, it can be linked as
  `https://raw.githubusercontent.com/OWNER/REPO/HEAD/docs/video/NAME.mp4`.
- [ ] A poster picture for the site's `<video>`.
- [ ] VaveHero's is recorded in the fm1-emu emulator from the release package itself: the screen, the sound and the
  key LEDs, with the keys pressed by a script. `tools/video/` has the recipe (`make_video.sh`, `video_keys.c`,
  `compose.py`). A phone video of the real FM-1 works just as well.

## 7. Before you submit

- [ ] The newest release has the `.fwsc`, and the version and identity are right.
- [ ] Tested on a real FM-1 (section 1) with exactly this release.
- [ ] `fmhub.json` passes the checker, and all its links open in a private window.
- [ ] The identity is free (the submit page checks it).
- [ ] No sounds you may not share. No other maker's names or links.

## 8. Submitting

At <https://thefirmwarehub.com/submit/>. Sending it again for the same repository updates the submission: no
duplicate.

1. For which device: **M-VAVE FM-1**.
2. Repository: `https://github.com/OWNER/REPO`.
3. Name of the firmware.
4. Your name, as it should appear on the card and the Wall of Creators.
5. Your address: only for news about this firmware, never shown.
6. What it is, in one line.
7. Tick "I installed this release on a real FM-1, and leaving it again works", only if you did.
8. How you tested it: from which firmware, and back to which.
9. The sounds box: only if it carries samples, banks or ROMs.
10. Anything Sven should know: what it is built on, anything unusual.
11. **Check and send.** Then open the confirmation link in the mail from the hub: the check starts only then.
12. The status page shows what is missing and what happens next. A new firmware: put the `verify` code from the mail
    into `fmhub.json` and push.
13. Sven looks at it himself. It goes on the test site first, then live.

## 9. After it is listed

- A new release: tag it and let CI publish it. The hub picks it up within three hours.
- Card changes: edit `fmhub.json` and push. They show within three hours.
- To take it off the hub: mail fw@thefirmwarehub.com, or delete the repository or make it private.
