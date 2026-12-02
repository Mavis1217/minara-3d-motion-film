---
name: minara-3d-motion-film
description: Build Minara product promo films (UI animation between live-action/AIGC clips) with the Cloud Sandbox 3D camera style: unified tilt, whip pans, parallax, floating UI, 3D phone, concrete selling-point visuals.
---

# Minara 3D motion film (Cloud Sandbox style)

Use when the user asks for a Minara use-case / launch film, or says "像 Cloud Sandbox / copytrading 那条的运镜". Reference film: Minara Cloud Sandbox launch (Dec 2026). Working code is in `templates/` (see "Template map" at the end): start from it instead of rebuilding.

## 0. Understand the message first
- Read the brief + script in OliviaPp8/minara-usecases (private: read via a browser signed in to GitHub, `github.com/OliviaPp8/minara-usecases/raw/main/<path>`). Olivia's versions are final.
- State in one line the ONE thing the film must land, and rank selling points: lead (the hook viewers feel) vs support (trust / safety / performance).
- For every selling point, design a **concrete contrast inside one frame** (e.g. laptop asleep + phone awake with the same chat; Agent card "Off" + order route to exchange "Order accepted"; one machine with owner avatar among grey machines + key into a vault; machine with exchange nodes + clock fast-forwarding). Propose this to the user before a big rebuild.
- Copy: use real UI strings from the code where they exist; flag every line you invent. Keep on-screen text minimal.

## 1. Build: one HTML page, deterministic `seek(t)`
- 1920×1080 stage, light `#F2F2F2` background, Geist font, palette white / grey #8A8D92 / black #15171A, green #07B56A only for success / online.
- No live animation: every element is a pure function of time `t` set inside `seek(t)` (scene functions `s2(t)`, `s3(t)`…). Easing helpers: `p01, lerp, outC, outQ, outBack, inOut, sm, sm2`.
- Captions (`.cap`, bottom) and headlines (`.ost`, top) live in a flat overlay per scene, NOT inside the 3D camera, so they stay readable.

## 2. Camera rig (the look)
- Each scene `<section>` gets `perspective: 2300px`; its content is moved into a `.cam` div (`transform-style: preserve-3d`); text goes to `.ovl`.
- `camFor(scene, t)` returns `{rx, ry, rz, s, x, y}`: **one tilt direction for the whole film** (rx positive = top away, ry negative), drifting slowly toward flatter values through each scene; small dolly `s`.
- Push-in on the key moment (e.g. dialog open: `s += 0.06`, small x/y), ease back after.
- Final end card / logo returns to flat (rx=ry=0).
- Depth layers via the CSS `translate` property (`el.style.translate = '0 0 Zpx'`): glow -260, rings -160/-200, background machines -220, floating cards +90…+150, lifted dialog +110 → parallax as the camera moves.
- **Measure flat, then tilt**: at the start of every seek reset all `.cam`/section transforms and set `perspective: none`, run the scene functions (they measure `getBoundingClientRect` for cursor targets), then restore perspective and apply camera transforms. Otherwise cursors miss buttons.
- Elements that must float above a window with `overflow: hidden` (dialogs) are moved out of it to camera level; the cursor rides at the same Z while it works that element.

## 3. Transitions: whip pans
- `TRANS = [[time, from, to, [dx, dy]], …]`, alternate directions (up, left, down…). Overlap window ±0.34s, both scenes visible.
- Outgoing: translate toward dir by ~1 screen, rotate (ry = -dx·26°, rx = dy·22°), push back in Z, fade out late. Incoming mirrors it from the opposite side. Blur peaks at ~7px mid-pan (`filter: blur` on the section). Smootherstep easing.
- Live action → UI: **match cut** on an object (phone). Measure the clip's last frame and set the UI phone's start scale/translate to match exactly; hold ~0.1s before settling.

