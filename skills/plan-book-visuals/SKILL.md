---
name: plan-book-visuals
description: Analyse a storybook TXT and a folder of visual references, propose an Art Direction TXT for approval, build a detailed XLSX Book Plan, then generate four background views per puzzle and character model, face-angle, expression and key-emotion sheets for a consistent Skill 2 handoff. Use for book-level puzzle planning and visual reference packages, not master puzzle artwork or PSD/PSB production.
---

# Skill 1 — Plan Book & Visual References

Create a book-level package that lets any artist start any approved puzzle with consistent settings, characters and story states.

Read references/source-precedence.md at intake, references/output-specification.md before producing artifacts, references/quality-checks.md before every approval request and references/gate-checklists.md at every gate: each gate has must-pass checks that are completed and shown to the reviewer before approval is requested. When running inside ChatGPT, read references/chatgpt-runtime.md before Phase 3 and follow it: one image-tool call per turn, QA the previous image at the start of the next turn, anchors passed as reference images, best attempt kept for the gate. Use references/usage-examples.md for routing examples and references/adaptability-validation.md for validation limits. Copy assets/Book Plan.xlsx for each run. Never populate the reusable template with production-book content.

## Helper scripts (use them; do not do these steps by hand)

| Step | Command |
|---|---|
| Write the Book Plan | `python scripts/book_plan.py write <run> --data plan.json` (column names exactly as in the template; it refuses unknown names and counts that disagree with their ID lists, and writes ratio and version cells as text) |
| After every image-tool call | `python scripts/image_log.py add <run> --asset <id> --file <download> --out "Visual References/..." [--fit crop]` (`--ratio any` for character sheets). It measures the real size, fits to exact 3:4 (never stretches), keeps the native file, writes generation-log.csv and counts calls. A call that returned nothing: `image_log.py failed`. It refuses a 6th call for one asset. |
| Before Gate 2 | `python scripts/book_plan.py fill <run>` fills Handoff Map paths, recommended background, sizes and approved versions from the files and the Approval Log |
| Every checkpoint | `python scripts/gate.py check <run> --gate <art direction\|book plan\|visual references\|pilot scope> --version <v> --mark 1=pass ...` makes the review sheet; after the person answers, `python scripts/gate.py log <run> --gate ... --version <v> --status Approved --reviewer <name> --evidence "<their words>"` writes the Approval Log row |
| Handoff | `python scripts/handoff.py seal <run>` after the clean `--handoff` validation |

`gate.py` never approves. It refuses to log an approval for a version whose review sheet is BLOCKED or was never made.

## Inputs and boundary

Require a complete storybook in TXT format, a folder of photo/design/illustration references, and confirmed production requirements. Accept a folder upload, ZIP or accessible folder location. Inventory and visually inspect every supplied reference; never infer visual content from filenames. Resolve unreadable files or material conflicts before deriving style. An Art Direction text file is not a required input: create it from the folder.

Collect title, author, edition/translation, source provenance, scope, exact puzzle count or range, narration language/length, audience, adaptation constraints and canvas requirements. Default background references to PNG at 3:4 portrait; honour explicit project overrides. Do not invent a default pixel size, narration length, book, style or puzzle count. Preserve explicit current-run answers and ask only for missing/conflicting essentials.

Produce Art_Direction.txt, Book Plan.xlsx, actual background and character PNG references, and exact per-puzzle mappings. Backgrounds establish environment continuity; they are not final master artwork or reconstructed Stage 0. Leave character action, small story props, gameplay-object selection, extraction, production BG reconstruction, PSD, PSB and guidelines to later skills.

## Approval and version rules

Use three versioned approval checkpoints in this order:

1. Art Direction Approval — approve Art_Direction.txt before Book Plan creation.
2. Gate 1 — Book Plan Approval — approve the complete detailed workbook before reference-image generation.
3. Gate 2 — Visual Reference Package Approval — approve the background/character images and complete mapping before Skill 2.

