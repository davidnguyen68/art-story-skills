# Art Story Skills

Three AI skills that take a storybook from plain text to game-ready puzzle files for Art Story.
A person approves the work at 12 checkpoints, and the AI does the rest in between.

- **Version:** 2.2 (8 Dec 2026)
- **Based on:** Mai V's original skills (4 Dec 2026)
- **What changed since then:** see [CHANGES.md](CHANGES.md)
- **For AI agents:** start with [AGENTS.md](AGENTS.md)
- **ChatGPT only, or ChatGPT + Claude?** see [docs/which-ai-to-use.md](docs/which-ai-to-use.md)
- **What is still open, and who owns it:** see [docs/open-items.md](docs/open-items.md)

---

## The pipeline at a glance

```mermaid
flowchart LR
    A["📖 Story TXT<br/>+ reference images"] --> S1
    subgraph S1["Skill 1 · Plan the book"]
        direction TB
        S1a["Art Direction"] --> S1b["Book Plan.xlsx"] --> S1c["4 background views per puzzle<br/>character sheets"]
    end
    S1 --> S2
    subgraph S2["Skill 2 · Make one puzzle's artwork"]
        direction TB
        S2a["Master picture<br/>3000 × 4000"] --> S2b["Object plan"] --> S2c["Cut-out objects"] --> S2d["Stage 0<br/>(empty background)"] --> S2e["Layered PSD"]
    end
    S2 --> S3
    subgraph S3["Skill 3 · Make it game-ready"]
        direction TB
        S3a["Guideline outlines"] --> S3b["Guideline PSD<br/>BG / GL / OBJ groups"] --> S3c["PSB for Unity"]
    end
    S3 --> U["🎮 Unity import"]
```

| Skill | Folder | Input | Output |
|---|---|---|---|
| 1. Plan Book & Visual References | [`skills/plan-book-visuals`](skills/plan-book-visuals) | Story TXT and reference images | Art Direction, `Book Plan.xlsx`, 4 background views per puzzle, character sheets |
| 2. Produce Puzzle Artwork & Layered PSD | [`skills/produce-puzzle-artwork`](skills/produce-puzzle-artwork) | Skill 1 package, one puzzle | Master 3000 × 4000, transparent objects, Stage 0, layered PSD |
| 3. Prepare Guidelines & Game-Ready PSB | [`skills/prepare-game-ready-psb`](skills/prepare-game-ready-psb) | Approved Skill 2 package | Guideline PSD, `id-mapping.csv`, PSB for Unity |

## The 12 human checkpoints

The AI stops at each one and waits. Nothing moves on until a person approves.
Silence, a file name or a passing script never counts as approval.

```mermaid
flowchart LR
    subgraph One["Skill 1"]
        G1["A · Art Direction"] --> G2["1 · Book Plan"] --> G3["2 · Visual references"]
    end
    subgraph Two["Skill 2"]
        G4["1 · Master"] --> G5["2 · Object plan"] --> G6["3 · Objects"] --> G7["4 · Stage 0"] --> G8["5 · PSD<br/>+ Art Team"]
    end
    subgraph Three["Skill 3"]
        G9["1 · Sample guidelines"] --> G10["2 · Guideline PSD<br/>Art Team"] --> G11["3 · PSB"] --> G12["4 · Game import"]
    end
    G3 --> G4
    G8 --> G9
```

Each checkpoint has a short must-pass list in that skill's `references/gate-checklists.md`.
The AI fills in that list and shows it to you before it asks for approval.

## Quick start

### What you need

| Need | Why |
|---|---|
| **ChatGPT Plus** ($20/month) or higher | Makes all the images and gives access to Codex. No API key needed. |
| **Codex** with a local folder (team setup) | Runs the skills and keeps every file on your machine |
| The 3 skill zips from [`dist/`](dist) | Upload them to ChatGPT (or Claude, Codex) as skills |
| Your story as a `.txt` file and a few style reference images | The input to Skill 1 |
| Photoshop (Art Team) | A one-time open test of the PSD and PSB, and the final Art Team review |
| Unity (optional) | The real game-import test at the end |

### Recommended ChatGPT settings

| Setting | Use | Why |
|---|---|---|
| Model | The latest **Thinking** model | Its reasoning step keeps rooms and characters consistent |
| Effort | **High** | Followed every checkpoint in the pilot. Extra High and Pro were not needed. |
| Pace | **One image per turn**, then reply `next` | Asking for many images in one turn gave no usable images |
| Image size | Accept the native size (about 1086 × 1448) | The skills log it, then fit and upscale to 3000 × 4000 |

ChatGPT Plus has a rolling image limit. One puzzle used about 60 image calls in the pilot, so plan a full book over several days.

### Run it: team setup (Codex with a local folder)

This is how the Art Story team runs the skills. All assets, PSD and PSB files are stored in a folder on your own machine, so you can open them straight away in Photoshop or Finder.

```mermaid
flowchart LR
    subgraph Mac["Your machine"]
        F["📁 Run folder<br/>story, Book Plan, images,<br/>PSD, PSB, logs"]
        P["Photoshop<br/>opens PSD / PSB directly"]
    end
    C["Codex<br/>runs the skill, scripts,<br/>validators"] <--> F
    F --> P
    H["👤 You approve<br/>12 checkpoints"] --> C
```

