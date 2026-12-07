# Input and output contract

## Source precedence
Use explicit current user decisions, then the identified approved run artifacts. The reusable skill supplies workflow only. Historic test files and legacy specifications are evidence, not defaults. Surface conflicts between approved versions; do not resolve them by filename or modification date alone.

Accept an approved Skill 1 handoff for any book. Required facts: project/puzzle identity; approved brief version and approval evidence; story moment, action, narration when applicable; character identities/states/costumes/props; setting and continuity; accessible selected Art Direction text and supporting images; exact mapped Character and Setting Reference files. No characters requires an explicit not-applicable mapping, not invented character references. Preserve the upstream package.

## Run folder and schemas
Use `<project>_<puzzle>_skill-2_vNN/` with stable relative paths. Suggested outputs:
- puzzle-brief.md and run.json: confirmed inputs and dimensions/counts.
- approval-log.csv: checkpoint, exact artifact/version, decision, reviewer, evidence and invalidations.
- MASTER_ARTWORK_APPROVED.png: accepted full scene, at confirmed dimensions.
- object-plan.csv and Object-Layer-Plan.html: same IDs and allocation; HTML embeds the master, includes numbered markers, filters, includes/excludes, occlusion notes, layer/new/cumulative counts, uniqueness and total checks. Escape user text when generating HTML; no network resources required.
- Layer_01 … Layer_K/OBJ-XX_slug.png: exact approved number of assets. IDs run globally from OBJ-01 to OBJ-N, at least two digits, no numbering reset per layer.
- object_manifest.csv: use supplied header; x/y are canvas pixels from top-left to cropped PNG top-left including transparent padding. width/height are stored PNG dimensions. Scale is a positive multiplier, rotation is degrees clockwise about image center before placement at x/y. Prefer baked final orientation/size with scale=1 and rotation=0. Record transforms_baked=true or false (yes/no also accepted) to prevent double application. z_order increases bottom to top. Visible bounds must fit canvas unless an explicit edge_exception is recorded. Choose padding per run.
- object_contact_sheet.png: every actual PNG once, labeled by ID/filename and gameplay group; use checkerboard only as preview backdrop.
- STAGE_0_APPROVED.png: full-canvas fixed environment only, restored region report in QA. Outside the removed areas it must equal the master (`--stage stage0`). Optional STAGE_0_MASK.png (canvas size, white = removed area): add it when removed shadows or fragments lie outside the object cut-outs, or when objects use non-baked transforms. Character and large freestanding furniture coverage follows the movable-budget rule in SKILL.md; record any explicit user-approved static exceptions. Check the all-movables-hidden view for remaining subjects, furniture, fragments and shadows.
- FINAL_ARTWORK_APPROVED.psd: true editable PSD with exactly one separate named layer per object; bottom locked background named Layer 0; hidden top master reference; descriptive technical groups preserving visual stack. Same asset stem for object layer names unless a confirmed technical profile requires mapped legacy naming.
- reconstruction.png: actual asset/PSD composite, master hidden. Include progressive composites if useful.
- layer_inventory.csv: one row per object mapping exact PSD layer name, technical group and gameplay ownership. Verify against reopened PSD, not only intended assembly data.
- qa.md: checks performed, visual mismatches, corrections, restored areas, unresolved limits, file version/hash identity, approval evidence and timing.

Use run.json fields: project_id, puzzle_id, version, canvas_width, canvas_height, object_count, gameplay_layer_count, round_stack ("1_bottom" default-unconfirmed, or "1_top"), background_view_id (V01–V04 used for the master). Optional: canvas_override_evidence (the user's words approving a non-3000×4000 canvas), empty_layers_accepted (list of layer numbers the user accepted as empty), source_size and upscaler. Values must be confirmed positive integers except identifiers/version strings. Counts are finalized at master approval; do not fill unknowns with historical defaults.

Stacking: z_order values are unique. Under round_stack, an object may only cover objects in its own layer or in lower-stacked layers; the validator reports each conflict by ID.

Exact equality: approved N = plan rows = manifest rows = object PNGs = PSD object layers = contact-sheet objects. Every ID has exactly one gameplay owner in 1..K. Gameplay totals sum to N. Empty gameplay layers require explanation/acceptance. Technical group count need not equal K.

## Final synchronization and handoff
After artist corrections, recover changed pixels and transforms from the PSD and update exported PNGs, manifest, inventory, previews and QA. If unavailable, mark handoff blocked rather than ship stale assets. Keep previous approved versions intact.
Slim Skill 3 handoff: final approved PSD, accepted master, synchronized manifest, locked object/layer plan and exact ID mapping, final QA and approval record. Include related assets in the full production package. Skill 3 supplies its own guideline/export contract.

Legacy Art Story dimensions, minimum object size, silhouette restrictions and numeric names apply only when selected and confirmed. The artwork canvas is locked to 3000 × 4000 px unless explicitly overridden by the user. Object and gameplay-layer counts must be explicitly supplied by the user for each run; no count or art-style default is implied.

Movable owner integrity: character anatomy/clothing and furniture components, including foreground occlusion pieces, must disappear with their owner. Bake those pixels into the corresponding object when possible; any necessary auxiliary occlusion must be linked to that owner in the plan and QA, never left as permanently visible static content. Keep exactly one primary object layer and one manifest entry per approved ID.
