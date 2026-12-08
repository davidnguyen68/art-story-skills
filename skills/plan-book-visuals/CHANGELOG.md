# Skill 1 changelog — v2 (2026-12-07)

Based on Mai V's package of 4 Dec 2026. All three human approvals (Art Direction, Gate 1, Gate 2) are unchanged.

## Changed
- Validator reads the Approval Log: Art Direction and Gate 1 must be Approved with a version, and the Handoff Map versions must match. New `--handoff` flag also requires Gate 2. The script checks recorded approvals; it never approves.
- Recurring prop rows need only a model sheet (no expressions or face angles).
- Expression Count / Face-angle Count must equal the number of IDs listed (semicolon-separated).
- New step: fit backgrounds to exact 3:4 (outpaint preferred, centre-crop second, never stretch) and record sizes.
- "3x4" accepted; an Excel-converted time value gets a clear message.
- Every error names the puzzle/character and field.
- Handoff Map column "Setting Reference Filename" renamed "Recommended Background"; must equal the recommended view's path.
- Template: removed stale dropdowns (Setting Plan K, L, M and the status list on Width px), added Yes/No on Recommended View and a status list on Approval Status, added Art Direction states to the workflow dropdown.
- New references/gate-checklists.md: must-pass checks for every gate.

## Tested
12 synthetic packages (7 Dec 2026), all results as expected: approvals missing/mismatched, prop row, 2:3 and cropped backgrounds, duplicate view, count mismatch, Excel ratio, wrong recommended background. Not tested: real image generation.

## v2.1 (2026-12-07): fixes from a live ChatGPT test
Each fix comes from a problem seen while running this skill in ChatGPT (Images 2.6, Thinking at High effort, 2-scene test book).
- **23 images in one turn returned 0 usable images** (the tool sent back a fake "report" picture). Phase 3 now requires one image-tool call per turn and one asset per call. New references/chatgpt-runtime.md.
- **The turn ends when the image appears, so self-QA never ran.** New rhythm: QA the previous image at the start of the next turn, then generate the next asset. The user replies `next`.
- **Camera views drifted** (added hearths, stone walls, wrong cameras). Dependent views must pass the accepted anchor image as a reference image, not re-describe it.
- **Self-QA was too strict and sometimes wrong** (it rejected a correct reverse view). Max 2 retries, then the best attempt is kept as `gate2_candidate` with concerns. Nothing is discarded silently, and the human decides at Gate 2.
- **Native size is about 1086 × 1448, not the requested size.** New required `Visual References/generation-log.csv` (native/final size, method, attempts, status). The validator checks it exists, that logged sizes match the files, and that every mapped background is logged. `--handoff` refuses backgrounds still marked gate2_candidate.
- **Testing a whole book was too big for a skill test.** New pilot scope: rows marked `Out of pilot scope` are skipped only when an Approved `Pilot scope` row is in the Approval Log.
- **The image tool can't open sandbox files as edit targets.** Documented: use images shown in the chat, or ask the user to attach them.
- Tests: 6 new cases (no log, size mismatch, candidate before and at handoff, pilot approved, pilot unapproved). Also fixed the test runner's Skill 3 path bug (`s2_happy` → the built Skill 2 package).

### v2.1 hotfix (2026-12-07): hard stop per asset
- **The master cast calibration looped.** ChatGPT rejected composite layouts and calls that returned no image, and did not count them toward the 2-retry budget, so it kept trying (8+ calls). references/chatgpt-runtime.md now sets a hard stop of 5 image-tool calls per asset, counting every call. After that, the best real illustration becomes a gate candidate, or the asset is marked blocked. Two failed calls in a row must be reported (possible usage limit).
- **Image calls after code work in the same turn failed about half the time** ("Image generation failed"). The runtime notes now say to split into a QA/log turn and an image-only turn once a call fails.
- **`--handoff` let character sheet candidates through.** ChatGPT spotted this itself in the pilot: the handoff check refused pending backgrounds but not the 9 pending character files. The validator now applies the same rule to the master cast, every model/face/expression/key-moment sheet, and the per-puzzle character mappings: each needs a generation-log row, and must be accepted at `--handoff`. New test cases S1 Q (x2) and R; suite now 45/45.
- Runtime notes (shared file): ChatGPT stream errors (Retry, resume from files), Stage 0 donor rule, no `pip install` in ChatGPT.
- **ChatGPT treated `next` as approval for new work** (it began rewriting the skills after the run ended) and **a long code step timed out**. Runtime notes: `next` only continues the current run; process one object or image per code cell and save as you go.
- **A failing blocking check was approved under a standing pilot approval** (v2.1 retest: master v03 failed the occlusion check but was logged Approved-pilot after the 2-retry budget ran out). BLOCKING checks now keep going to the 5-call hard stop and then go to the human. No standing approval covers them.

## v2.2 (2026-12-08): helper scripts
- New `scripts/gate.py`: makes the review sheet at Gate A, Gate 1, Gate 2 and Pilot scope (Gate 2 runs the validator), then writes the person's decision into the Approval Log row with the exact checkpoint name. Refuses Approved / Approved-pilot for a version whose sheet is blocked or was never made, and asks for the reviewer's own words as evidence.
- New `scripts/book_plan.py`: writes Book Plan.xlsx from structured data (refuses unknown column names and counts that disagree with their ID lists), fills Handoff Map paths, recommended background, image sizes and approved versions, and writes ratio and version cells as text (repairs a ratio Excel turned into a time).
- New `scripts/image_log.py`: measures every generated image, keeps the native file, fits to exact 3:4 by centre-crop when asked (never stretches), writes generation-log.csv, counts calls and refuses a 6th call for one asset; warns after 2 failed calls in a row.
- New `scripts/handoff.py`: `seal` fingerprints the package at handoff (Skill 2 runs `verify`).
- SKILL.md has a "Helper scripts" table; gate-checklists.md explains how to run a checkpoint with gate.py. All 3 approvals unchanged.
- Tested: 47 new cases in tests/run_v22.sh, all passing.