Record reviewer, date, version, status and affected outputs in Approval Log. Silence, file existence and partial feedback are not approval. Stop at each approval checkpoint until explicit approval is received. Already supplied explicit approval counts. Identify review candidates clearly; name the next step and exact approval needed. Mark HANDOFF READY only when all completion conditions hold.

Track intake verified, Art Direction awaiting approval/approved, Book Plan awaiting approval/approved, visual references in progress, visual package awaiting approval, and ready for Skill 2. Reopen only affected approvals when source, count, style, setting geometry or character designs change.

## Phase 1 — investigate references and propose Art Direction

Inspect the whole reference folder and distinguish transferable style from depicted subject matter. Explain which reference contributes which rule; identify contradictions and proposed resolutions. Do not silently choose between material conflicts or import characters, logos or objects merely because they appear in an example.

Write an actual UTF-8 Art_Direction.txt with reference filenames, overall mood, medium/rendering, palette, linework/texture, lighting, character proportions/facial treatment, environment/material rules, composition/density, continuity rules, avoid rules and technical requirements. Distinguish observed reference evidence from proposed synthesis. Retain any supplied artist instructions and record their scope. Submit a named version and obtain approval before planning.

## Phase 2 — read the full book and create the detailed Book Plan

Read the complete TXT source; do not plan from remembered plot. Verify source identity, completeness and adaptation scope. Request a readable complete TXT or explicitly narrower scope if necessary. Assess whether the target supports distinct meaningful beats. Explain padding, repetition, merges and omissions; obtain a decision before changing the agreed count. For a range, propose one exact count for Gate 1.

Fill all six tabs: Overview, Puzzle Plan, Character Plan, Setting Plan, Handoff Map and Approval Log. Write them with `python scripts/book_plan.py write`. Keep each puzzle chronological with one beat, location and focal action. Specify source passage, narration, setting/time/weather, characters, costume/story states, emotion, focal action, essential visual facts, composition recommendations and continuity locks. Record object targets as recommendations only. Separate book-required facts from camera recommendations and later Skill 2 decisions.

Plan exactly four background views for every puzzle. Propose angle AND shot distance (close, medium, wide) based on story content, focal action, mood and usable character space. Follow specific artist camera advice over AI proposals. Mark one recommended view. For repeated locations, propose fresh story-relevant compositions and framing while preserving the same established geometry, landmarks, materials and furniture. Do not substitute a shared four-image setting pack for per-puzzle coverage without explicit user agreement.

Plan character coverage against every puzzle: list and count distinct required expressions, required face angles, costumes, transformations, story states and key emotional performances. Give expressions/angles/moments stable IDs and puzzle links. Distinguish, for example, fear of discovery from grief or protective concern; do not reduce all emotional moments to generic happy/sad/angry faces. Reuse truly equivalent expressions without omitting distinct requirements. Separate sheets are the standard; do not require every possible angle-expression combination if the book does not need it.

Present the coverage plan within the Book Plan for review. Run Gate 1 checks, deliver the workbook, request explicit approval and stop before generating images.

## Phase 3 — generate backgrounds and character references

Generate one asset per image-tool call and one call per turn; never request several assets, a package or a summary image in one call. QA each image before generating anything that depends on it. Allow at most two retries per asset, then keep the best attempt as a Gate 2 candidate with written concerns; never discard an attempt silently. Reject any output that contains report text, panels or claimed file counts. Log every attempt with `python scripts/image_log.py` (it writes `Visual References/generation-log.csv`, columns: asset_id, file, native_width, native_height, final_width, final_height, method, attempts, status; method = native, outpaint, crop or upscale; status = accepted, gate2_candidate, rejected or blocked). If the user approves a pilot subset, mark the other puzzles `Out of pilot scope` in Row Status and log a `Pilot scope` approval (see references/chatgpt-runtime.md).

