---
name: prepare-game-ready-psb
description: Prepare partial object guidelines, matched GL/OBJ gameplay groups, an editable production PSD and verified PSB/import handoff from a final approved Skill 2 puzzle package. Use for Skill 3 setup or puzzle production; excludes book planning, artwork generation and unapproved object or gameplay redesign.
---

# Skill 3 — Prepare Guidelines & Game-Ready PSB

Run once per final approved puzzle PSD. Read [the contract](references/contracts.md), [the selected production profile](references/art-story-profile.md), and the extracted rules and precedence from [AS Puzzle Design Guideline 2025](references/as-puzzle-design-guideline-2025.md). Building this reusable skill needs no book or test PSD; executing it requires an approved input and actual editing/export capabilities.

## Intake and continuation
Select the user's Skill 2 package and run `python scripts/handoff.py verify <skill2-run>`; read its manifest, locked gameplay map, approval evidence, accepted master/reconstruction and actual PSD. Preserve original files and record hashes in a new versioned output folder. Resume from the earliest invalid stage; reuse explicit choices and approvals.

Derive N, K, IDs and ownership from the accepted handoff and validate against reopened layers. Do not ask users to re-enter reliable values or impose 30/3, 20–60 or 3–5 defaults. Ask only for missing or conflicting essentials. A filename is not approval.

Preserve the 3000 × 4000 working canvas unless an explicit override was accepted. Never silently resize for import; a selected derivative profile gets its own files and coordinate mapping.

Check the all-movables-hidden view: characters, furniture and owner fragments must disappear unless explicitly approved as static in Skill 2. A hand occluder cannot stay permanently visible after its character disappears. Do not split characters, add IDs, repair missing owners or change gameplay allocation here; return an exact correction request to Skill 2 when blocked.

Inspect the actual approved guideline/structure example, not just its filename. Record contour treatment, stroke width, color, opacity, safe-zone geometry, import size and naming profile using [the brief](assets/run-brief.md). The source register's numeric examples do not resolve a missing current profile.

## Helper scripts (use them; do not do these steps by hand)

| Step | Command |
|---|---|
| Intake | `python scripts/handoff.py verify <skill2-run>` (add `--production` for a production run), then `python scripts/gate.py check <run> --skill2 <skill2-run> --gate intake --version v01 --mark ...`, which runs the bundled copy of the Skill 2 validator (`scripts/validate-skill2-package.py`) |
| Build the game file | `python scripts/assemble.py game <run> --skill2 <skill2-run> --guidelines <folder of GL pieces> [--out NAME.psb] [--gl-position below_obj\|above_obj]` writes id-mapping.csv and the PSD or real PSB in the right order, inventories the reopened file and runs the validator |
| Check any PSD/PSB | `python scripts/assemble.py verify <file>` opens it with every reader available and checks they agree |
| Every checkpoint | `python scripts/gate.py check <run> --gate <sample guidelines\|guideline psd\|psb\|game import> --version <v> --file <psd/psb> --skill2 <skill2-run> --mapping id-mapping.csv --mark ...`, then `gate.py log ... --evidence "<their words>"` (game import also needs `--evidence-file`) |
| Handoff | `python scripts/handoff.py seal <run>` |

`gate.py` never approves. It refuses to log an approval for a version whose review sheet is BLOCKED or was never made.

## Layer order settings
Two settings fix the stacking order of the game file. Read `round_stack` from the Skill 2 run.json: `1_bottom` puts GL/Layer_1 and OBJ/Layer_1 lowest, `1_top` puts them highest. **Default: `1_bottom` (unconfirmed).** `gl_position`: `below_obj` puts the whole GL group under the OBJ group so a placed object covers its hint; `above_obj` is the alternative. **Default: `below_obj` (unconfirmed).** Record both in run-brief.md with who confirmed them; until the game-importer owner confirms, label them DEFAULT in every review. Never change them silently; the validator checks the file against them.

