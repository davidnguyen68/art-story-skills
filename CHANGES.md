# What changed: v1 → v2.1, in simple terms

**v1** is Mai V's original package (4 Dec 2026). **v2** came from a careful review with tests (7 Dec 2026). **v2.1** came from running the skills for real in ChatGPT on one test puzzle (7 Dec 2026).

The 12 human checkpoints are exactly the same in every version. Nothing was removed. The changes add checks, fix gaps, and make the skills work reliably inside ChatGPT.

```mermaid
timeline
    title How the skills got here
    4 Dec 2026 : v1 · Mai V's original 3 skills
    7 Dec 2026 morning : v2 · Review and tests (34 test cases)
                       : Layer order rule, approval checks, Skill 3 validator
    7 Dec 2026 afternoon : v2.1 · Live ChatGPT pilot on 1 puzzle
                         : 19 problems found, 19 fixes
    7 Dec 2026 evening : v2.1 retest of Skill 2 and 3 in ChatGPT
                       : 5 more fixes, 62 test cases, all passing
```

## The big picture

```mermaid
flowchart TB
    subgraph V1["v1 · what was missing"]
        a1["Scripts checked file names,<br/>not approvals or pixels"]
        a2["Skill 2 ignored the 4<br/>background views from Skill 1"]
        a3["No rule for which game layer<br/>sits on top"]
        a4["Skill 3 had no checker,<br/>no proven way to make a PSB"]
        a5["Written as if the AI can make<br/>many images at once"]
    end
    subgraph V21["v2.1 · what is there now"]
        b1["Validators check approvals,<br/>picture size, and pixel drift"]
        b2["Skill 2 starts from the<br/>approved background view"]
        b3["round_stack and gl_position settings,<br/>checked by both skills"]
        b4["Skill 3 validator plus psdlite.py,<br/>which writes real PSD and PSB files"]
        b5["ChatGPT rules: one image per turn,<br/>hard stops, donor-only edits"]
    end
    a1 --> b1
    a2 --> b2
    a3 --> b3
    a4 --> b4
    a5 --> b5
```

## New files in each skill

| Skill | New files |
|---|---|
| 1 · Plan Book & Visual References | `CHANGELOG.md`, `references/gate-checklists.md`, `references/chatgpt-runtime.md` |
| 2 · Produce Puzzle Artwork & PSD | `CHANGELOG.md`, `references/gate-checklists.md`, `references/chatgpt-runtime.md`, `scripts/psdlite.py` |
| 3 · Guidelines & Game-Ready PSB | `CHANGELOG.md`, `references/gate-checklists.md`, `references/chatgpt-runtime.md`, `scripts/validate-guidelines.py`, `scripts/psdlite.py` |

Each skill's `SKILL.md`, validator and templates were also updated. The details are in each `CHANGELOG.md`.

---

## v2: review fixes (before any real run)

| # | Problem in v1 | What v2 does |
|---|---|---|
| 1 | The scripts passed a package even when nobody had approved it | Validators read the approval log. A checkpoint counts only if it is marked Approved with a version. |
| 2 | Skill 2 never used the 4 background views Skill 1 made | Skill 2 starts from the recommended view and records which one it used |
| 3 | Objects in one game round could cover objects in a later round. Skill 3 then changes the art when it regroups them. | New `round_stack` setting and stacking rule. Skill 2 flags conflicts in the object plan. Skill 3 checks the order. |
| 4 | Nothing said whether outlines (GL) sit under or over objects (OBJ) | New `gl_position` setting (default: GL under OBJ) |
| 5 | Skill 3 had no checker | New `validate-guidelines.py`: layer names, groups, pairing, unchanged art, overlapping hints, colour, edge margin, real PSB header |
| 6 | A renamed PSD could pass as a PSB | The PSB check reads the file header (version 2) |
| 7 | A wrong canvas size or a moved object went unnoticed | Canvas is locked to 3000 × 4000. Validators compare the rebuilt picture with the master tile by tile. |
| 8 | Background images in the wrong shape were stretched | Fit to 3:4 by outpainting or centre-cropping, never stretching. Sizes are recorded. |
| 9 | No clear checklist at each checkpoint | New `gate-checklists.md` in every skill: must-pass items shown before approval |
| 10 | Errors were hard to read or crashed the script | Every error names the puzzle, object or field |

## v2.1: fixes from the live ChatGPT pilot

The test story ([examples/The_Lantern_Fox.txt](examples/The_Lantern_Fox.txt)) was run through all three skills in ChatGPT for one puzzle. Every problem became a fix. Each fix is written to work for any book, puzzle or art style, not just the test.

```mermaid
pie showData
    title Where the 19 pilot problems came from
    "Making images in ChatGPT" : 7
    "Cut-out objects and Stage 0" : 6
    "Files and checkers" : 3
    "Approvals and run control" : 3
```