1. Clone this repo, or unzip `dist/art-story-skills-v2.2.zip`, and install the skills from `skills/` into Codex.
2. Make a run folder for the book, for example `~/ArtStory/<book>/`, and put the story TXT and reference images in it.
3. Open Codex in that folder and say: *"Use plan-book-visuals with the story TXT and reference images in this folder."*
4. Install the checker libraries once: `pip install pillow openpyxl psd-tools`. Locally the validators use psd-tools. `psdlite.py` is only the fallback.
5. Approve each checkpoint when asked. Open the PSD and PSB files in Photoshop yourself before you approve them.
6. Go on with *produce-puzzle-artwork* and *prepare-game-ready-psb* in the same folder.

The ChatGPT runtime rules (one image per turn, hard stop of 5 calls per item, donor-only edits) still apply to every image step, whichever tool makes the image.

### Run it: ChatGPT web only (no local folder)

1. Download `dist/art-story-skills-v2.2.zip` (everything: skills, docs, tests, example) or the three single-skill zips (`dist/<skill>-v2.2.zip`, the format ChatGPT and Claude accept as skills).
2. Add the skills to ChatGPT (or another agent that reads `SKILL.md` skills).
3. Start a chat: *"Use plan-book-visuals with my story TXT and reference images."* Attach the files.
4. Approve each checkpoint when asked. Reply `next` between images.
5. When Skill 1 is approved, say *"Use produce-puzzle-artwork for puzzle P001."* Then do the same with *prepare-game-ready-psb*.

To try it on something small first, use the 2-scene test story in [`examples/The_Lantern_Fox.txt`](examples/The_Lantern_Fox.txt) and run only one puzzle.

## What is inside each skill

```
skills/<skill>/
├── SKILL.md              ← the instructions the AI follows (start here)
├── CHANGELOG.md          ← what changed and why
├── agents/openai.yaml    ← display name and default prompt for ChatGPT / Codex
├── assets/               ← templates (Book Plan.xlsx, CSV templates, briefs)
├── references/           ← detail the AI reads at the right step
│   ├── gate-checklists.md   ← must-pass checks for every checkpoint
│   └── chatgpt-runtime.md   ← how to run reliably inside ChatGPT
└── scripts/              ← validators and helper scripts (gate.py, handoff.py, …; see below)
```

## Checking the work automatically

Every skill has a validator script. It checks the files, but not the art itself. A person still judges the art.

```bash
# Skill 1
python skills/plan-book-visuals/scripts/validate_run_package.py <run-folder> [--handoff]
# Skill 2
python skills/produce-puzzle-artwork/scripts/validate-package.py <run-folder> --stage objects|stage0|psd|handoff
# Skill 3
python skills/prepare-game-ready-psb/scripts/validate-guidelines.py <file.psd|.psb> <skill2-run> <id-mapping.csv> --stage sample|full|psb
```

## Helper scripts (v2.2)

Six small scripts do the repetitive steps the same way every time, so the AI does not do them by hand. Each skill's `SKILL.md` says when to run them.

| Script | In skills | What it does |
|---|---|---|
| `gate.py` | 1, 2, 3 | Makes the review sheet at each checkpoint (validator output plus checklist), and logs the person's decision. Refuses to log an approval for a blocked or unreviewed version. Never approves anything itself. |
| `handoff.py` | 1, 2, 3 | `seal` fingerprints every file at the end of a skill; `verify` checks them at the start of the next one |
| `image_log.py` | 1, 2 | Measures each generated image, fits it to 3:4, upscales the master, logs it, and stops at 5 calls per item |
| `donor_patch.py` | 2 | Joins an image-tool edit to the master pixels (hidden object parts, Stage 0) and proves nothing else changed |
| `assemble.py` | 2, 3 | Writes the tables, the PSD and the PSB from the real files, then reopens them in every reader available |
| `book_plan.py` | 1 | Writes Book Plan.xlsx from structured data and fills paths, counts and versions |

They live once in [`shared/scripts`](shared/scripts) and are copied into each skill (`python shared/sync.py`), so each skill zip works on its own. See [CHANGES.md](CHANGES.md#v22-six-helper-scripts-for-the-repetitive-steps).

Requirements: Python 3 and Pillow (openpyxl for Skill 1, numpy for `donor_patch.py`). psd-tools is used if it is installed. If it isn't, the bundled `psdlite.py` is used, which is what happens inside ChatGPT.

The test suite runs 109 small cases on fake packages, good and broken, and checks that each validator and helper script gives the right answer:

```bash
pip install pillow openpyxl psd-tools   # psd-tools is optional
bash tests/run_tests.sh                 # 109 lines, each should end in OK
```

The last results are in [`tests/test-results.txt`](tests/test-results.txt).

## Status and known limits

| Item | Status |
|---|---|
| Skill 1 in ChatGPT | ✅ Passed a full pilot (1 puzzle, 13 images) |
| Skill 2 in ChatGPT | ⚠️ Retest ran end to end (pilot quality). Art quality still needs a person: the PSD drifts from the master, and the psd checkpoint now blocks it. |
| Skill 3 in ChatGPT | ✅ Retest made a real PSB that passes its validator |
| Helper scripts (v2.2) | ✅ 47 test cases; on the real retest files they rebuild the PSD and PSB exactly and block the drifting PSD. Not yet used in a live ChatGPT or Codex run. |
| PSD/PSB opened in other programs | ✅ psd-tools, ImageMagick, GIMP, Krita, ag-psd, Photopea (see tests/reader-compat) |
| PSD/PSB opened in Photoshop | ⏳ Needs one Art Team open test |
| Unity import | ⏳ Not tested |
| Layer order settings | ⏳ `round_stack` (default `1_bottom`) and `gl_position` (default `below_obj`) need the Unity importer owner to confirm |

## Credits

Original skills and pipeline design by Mai V (Art Story team). Review, fixes, validators and the ChatGPT pilot by David Nguyen with Claude.
