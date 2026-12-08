# Gate checklists — what must pass at every round

Each gate is a human approval. Complete every Auto and Self-check line first and show the results; then ask with the APPROVAL REQUIRED header. Silence, a filename or a script pass is never approval. A line marked **BLOCKING** must pass before the gate is offered at all (every validator line is BLOCKING): no standing, pilot or test-quality approval covers a gate with a failing BLOCKING line. A pilot or test-quality approval is logged with status `Approved-pilot` (or a note saying pilot / test quality); it lets a test run continue but never counts for production handoff, and the handoff validator refuses it. Log every decision in approval-log.csv using these exact checkpoint names: master, object plan, objects, stage 0, psd.


Run the checkpoint with `python scripts/gate.py check <run> --gate master|"object plan"|objects|"stage 0"|psd --version <v> --mark N=pass|fail|na:reason ...`. It runs the validator lines for you and numbers the other lines 1, 2, 3… in order; mark each one. It makes the review sheet to show the person and refuses to log an approval while any line fails or is unmarked. After the person answers: `python scripts/gate.py log <run> --gate ... --version <v> --status Approved|Approved-pilot|"Changes requested"|Rejected --reviewer <name> --evidence "<their words>"`.

## Intake (no approval, but blocks production)
- [ ] Skill 1 Gate 1 and Gate 2 are Approved with versions (read the Approval Log).
- [ ] N and K answered by the user this run (Skill 1 recommendation offered, not assumed).
- [ ] Background view chosen (recommended unless artist picks another) and recorded.
- [ ] round_stack set in run.json, or the default 1_bottom noted as unconfirmed.

## Gate 1 — master
Self-check
- [ ] Canvas exactly 3000 × 4000; source size, 3:4 fit method and upscaler recorded.
- [ ] Two 100% crops shown (face, textured surface): sharp, same style as references.
- [ ] Every character and large furniture item inspected for broken anatomy/parts; defects repaired.
- [ ] **BLOCKING** · Occlusion check: no planned movable object has a large structural part hidden (a whole leg, foot, wheel, handle, limb or corner, or most of the object's outline), and none is cut off by the canvas edge. A cropped object needs an off-canvas placement and a redrawn missing part. If one does, re-compose the master before approval, because hidden structure must later be drawn and joined, which is slow and leaves seams.
- [ ] Story beat, costumes and props match the Book Plan row.
Human decides: approve the master. Record: master, version, Approved.

## Gate 2 — object plan
Self-check
- [ ] Exactly N IDs OBJ-01…OBJ-N, each in one layer 1…K; every layer used (or empty layer accepted by the user).
- [ ] Characters and large furniture are objects unless the user approved a static exception.
- [ ] HTML plan lists overlapping pairs across layers and shows none breaking the stacking rule.
Human decides: approve the plan. Record: object plan, version, Approved.

## Gate 3 — objects
Auto
- [ ] **BLOCKING** · `python scripts/validate-package.py <run> --stage objects` → structural_checks_passed true (includes stacking).
Self-check
- [ ] Contact sheet shows every PNG once; visible pixels preserved from the master; repairs listed.
- [ ] Each object shown alone on a neutral background reads as a whole object: every supporting and outline part present (legs, feet, wheels, teeth, handles, limbs, tails, rims, corners, as the object has them), with no flat smears, cut-off edges or missing corners where something used to cover it. Structural hidden parts are redrawn with the image tool (one object per turn), not patched with copied texture in code.
- [ ] Joined (completed) objects checked at 100%: no visible colour seam or hard edge where drawn parts meet master pixels.
Human decides: approve the objects. Record: objects, version, Approved. A layer move to fix stacking re-opens object plan approval.

## Gate 4 — stage 0
Auto
- [ ] **BLOCKING** · `python scripts/validate-package.py <run> --stage stage0` → structural_checks_passed true: outside the removed areas (plus a small feather band) Stage 0 equals the master. Removed shadows or fragments that lie outside the object cut-outs go in STAGE_0_MASK.png (white = removed area).
Self-check
- [ ] All-objects-hidden view shows no characters, furniture, hands, clothing or attributable shadows (except approved static exceptions).
- [ ] Restored regions listed; camera and canvas unchanged.
- [ ] Outside the removed object areas (plus a small feather band) Stage 0 matches the master in a pixel diff; no moved, added or relit architecture or props.
- [ ] Restored regions checked at 100% for seams, perspective of floor/wall lines and lighting continuity.
Human decides: approve Stage 0. Record: stage 0, version, Approved.

## Gate 5 — psd (with Art Team review)
Auto
- [ ] **BLOCKING** · `python scripts/validate-package.py <run> --stage psd` → passed (canvas lock, Stage 0 diff, drift tiles = 0, PSD layers). A drift failure goes back to the objects or Stage 0 step that caused it; it is never approved as it is.
- [ ] PSD written and reopened (psd-tools or bundled psdlite); the validator note names the reader used. The Art Team still opens it in Photoshop and qa.md records it.
Self-check
- [ ] Each character/furniture owner toggled off: no fragment left behind.
Human decides: Art Team approves the PSD and gameplay mapping. Record: psd, version, Approved.

## Every image stage (ChatGPT)
- [ ] One image-tool call per turn; the previous image QA'd at the start of the next turn.
- [ ] run.json source_size (native, e.g. 1086x1448) and upscaler recorded; the master gate shows two 100% crops.

## Handoff
Auto
- [ ] `python scripts/validate-package.py <run> --stage handoff` → passed (5 approvals logged, round_stack explicit).
Then lead with HANDOFF READY.
