# minara-3d-motion-film

A skill (for Claude / Codex) plus working templates for Minara product promo films in the "Cloud Sandbox" style: unified 3D tilt, continuous camera moves, whip-pan transitions, parallax layers, floating UI, a 3D phone with a match cut from live action, and selling points shown as concrete contrasts in one frame.

- `SKILL.md`: the workflow and the rules that matter (read this first).
- `templates/`: the code used for the Cloud Sandbox launch film (Dec 2026): animation page, renderer, audio builder, merge configs.

## Install as a skill
Copy this folder to your skills directory, e.g. `~/.codex/skills/minara-3d-motion-film/`.

## Quick start
```bash
pip install playwright numpy scipy && python -m playwright install chromium
cd templates
python3 render.py stills 8.6 13.6 19.2 22.4   # check frames -> stills/
python3 render.py uiprev preview_v1           # 720p preview of the UI part -> out/
```
Final assembly with intro/outro clips, end card and audio uses the separate `minara-video-merge` skill.
