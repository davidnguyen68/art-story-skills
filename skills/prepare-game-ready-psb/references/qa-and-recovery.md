# QA, recovery and acceptance cases

## Actual checks
Reopen inputs/outputs and inventory pixel layers, groups, masks/effects, dimensions, names, offsets, locks and visibility. Separate supported from unavailable checks. PSD/PSB signature/version checks are preliminary only; a valid header does not prove correct layers or rendering.

Compare actual source and organized artwork composites with GL/reference hidden. Compare per-object pixels/offsets and cumulative states. All movable owners hidden must show only accepted fixed BG. Inspect every character/furniture owner toggle, including occlusion helpers. Produce guide-only and paired previews at working size and target display size.

Confirm the run brief records the pre-start guideline question or existing explicit choices, selected width/color, and user/default provenance. Verify actual strokes against those settings.

For each GL inspect partial useful contour, smooth edges, consistent width, color/opacity, orientation, safe margin, non-touching same-layer neighbors and complex/transparent silhouette quality. Never certify semantic contour quality using only alpha existence or a CSV count.

If the artist changes GL only, invalidate/regenerate its export, affected previews and PSB. If artwork, positions or ownership change, return affected data to Skill 2 for synchronization and approval before rebuilding. Preserve prior accepted versions and resume earliest invalid stage.

## Planned behavioral cases — not passed tests
1. Valid approved source with descriptive OBJ IDs: derive numeric names without requesting N/K again.
2. Duplicate ID or mismatched ownership: stop dependent guideline work with exact conflict.
3. Partial contours and review labels: labels never appear in import GL layers.
4. Transparent/abstract object: do not trace every translucent speck automatically; flag for mask/cue review.
5. Same-layer GL crossing: revise partial cues without moving objects.
6. Character with foreground hand helper: owner-off leaves no hand; incompatible importer structure gets escalated as an upstream conflict.
7. Regrouping changes z-order: detect composite mismatch, preserve ownership and request a concrete resolution.
8. 900 × 1200 profile: separate derivative, uniform geometry scaling and verified mapping; source remains 3000 × 4000.
9. Missing PSB writer: use the bundled psdlite.py; if even that fails, deliver reviewed PSD with export pending, never rename.
10. PSB opens but Unity unavailable: structural/file QA only, import pending.
11. Artist-corrected input invalidates previous previews; synchronize before handoff.
12. Any puzzle whose Skill 2 review left a character or large furniture static without explicit approval, or has no final PSD approval: reject as production input and return it to Skill 2.

Run tool smoke tests and a real pilot on the selected host before claiming production readiness. Historical 7/7 refers to reported guideline usability, not this package's completed end-to-end tests.