Use the approved Art Direction, current reference folder and Gate 1 Book Plan. Supply actual visual references to generation; a style label alone is insufficient. Require actual images; text prompts and filenames alone cannot complete this phase. If generation is unavailable, explain the blocker without claiming completion.

### Four background views per puzzle

Generate four distinct PNG images per puzzle at the approved ratio (default 3:4 portrait). If the image tool cannot return the exact ratio (for example 1024 × 1536 is 2:3), fit every image to the exact ratio before saving: first choice, extend the sides with matching scenery (outpaint) so nothing is lost; second choice, centre-crop to the largest exact 3:4 (width divisible by 3, height = width × 4 ÷ 3). Never stretch. Record the original and final pixel size in Setting Plan (Width px / Height px) and note the method in Artist Direction. Establish and review the first view of a setting before generating dependent views; use approved anchors for later puzzles in the same location. Keep the same physical space across cameras. Preserve doors/windows, architecture, routes, landmarks, major furniture, materials and lighting logic; record intentional time/weather/story-state changes. A close shot may reveal less environment but must remain spatially consistent.

Exclude characters, dominant story action, small decorative props, scattered tools, small story/gameplay objects, UI and labels. Include only architecture/landscape and a few large elements necessary to define the scene. Keep room for later characters and gameplay objects. Do not add clutter merely to fill space. Do not call these finished Stage 0 assets. Log all four view IDs, angle, shot distance, purpose, artist instructions, file version and recommended view in Setting Plan.

### Character coverage

Create and review a master-cast calibration image for identity, style and relative proportions. Then generate separate readable PNG sheets:

- Model sheets with full-body front, three-quarter, side and back, plus necessary costumes/states.
- Face-angle sheets with front, three-quarter and profile and the looking-up/down or other angles required by the book.
- Labelled expression sheets covering every counted required expression per character.
- Dedicated key-moment references where a specific emotional performance needs more detail than the expression sheet provides.

Cover every character appearing in the plan; give scene-only characters proportionate coverage, but do not leave required puzzle appearances undefined. Keep identity, age, anatomy, proportions, facial landmarks, palette and costume stable across all sheets. Map every required expression, angle and key moment to a specific sheet and panel ID in Character Plan. List IDs separated by semicolons; Expression Count and Face-angle Count must equal the number of IDs listed. A row whose Reference Priority is Recurring prop needs only a model sheet (no expressions or face angles). Do not crowd unreadable panels onto one sheet. Character sheets need not use the background portrait ratio; choose layouts that preserve readability and disclose dimensions.

## Phase 4 — complete and approve the handoff

Map each puzzle to exactly four background files, its recommended view (copy that view's exact path into Recommended Background), required characters, sheet/panel IDs, expression and face-angle IDs, key-moment references, costumes/states, continuity locks, Art Direction version and Book Plan version. Include the image assets, not just external links.

Run `python scripts/book_plan.py fill <run-folder>`, then `python scripts/validate_run_package.py <run-folder>` before requesting Gate 2 (`gate.py check --gate "visual references"` runs it for you); it must print the pass line with zero issues. It also checks that Art Direction and Gate 1 are recorded as Approved with versions that match the Handoff Map. After Gate 2 is explicitly approved and logged, run it again with `--handoff`; only a clean `--handoff` run plus the human approval allows HANDOFF READY. Then run `python scripts/handoff.py seal <run-folder>`. The script reads approvals; it can never give one. Also perform the visual and narrative checks in references/quality-checks.md: automated structure checks cannot establish spatial consistency, emotional accuracy or human approval. Resolve blockers before requesting Gate 2 approval.

Deliver Art_Direction.txt, Book Plan.xlsx and Visual References in one organised folder; ZIP on request. Keep indexes and approvals in the workbook. After explicit Gate 2 approval, mark ready for Skill 2. Any artist must be able to select a puzzle and find its exact environment views and character performance references without rereading the book.
