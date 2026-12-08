# Instructions for AI agents

You are working with the Art Story Skills: three skills that turn a storybook into game-ready puzzle files. Read this page first, then the `SKILL.md` of the skill you are asked to run.

## Which skill to use

| The user wants to… | Use | Starts from |
|---|---|---|
| Plan a book, make background views and character sheets | `skills/plan-book-visuals` | Story TXT and reference images |
| Make one puzzle's master picture, objects, Stage 0 and PSD | `skills/produce-puzzle-artwork` | An approved Skill 1 package |
| Add guidelines, regroup for the game, make the PSB | `skills/prepare-game-ready-psb` | An approved Skill 2 package |

Run the skills in order. Never skip a skill's intake checks.

## Rules that apply to every skill

1. **Human checkpoints are mandatory.** There are 12 (Skill 1: 3, Skill 2: 5, Skill 3: 4). Stop at each one, show the must-pass list from `references/gate-checklists.md`, and wait for an explicit approval. Silence, `next`, a file name or a passing validator is never approval.
2. **Log every decision** in the run's approval log, with a version. A test-quality approval is logged as `Approved-pilot` and never counts for production handoff.
3. **Run the validator** named in `SKILL.md` at each stage and show its output. A pass checks structure only. A person still judges the art. A failing validator, or any check marked **BLOCKING**, stops the gate: fix it first, or show the failure and let the person decide. No standing or pilot approval covers it.
4. **Never fake results.** Don't rename a PSD to PSB, don't claim native 3000 × 4000 generation, and don't claim a Unity import that didn't happen. If something is blocked, say exactly what is missing and finish the rest.
5. **Use the helper scripts** listed in each `SKILL.md` instead of doing those steps by hand: `gate.py` at every checkpoint (it makes the review sheet and logs the person's decision; never write an approval log by hand), `handoff.py` at every handoff, `image_log.py` after every image call, `donor_patch.py` for hidden parts and Stage 0, `assemble.py` for tables and PSD/PSB files, `book_plan.py` for the workbook. If a script refuses something, show the person why. Don't work around it.
6. **Keep the canvas at 3000 × 4000** for Skill 2 and Skill 3 unless the user gives an override.

## If you run in Codex with a local folder (the team's setup)

- The run folder on the user's machine is the single place for every file: story, Book Plan, images, PSD, PSB, logs and the approval log. Save every result there as soon as it is made, and never only in the chat.
- Use psd-tools for PSD/PSB (`pip install pillow openpyxl psd-tools`). `psdlite.py` is the fallback.
- Give the user the file path at each checkpoint so they can open it in Photoshop or Finder.
- The image rules below still apply to every image step.

## If you run inside ChatGPT (web, no local folder)

Read `references/chatgpt-runtime.md` in the skill before the first image. The key points:

- Make **one image per turn** and nothing else in that turn. QA the previous image at the start of the next turn. The user replies `next`.
- **Stop after 5 image calls** for one item, counting failed ones too. Then take the best attempt to the checkpoint, or mark the item blocked.
- **Image edits redraw the whole picture.** Use an edit only as a donor for the missing area, and join it to the original pixels in code. This applies to hidden object parts and to Stage 0.
- **`pip install` does not work.** Use the bundled scripts. For PSD and PSB files use `scripts/psdlite.py`, and run `python scripts/psdlite.py --selftest` first.
- If you see "Error in message stream", retry and resume from the files in the run folder.
- `next` means continue the current run only. When the run is done, say so and stop.

## If you run with a full Python environment (Claude Code, Codex, a terminal)

- Install `pillow openpyxl psd-tools`. The validators prefer psd-tools and fall back to psdlite.
- You can run the test suite with `bash tests/run_tests.sh`. Every line should end in `OK`.
- Most agents in this setup can't generate images themselves. Hand the image steps to ChatGPT (or another image tool), and do the planning, code steps, validation and QA here. The handoff is files: put the images ChatGPT made in the run folder, then validate.

## Settings the team still has to confirm

- `round_stack`: is game round 1 the bottom group or the top group? The default is `1_bottom` (unconfirmed).
- `gl_position`: do guidelines sit below or above objects? The default is `below_obj` (unconfirmed).

Use the defaults with a visible note. Production handoff requires them to be set explicitly.
