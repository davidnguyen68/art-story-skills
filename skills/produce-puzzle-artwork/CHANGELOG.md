# Skill 2 changelog — v2 (2026-12-07)

Based on Mai V's package of 4 Dec 2026. All five human approvals (master, object plan, objects, stage 0, psd with Art Team review) are unchanged.

## New setting: round_stack (run.json)
- `1_bottom` = gameplay layer 1 lowest, last layer on top. **DEFAULT, unconfirmed** — confirm once with the Unity importer owner.
- `1_top` = layer 1 on top.
- Rule: an object may only cover objects in its own layer or in lower-stacked layers. Skill 3 groups by layer, so a violation changes the art there.
- The validator uses the default with a visible note; handoff is refused until round_stack is set explicitly.

## Changed
- Reads Background View 1–4 / Recommended View from Skill 1 and records the view used.
- Asks for N and K once, offering Skill 1's recommendation; the user still decides.
- Fit to 3:4, named upscaler and two 100% crops at the master gate.
- HTML plan lists overlapping objects across layers and flags stacking-rule breaks.
- Validator rewritten with stages: `--stage objects` (structure + stacking), `--stage psd` (+ canvas lock, master-vs-rebuild drift in tiles, PSD structure via psd-tools), `--stage handoff` (+ five approvals and explicit round_stack). Clear per-row errors instead of crashes. Empty layers need `empty_layers_accepted`; non-3000×4000 needs `canvas_override_evidence`.
- capabilities.md names psd-tools as a tested PSD writer (Art Team still opens in Photoshop).
- New references/gate-checklists.md: must-pass checks for every gate.

## Requirements
Python 3, Pillow. psd-tools for the PSD check (`pip install pillow psd-tools`); without it the validator notes that the Art Team must confirm the PSD structure in Photoshop.

## Tested
13 synthetic runs (7 Dec 2026), all as expected, including stacking conflict, default round_stack, small canvas, empty layer, moved object, 2 px halo (passes), blank cell, missing PNG, missing approvals, broken PSD. Not tested: real image generation and upscaling.

## v2.1 (2026-12-07): fixes from a live ChatGPT test
- ChatGPT returns about 1086 × 1448, so a 3000 × 4000 master is always an upscale. The validator (psd and handoff stages) now requires run.json `source_size`, plus `upscaler` whenever source_size differs from the canvas. New test case.
- One image-tool call per turn, QA at the start of the next turn, and approved images passed as references (references/chatgpt-runtime.md, gate checklist).

