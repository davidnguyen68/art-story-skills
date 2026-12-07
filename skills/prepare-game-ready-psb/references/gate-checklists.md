# Gate checklists — what must pass at every round

Each gate is a human approval. Complete every Auto and Self-check line, show the results, then ask with the APPROVAL REQUIRED header. A script pass, a saved file or silence is never approval. Log decisions in approval-log.csv with these checkpoint names: sample guidelines, guideline psd, psb, game import.

## Intake (no approval, but blocks production)
- [ ] Skill 2 approval log shows master, object plan, objects, stage 0 and psd Approved with versions.
- [ ] N, K, IDs and ownership read from the handoff and matched to the reopened PSD; source hashes recorded.
- [ ] Guideline thickness and colour asked (defaults 5 px, #FFFFFF if the user leaves them open) and recorded with source.
- [ ] round_stack and gl_position recorded (DEFAULT label if unconfirmed).

## Gate 1 — sample guidelines
Auto
- [ ] `validate-guidelines.py ... --stage sample` → checks_passed true (colour, margin, no same-layer touching).
Self-check
- [ ] Cues are partial (corners/distinctive curves), smooth, consistent width; review numbers only in preview images.
Human decides: approve the cue style. Record: sample guidelines, version, Approved.

## Gate 2 — guideline psd (Art Team)
Auto
- [ ] `validate-guidelines.py ... --stage full` → checks_passed true (structure, order, pairing, ownership, artwork unchanged, collisions, colour, margin).
Self-check
- [ ] GL-only and per-layer previews made; transparent/complex objects inspected by eye.
Human decides: Art Team approves. Record: guideline psd, version, Approved.

## Gate 3 — psb
Auto
- [ ] PSB exported in Photoshop (Large Document Format) or written with psdlite / psd-tools and then opened by the Art Team in Photoshop.
- [ ] `validate-guidelines.py <file.psb> ... --stage psb` → checks_passed true.
Human decides: approve the PSB for import. Record: psb, version, Approved. Status: PSB ready for import test.

## Gate 4 — game import
- [ ] Imported in Unity with the current converter; visibility, Order in layer, GL/OBJ pairing and reveal order checked against the approved composite.
- [ ] Evidence saved (screenshot or recording, converter version).
Human decides: import verified. Record: game import, version, Approved. Without evidence the status stays "import pending". Then lead with HANDOFF READY.
