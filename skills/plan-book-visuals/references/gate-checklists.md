# Gate checklists — what must pass at every round

Every gate is a human approval. Do not ask for approval until every "Auto" and "Self-check" line passes; show the results to the reviewer. The reviewer still decides. Silence, file existence or a script pass is never approval. Log each decision in Approval Log (checkpoint, version, status, approver, date).


Run the checkpoint with `python scripts/gate.py check <run> --gate "art direction"|"book plan"|"visual references" --version <v> --mark N=pass|fail|na:reason ...`. It runs the validator lines for you and numbers the other lines 1, 2, 3… in order; mark each one. It makes the review sheet to show the person and refuses to log an approval while any line fails or is unmarked. After the person answers: `python scripts/gate.py log <run> --gate ... --version <v> --status Approved|Approved-pilot|"Changes requested"|Rejected --reviewer <name> --evidence "<their words>"`.

## Gate A — Art Direction Approval (before Book Plan)
Self-check
- [ ] Every reference image opened and inspected; unreadable files listed.
- [ ] Art_Direction.txt has every template heading filled; each rule names the reference file it came from.
- [ ] Conflicts between references listed with a proposed resolution.
Human decides: style is right for this book. Record: Art Direction Approval = Approved, version (e.g. AD-v01).

## Gate 1 — Book Plan Approval (before any image generation)
Self-check
- [ ] Puzzle rows = proposed exact count (Overview "Plan count difference" = 0).
- [ ] Each puzzle: one beat, one location, one focal action; chronological; narration within the word limit (Overview "Narrations over maximum" = 0).
- [ ] Setting Plan: 4 rows per puzzle (V01–V04), each with angle AND shot distance, exactly one Recommended View = Yes.
- [ ] Character Plan: every planned character has a row; counts equal the IDs listed; recurring props marked.
- [ ] Image filenames still pending (no images yet).
Human decides: story coverage, count and camera plan. Record: Gate 1 = Approved, version (e.g. BP-v01). Every Handoff Map row later carries this exact version.

## Gate 2 — Visual Reference Package Approval (before Skill 2)
Auto
- [ ] `python scripts/validate_run_package.py <run-folder>` prints the pass line (0 issues).
Self-check
- [ ] Every background is exact 3:4 (or recorded override), fitted by outpaint/crop if needed, never stretched; sizes recorded.
- [ ] Same room geometry across the 4 views of a setting; no characters, small props, UI or labels.
- [ ] Every character sheet panel labelled and readable; identity stable across sheets.
- [ ] `Visual References/generation-log.csv` has one row per attempt with native and final size; best attempts the AI doubted are listed as gate2_candidate with concerns, so the reviewer sees them.
- [ ] In ChatGPT: each asset came from its own image-tool call; anchors were passed as reference images.
Human decides: pictures are good enough to build puzzles from, including which gate2_candidate files to accept (set their status to accepted). Record: Gate 2 = Approved, version (e.g. VP-v01).

## Handoff
Auto
- [ ] `python scripts/validate_run_package.py <run-folder> --handoff` prints the pass line.
Then mark Overview "Current workflow state" = Gate 2 approved / ready for Skill 2 and lead with HANDOFF READY.