### v2.1 hotfix (2026-12-07): hard stop per asset
- **The master cast calibration looped.** ChatGPT rejected composite layouts and calls that returned no image, and did not count them toward the 2-retry budget, so it kept trying (8+ calls). references/chatgpt-runtime.md now sets a hard stop of 5 image-tool calls per asset, counting every call. After that, the best real illustration becomes a gate candidate, or the asset is marked blocked. Two failed calls in a row must be reported (possible usage limit).
- **Image calls after code work in the same turn failed about half the time** ("Image generation failed"). The runtime notes now say to split into a QA/log turn and an image-only turn once a call fails.
- **Cut-out objects were incomplete.** In the pilot, ChatGPT cut the 8 objects out in code only and filled hidden areas with copied texture, so the workbench lacked its hidden legs and corners and the gears lacked hidden teeth. David spotted it at the objects gate. SKILL.md now requires hidden structure to be drawn (code cut-out, then one image-tool edit per object per turn), and the objects gate checklist adds a "looks whole on its own" check.
- **ChatGPT image edits redraw the whole object** instead of filling only the hidden area. The runtime notes now say to use the edit as a donor for the hidden parts only and to join it to the original visible pixels in code.
- **Donors were judged as whole redraws**, so every object used all 5 calls. The runtime notes now say to judge a donor only on the hidden region and stop at the first usable one.
- **Joins showed colour seams.** The runtime notes add colour matching and edge feathering, and the objects gate checks joins at 100%.
- **Heavily hidden furniture could not be completed cleanly.** After drawing and colour-matching, the workbench and stove still showed registration and geometry problems (ChatGPT itself advised against approving them). Root cause is upstream: the master hid large structural parts. The master prompt now asks for movable objects' structure to stay in view, and the master gate adds an occlusion check that sends the master back for re-composition before approval.
- **ChatGPT stream errors stopped the run** ("Error in message stream", "Something went wrong"). Runtime notes now cover Retry and resuming from the run-folder files.
- **psd-tools could not be installed in ChatGPT** (no package index), so the PSD gate was blocked. Added `scripts/psdlite.py` (Pillow only): writes and reads layered PSD/PSB with groups, offsets, visibility and locks, with a `--selftest` cross-checked against psd-tools. The validator now falls back to it instead of skipping the PSD check. Runtime notes say never to depend on `pip install` in ChatGPT.
- **Stage 0 edit drifted from the master** (moved window, added door and shelves, daylight instead of dusk). Stage 0 now keeps master pixels outside the removed areas and uses edits, or the approved empty background view, only as donors for exposed regions; the gate adds a pixel diff outside removed areas and a 100% seam/perspective/light check.
- **Pilot approvals could pass as production approvals.** Pilot or test-quality approvals are now logged as `Approved-pilot` (or with a pilot / test-quality note); the handoff validator refuses them with a clear message.
- **ChatGPT treated `next` as approval for new work** (it began rewriting the skills after the run ended) and **a long code step timed out**. Runtime notes: `next` only continues the current run; process one object or image per code cell and save as you go.
- **A failing blocking check was approved under a standing pilot approval** (v2.1 retest: master v03 failed the occlusion check but was logged Approved-pilot after the 2-retry budget ran out). BLOCKING checks now keep going to the 5-call hard stop and then go to the human. No standing approval covers them.
- **Movable objects were cut off by the canvas edge** (v2.1 retest: the workbench and stove ran off the frame, so they needed off-canvas placement and redrawn parts). The master prompt keeps every movable object fully inside the frame, and the occlusion check covers cropping by the canvas edge.
- **A failing validator was approved under a standing pilot approval** (v2.1 retest: the PSD stage failed with 175 drift tiles, was logged Approved-pilot, and Skill 3 carried on). Every validator line in the gate checklist is now BLOCKING, and a PSD drift failure goes back to the objects or Stage 0 step that caused it.
- **Stage 0 had no validator** (v2.1 retest: ChatGPT measured the outside-mask diff by hand). New `--stage stage0` compares Stage 0 with the master outside the removed areas (object cut-outs plus a small feather band, or an optional STAGE_0_MASK.png for removed shadows). The psd and handoff stages run it too. Gate 4 gets a BLOCKING Auto line.
- **`transforms_baked` written as yes failed the objects stage 8 times** (v2.1 retest). The validator now accepts true/false, yes/no and 1/0, and the error names the value it got.

## v2.2 (2026-12-08): helper scripts
- New `scripts/gate.py`: review sheet for master, object plan, objects, stage 0 and psd (objects, stage 0 and psd run the validator), then logs the decision in approval-log.csv in the exact format. Refuses Approved / Approved-pilot while a validator or BLOCKING line fails or a line is unmarked, re-runs the validator before logging, and asks for the reviewer's words. On the real retest files it blocks the psd checkpoint on the 175-tile drift and refuses the Approved-pilot that the retest logged.
- New `scripts/donor_patch.py` (Pillow + numpy): `stage0` and `object` modes. Registers the donor to the master (scale and shift), matches colour on a band next to the join, blends a thin band inside the area the Stage 0 validator allows, and proves 0 pixels changed outside it; refuses a donor that does not line up. Writes a JSON report.
- New `scripts/assemble.py`: `objects` writes the cropped PNGs, object_manifest.csv and layer_inventory.csv from full-canvas layers or cut-outs with offsets (hidden_geometry filled from donor_patch reports; off-canvas pixels need an explicit edge exception); `psd` writes reconstruction.png and the PSD (contiguous technical groups, hidden master on top), reopens it with every reader available and runs the validator; `verify` cross-checks readers.
- New `scripts/image_log.py` (master: `--size 3000x4000` writes run.json source_size and upscaler) and `scripts/handoff.py` (`verify` the Skill 1 package at intake, `seal` at handoff).
- psdlite.py now has one source in shared/scripts (unchanged).
- All 5 approvals unchanged. Tested: tests/run_v22.sh and tests/real_retest.py.
