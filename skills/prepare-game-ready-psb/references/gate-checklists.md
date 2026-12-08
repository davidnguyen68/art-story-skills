# Gate checklists — what must pass at every round

Each gate is a human approval. Complete every Auto and Self-check line, show the results, then ask with the APPROVAL REQUIRED header. A line marked **BLOCKING** must pass before the gate is offered at all: no standing, pilot or test-quality approval covers it. A script pass, a saved file or silence is never approval. Log decisions in approval-log.csv with these checkpoint names: sample guidelines, guideline psd, psb, game import.


Run the checkpoint with `python scripts/gate.py check <run> --gate intake|"sample guidelines"|"guideline psd"|psb|"game import" --version <v> [--file <psd/psb> --skill2 <run> --mapping id-mapping.csv] --mark N=pass|fail|na:reason ...`. It runs the validator lines for you and numbers the other lines 1, 2, 3… in order; mark each one. It makes the review sheet to show the person and refuses to log an approval while any line fails or is unmarked. After the person answers: `python scripts/gate.py log <run> --gate ... --version <v> --status Approved|Approved-pilot|"Changes requested"|Rejected --reviewer <name> --evidence "<their words>"`.

## Intake (no approval, but blocks production)
- [ ] Skill 2 approval log shows master, object plan, objects, stage 0 and psd Approved with versions.
- [ ] **BLOCKING** · Skill 2 `validate-package.py <run> --stage psd` passes on the received run folder (`--stage handoff` for production). If it fails, send the run back to Skill 2; do not draw guidelines on top of it.
- [ ] N, K, IDs and ownership read from the handoff and matched to the reopened PSD; source hashes recorded.
- [ ] Guideline thickness and colour asked (defaults 5 px, #FFFFFF if the user leaves them open) and recorded with source.
- [ ] round_stack and gl_position recorded (DEFAULT label if unconfirmed).

## Gate 1 — sample guidelines
Auto
- [ ] **BLOCKING** · `validate-guidelines.py ... --stage sample` → checks_passed true (colour, margin, no same-layer touching).
Self-check
- [ ] Cues are partial (corners/distinctive curves), smooth, consistent width; review numbers only in preview images.
Human decides: approve the cue style. Record: sample guidelines, version, Approved.

## Gate 2 — guideline psd (Art Team)
Auto
- [ ] **BLOCKING** · `validate-guidelines.py ... --stage full` → checks_passed true (structure, order, pairing, ownership, artwork unchanged, collisions, colour, margin).
Self-check
- [ ] GL-only and per-layer previews made; transparent/complex objects inspected by eye.
Human decides: Art Team approves. Record: guideline psd, version, Approved.

## Gate 3 — psb
Auto
- [ ] PSB exported in Photoshop (Large Document Format) or written with psdlite / psd-tools and then opened by the Art Team in Photoshop.
- [ ] **BLOCKING** · `validate-guidelines.py <file.psb> ... --stage psb` → checks_passed true.
Human decides: approve the PSB for import. Record: psb, version, Approved. Status: PSB ready for import test.

## Gate 4 — game import
- [ ] Imported in Unity with the current converter; visibility, Order in layer, GL/OBJ pairing and reveal order checked against the approved composite.
- [ ] Evidence saved (screenshot or recording, converter version).
Human decides: import verified. Record: game import, version, Approved. Without evidence the status stays "import pending". Then lead with HANDOFF READY.