## Guideline settings before production
Before starting a new Skill 3 production run, ask the user for guideline thickness in pixels and guideline color. If either setting is already explicit for this run, reuse it and ask only for the missing setting. State the fallback in the question: 5 px at the 3000 × 4000 working canvas and white (#FFFFFF). Give the user an opportunity to answer; if they leave a setting unspecified or request defaults, apply that setting’s fallback and record it as a default, not an explicit choice. Do not repeatedly block on these optional preferences. Current user choices and these defaults override the historical 15 px profile. Reuse recorded settings when resuming the same run.

## Workflow
1. Validate PSD structure and compare objects, pixels, masks/effects, dimensions, offsets, z-order and ownership with accepted files. Establish a baseline actual composite with reference layers hidden.
2. Plan partial contour cues using distinctive silhouette segments, corners and orientation anchors. Make representative and per-gameplay-layer previews. Run `python scripts/validate-guidelines.py <sample.psd> <skill2-run> <id-mapping.csv> --stage sample --color <hex> --margin <px>`; zero errors (colour, edge margin, same-layer collisions) before asking for visual approval of the sample. Review labels are allowed only in review outputs.
3. Generate one separate editable GL layer per object from its accepted contour. Separated strokes can share one GL layer. Simplify irrelevant details; do not substitute full outlines, automatic perimeter percentages or decorative interior drawings. Handle transparent/abstract objects with visual inspection rather than blind alpha thresholding.
4. Build final GL/Layer_1…Layer_K and OBJ/Layer_1…Layer_K groups for the Art Story profile with `python scripts/assemble.py game`, preserving locked ownership and render order. Stack top-level BG, then GL and OBJ in the `gl_position` order, and order the Layer_k groups by `round_stack`. Skill 2 file names `Layer 0` and folders `Layer_01` map to `BG` and `Layer_1`. Map descriptive Skill 2 IDs to unique numeric object names and GL_n. BG stays bottom, full-canvas and outside both groups. Keep the reference hidden in the working PSD and out of production import assets.
5. Reopen independently and run `python scripts/validate-guidelines.py <psd> <skill2-run> <id-mapping.csv> --stage full --color <hex> --margin <px>`; it must report zero errors. Audit N one-to-one pairs, names, group ownership, alpha, coordinates, visibility and all accepted artwork pixels. Render actual cumulative completion states and GL-only/per-layer overlays. Check same-layer strokes for touching/crossings, thickness, margins and useful partial cues. If grouping changes depth and cannot preserve appearance, flag it; never silently change the gameplay map or flatten the artwork.
6. Obtain Art Team visual/open review of the completed guideline PSD. Apply authorized corrections and synchronize guideline exports, mapping, previews and QA. Artwork or ownership changes invalidate affected upstream approvals; use [recovery rules](references/qa-and-recovery.md).
7. Export genuine PSB. The bundled `scripts/psdlite.py` writes a genuine PSB (version 2) with groups and layers and reads it back; use it to produce the PSB in ChatGPT or wherever Photoshop is not available, then run the validator below. It has not yet passed a Photoshop open test, so the Art Team still opens the PSB in Photoshop before it counts as import-ready. The Photoshop route is: the artist opens the approved guideline PSD in Photoshop, File → Save As → Large Document Format (*.psb), with hidden reference/review layers deleted first. Mark export pending until the file exists. Then run `python scripts/validate-guidelines.py <file.psb> <skill2-run> <id-mapping.csv> --stage psb`; it checks header version 2, no extra layers, structure and unchanged artwork. A scripted route may replace Photoshop only after its output passes this check AND opens correctly in Photoshop. Reopen PSB and validate full structure and rendering. Use the selected import checklist; distinguish file QA from actual target-game import. Record human approval with artifact version and evidence before final handoff.

## Capability and completion rules
Use an actual layered writer and independent reader or Photoshop; smoke-test two layers with transparency, offsets, groups, locks and visibility before production. Verify preservation of any masks/effects needed by the input; do not silently rasterize away editability. The skill does not install Photoshop, an image engine or a game importer.

Never rename PSD to PSB, return a flattened substitute, infer successful import from a file save, or claim old test reports validate this installation. Keep separate statuses: PSD ready for review; PSD approved / PSB export pending; PSB ready for import test; game-import verified. If a capability is missing, finish independent work and state the exact remaining step.

At every sample-guideline, completed-guideline PSD, PSB or import review gate, lead the user-facing delivery with: **APPROVAL REQUIRED — This is not the final output. Review and approve `<artifact/version>` before `<next step>`.** If approval, correction, export or import verification remains, label the package **NOT READY FOR HANDOFF** and name the exact next action. Only after the selected exit contract is satisfied, lead with: **HANDOFF READY — Skill 3 is complete and the approved package is ready for game import/production.** Do not use a filename, successful save, reopen check or structural validation as a substitute for the required human or target-environment approval.

Read [gate checklists](references/gate-checklists.md) at every gate. In ChatGPT follow [the runtime rules](references/chatgpt-runtime.md); guideline drawing, regrouping and validation are deterministic code steps, so no image-tool call is needed, and the PSD/PSB can be written with psd-tools or the bundled `scripts/psdlite.py`; the Art Team still opens the PSB in Photoshop. The validator needs Python 3 and Pillow, and reads files with psd-tools if installed, else with psdlite. See [QA and recovery](references/qa-and-recovery.md), [stage prompts](references/stage-prompts.md), and [source decisions](references/sources.md). New skill validation and real production validation are different.
