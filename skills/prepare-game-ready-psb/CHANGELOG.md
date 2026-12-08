# Skill 3 changelog — v2 (2026-12-07)

Based on Mai V's package of 4 Dec 2026. All four human approvals (sample guidelines, guideline PSD by the Art Team, PSB, game import) are unchanged.

## New settings
- `round_stack` read from the Skill 2 run.json: Layer_k groups ordered with Layer_1 at the bottom (`1_bottom`, **DEFAULT, unconfirmed**) or top (`1_top`).
- `gl_position`: `below_obj` (GL group under OBJ so a placed object covers its hint, **DEFAULT, unconfirmed**) or `above_obj`.

## Changed
- New validator scripts/validate-guidelines.py with stages `sample`, `full`, `psb`: BG/GL/OBJ structure and order, names 1…N and GL_1…GL_N, same-layer pairing, ownership vs Skill 2, artwork unchanged after regrouping, same-layer hint collisions (1 px gap), colour, edge margin, genuine PSB header (version 2) and no extra layers.
- PSB route: export in Photoshop (Save As → Large Document Format) until a scripted route passes a Photoshop open test.
- 900 × 1200 derivative: redraw hints at their own approved thickness instead of scaling 5 px to 1.5 px.
- Pinocchio-specific test case made general; approval-log template aligned with Skill 2.
- New references/gate-checklists.md: must-pass checks for every gate.

## Requirements
Python 3, Pillow, psd-tools.

## Tested
9 synthetic cases (7 Dec 2026), all as expected: good PSD (full and sample), wrong round order, colliding hints, missing/misplaced GL, wrong colour, wrong gl_position, renamed PSD, header-only PSB. Not tested: Photoshop export, Unity import.

## v2.1 (2026-12-07)
- Added references/chatgpt-runtime.md. Skill 3 steps are code steps (no image tool), and the PSB still has to be exported in Photoshop.
- Fixed the test runner bug that made the two "good PSD" cases fail (wrong Skill 2 input path).

### v2.1 hotfix (2026-12-07): hard stop per asset
- **The master cast calibration looped.** ChatGPT rejected composite layouts and calls that returned no image, and did not count them toward the 2-retry budget, so it kept trying (8+ calls). references/chatgpt-runtime.md now sets a hard stop of 5 image-tool calls per asset, counting every call. After that, the best real illustration becomes a gate candidate, or the asset is marked blocked. Two failed calls in a row must be reported (possible usage limit).
- **Image calls after code work in the same turn failed about half the time** ("Image generation failed"). The runtime notes now say to split into a QA/log turn and an image-only turn once a call fails.

## v2.1 hotfix (continued)
- **No PSD/PSB writer in ChatGPT**: added the same `scripts/psdlite.py`, which writes a genuine PSB (version 2) and reads it back; the validator uses psd-tools if installed, else psdlite. The Art Team still opens the PSB in Photoshop before import.
- Runtime notes: ChatGPT stream errors (Retry, resume from files), Stage 0 donor rule, no `pip install`.
- **ChatGPT treated `next` as approval for new work** (it began rewriting the skills after the run ended) and **a long code step timed out**. Runtime notes: `next` only continues the current run; process one object or image per code cell and save as you go.
- **A failing blocking check was approved under a standing pilot approval** (v2.1 retest: master v03 failed the occlusion check but was logged Approved-pilot after the 2-retry budget ran out). BLOCKING checks now keep going to the 5-call hard stop and then go to the human. No standing approval covers them.
- **Skill 3 carried on from a Skill 2 PSD that failed its validator** (v2.1 retest: 175 drift tiles, logged Approved-pilot). Intake now has a BLOCKING line: Skill 2 `validate-package.py --stage psd` (or `--stage handoff` for production) must pass on the received run folder. All validator lines in the gate checklist are BLOCKING, and no standing, pilot or test-quality approval covers a failing BLOCKING line.

## v2.2 (2026-12-08): helper scripts
- New `scripts/gate.py`: intake check (runs the bundled Skill 2 validator) and review sheets for sample guidelines, guideline psd, psb and game import (the first three run validate-guidelines.py). Game import cannot be logged as Approved without `--evidence-file`.
- New `scripts/validate-skill2-package.py`: an exact copy of the Skill 2 validator, so the intake BLOCKING line can run inside Skill 3.
- New `scripts/assemble.py game`: writes id-mapping.csv and the guideline PSD or a real PSB (BG; GL/Layer_k/GL_n; OBJ/Layer_k/n) from the Skill 2 package and the guideline pieces, using round_stack and gl_position, inventories the reopened file and runs the validator. On the real retest files it rebuilt the PSB identical layer for layer.
- New `scripts/handoff.py`: `verify` the Skill 2 package at intake (`--production` refuses a pilot package), `seal` at the end.
- All 4 approvals unchanged.