| # | What went wrong in the test | Fix, in plain words |
|---|---|---|
| 1 | Asked for 23 images in one turn and got 0 usable ones | One image per turn. You reply `next`. |
| 2 | The AI's own check after each image never ran | It checks the last image at the start of the next turn |
| 3 | Background views drifted: new fireplaces, wrong camera | The approved first view is attached as the reference image |
| 4 | The self-check rejected a correct image | At most 2 retries, then the best try goes to the checkpoint and the person decides |
| 5 | Images come back at about 1086 × 1448, not 3000 × 4000 | Real size logged. Any upscale is named and disclosed. |
| 6 | One image was retried 8+ times without stopping | Hard stop: 5 image calls per item, every call counted |
| 7 | About half of the image calls failed after code work | Code turn and image turn kept separate |
| 8 | 9 unapproved character sheets passed the handoff check | The handoff check now covers all character sheets |
| 9 | Cut-out objects had missing parts (table legs, gear teeth) | Hidden parts must be drawn, not filled with copied texture. A new check asks "does it look whole on its own?". |
| 10 | Image edits redrew the whole object and changed it | The edit is used only as a donor for the missing part. The visible pixels stay from the master. |
| 11 | Every repair used all 5 calls | Judge the donor only on the missing part, and stop at the first good one |
| 12 | Colour seams where drawn parts meet the original | Match colours on both sides of the seam, soften the edge, and check at 100% |
| 13 | Heavily hidden furniture still came out wrong | The master picture must keep movable objects' structure visible. A new check at the master checkpoint enforces it. |
| 14 | ChatGPT stopped with "Error in message stream" | Press Retry, then carry on from the saved files |
| 15 | The empty-room picture (Stage 0) redrew the room: moved window, extra door, daylight | Stage 0 keeps the master's pixels and only fills in where objects were removed. It is checked with a pixel comparison. |
| 16 | ChatGPT can't install psd-tools, so no PSD could be made or checked | New `psdlite.py` writes and reads PSD and PSB files with only Pillow |
| 17 | The final PSD differed from the master | The validator caught it correctly. Fixes 10 to 13 and 15 remove the causes. |
| 18 | A "test quality" approval could count as a real one | Pilot approvals are logged as `Approved-pilot` and refused at handoff |
| 19 | ChatGPT took `next` as permission to start new work, and a long step timed out | `next` only continues the current run. Work one object per step and save as you go. |

Problem 8 was caught by ChatGPT itself. Problem 9 was caught by David at the objects checkpoint.

## v2.1 retest: Skill 2 and Skill 3 again, with the fixed skills

The same puzzle was run again in ChatGPT with v2.1. Every checkpoint was approved as a pilot only (`Approved-pilot`), so none of it counts for production.

```mermaid
xychart-beta
    title "Image calls to make the 8 cut-out objects"
    x-axis ["First pilot", "Retest"]
    y-axis "Image calls" 0 --> 20
    bar [17, 2]
```

| What we measured | First pilot | Retest |
|---|---|---|
| Image calls for the 8 objects | 17 | 2 |
| Image calls in total | about 60 (Skill 1 included) | 8 (Skill 2 and 3 only) |
| Objects cut out directly from the master | 4 of 8 | 6 of 8 |
| Stage 0 pixels changed outside the removed areas | not measured | 0 |
| Area of Stage 0 that had to be repainted | 46% | 31% |
| PSD tiles that differ from the master | 466 | 175 |
| Real PSB file made and checked | no | yes |
| Skill 3 validators (sample, full, PSB) | could not run | all passed |

What still needs work is the art itself: the master still hides parts of some furniture, Stage 0 has visible patch seams, and the PSD still drifts from the master. The new rules below stop those from being waved through.

| # | What went wrong in the retest | Fix, in plain words |
|---|---|---|
| 20 | The master failed the occlusion check but was approved as a pilot once the retry budget ran out | Checks marked BLOCKING keep going to the 5-call stop, then go to the person. No standing approval covers them. |
| 21 | The workbench and stove ran off the edge of the picture | The master prompt keeps every movable object inside the frame, and the occlusion check covers the canvas edge |
| 22 | The PSD failed its validator (175 tiles) but was approved as a pilot, and Skill 3 carried on | Every validator line is BLOCKING. Skill 3 checks that the Skill 2 validator passes before it starts. |
| 23 | Stage 0 had no validator, so ChatGPT measured it by hand | New `--stage stage0`: Stage 0 must equal the master outside the removed areas |
| 24 | `transforms_baked = yes` failed the check 8 times | The validator accepts true/false, yes/no and 1/0 |

## Tests

```mermaid
xychart-beta
    title "Automated test cases per version"
    x-axis ["v1", "v2", "v2.1"]
    y-axis "Cases" 0 --> 60
    bar [0, 34, 62]
```

v1 had no test suite. v2.1 has 62 cases (Skill 1: 21, Skill 2: 26, Skill 3: 13, psdlite: 2), and all of them pass. Run them with `bash tests/run_tests.sh`.

## Still open

- Better art at Skill 2: the retest showed the process works, but the master, Stage 0 and PSD still need a person to fix or approve them.
- The Art Team opens one PSD and one PSB made by `psdlite.py` in Photoshop (a one-time check).
- Confirm `round_stack` and `gl_position` with the Unity importer owner.
- Test a real Unity import.

The detailed history is in each skill's `CHANGELOG.md`.