## 4. 3D phone
- Phone inside `#phoneTilt` (real width/height, `transform-style: flat` — a 0×0 flat layer clips its children in headless Chromium).
- Thickness: one body slab behind the phone offset by `-T·sin(ry)`, `T·sin(rx)` (T≈20). Do NOT stack many Z layers (z-fighting / plane splits in software rendering).
- Glass glare: diagonal white gradient band inside the screen, translateX driven by the tilt. Soft floor shadow ellipse below.
- Motion: flat at the match cut, then ease into ry≈-16°, rx≈7° with slow sinusoidal sway; a small turn toward camera when the app opens.

## 5. Render and check
- Playwright Chromium (`--disable-lcd-text --font-render-hinting=none`), call `seek(t)` per frame and screenshot.
- Preview: 1280×720 @30fps (dsf 2/3) until the user says export. Final: 1920×1080 @60fps (dsf 1); split long ranges into parts rendered in parallel, each with its OWN temp file name, then concat with `-c copy`.
- Before sending, look at a contact sheet of key frames + every transition (layout clashes, text over busy areas, clipped elements, cursor on target). Keep motion calm: no flicker, no strobe.

## 6. Voiceover, captions, SFX, music
- Split the user's VO at real pauses (silencedetect + RMS dips); never cut inside a phrase (check the dip isn't a stop consonant). Place each line on its picture beat; **captions start with their VO line**.
- SFX: synthesize originals (whoosh per whip pan, ticks for clicks/slider, soft chimes for success), kept ~5 dB+ under the VO; the user dislikes loud whooshes.
- Music: prefer the user's own track. If none, real-instrument samples (soft piano), never synthetic "electronic" tones; note any CC-BY attribution. Duck under VO with sidechain.

## 7. Merge
- Use the `minara-video-merge` skill (`~/.codex/skills/minara-video-merge`): intro / body / outro, per-clip audio overrides, built-in end card. Shorten `ending_seconds` when the outro is short so the person is still visible.
- Audio-only changes: remux with the skill's audio graph and `-c:v copy` instead of re-running the slow merge. Small picture fixes inside the body: overlay the re-rendered body section onto the final with `enable='between(t,a,b)'`; re-run the full merge only if a change touches a crossfade.

## 8. Cover (16:9)
- Minimal text: the Minara lockup + ONE result-style headline (e.g. "Laptop closed. Agent still on.") + optional small "Minara Cloud Sandbox". Either product elements in one tight overlapping cluster, or a live-action frame with text on the calm area (sky / dark street) behind a light gradient, set large. Avoid frames showing third-party logos (e.g. Apple on a laptop).

## Template map (`templates/`)
| File | What it is | Where to look |
|---|---|---|
| `film.html` | The Cloud Sandbox UI film. Scenes S2 (phone), S3 (private machine), S4 (web close position), S5 (markets + end). | `camFor`, `TRANS`, `seekMain` (measure-flat-then-tilt), `phoneRig`, the v4/v5 restructure block that builds `.cam` / `.ovl` |
| `render.py` | Playwright renderer. `python3 render.py stills 7.0 9.5` (check frames), `uiprev <name>` (720p preview), `body <t0> <t1>` (1080p60 part), `k1ov25` (transparent headline overlay for a live-action clip). | `page_for`, `preview`, `body` |
| `audio_build.py` | VO placement (`SEG`: cut window, speech onset, film time, text, source) + synthesized SFX cues (`put(...)`), writes the mix and per-clip slices for the merge skill. | `SEG`, the cue list |
| `merge/merge.example.json` | Input for `minara-video-merge` (intro / body / outro, audio overrides, ending 2.6s). | |
| `merge/audio_remux_*.txt` | ffmpeg `-filter_complex_script` graphs to replace only the audio of a merged film (voice only, or voice + user BGM with fade-in and sidechain ducking). | |
| `fonts/` | Geist (SIL OFL). | |
| `assets/` | `minara-logo.png` (round avatar) and `minara-logo-text-light.png` (avatar + wordmark, light mode). | |

Needs: Python 3, `playwright` + Chromium, `numpy`, `scipy`, ffmpeg.
