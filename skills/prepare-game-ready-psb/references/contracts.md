# Skill 3 input/output contract

## Input
Final approved Skill 2 PSD; accepted master and actual reconstruction; synchronized object manifest and locked gameplay map; exact ID-to-layer mapping; QA and approval evidence. Include the actual selected guideline/structure example and import profile. A whole book is unnecessary.

Keep one immutable source copy. IDs remain continuous and unique. Read counts from the handoff, reconcile with the PSD and reject ambiguity. Source parentage and approval scope must be documented.

## Outputs in a versioned run folder
- run-brief.md: source identities/hashes, profile, confirmed N/K, canvas, capability results and status.
- input-validation.md: actual PSD findings and blockers.
- id-mapping.csv: one row per ID, original layer, numeric object name, GL name, gameplay owner, final paths and z-order.
- guideline-review/: GL-only and paired/per-layer previews; numbered versions explicitly labeled review-only.
- PSD_WITH_GUIDELINES_REVIEW_vNN.psd then PSD_WITH_GUIDELINES_APPROVED.psd only after approval: genuine editable layers; preserve original artwork and transparency.
- psb-layer-inventory.csv: same mapping fields, derived from the reopened actual PSB, not intended assembly data.
- reconstruction.png and progressive previews: actual saved layers composited with guides/master hidden as appropriate.
- FINAL_GAME_PRODUCTION.psb: true PSB, with internal structure verified and status recorded separately from name. A requested game basename may replace this filename through a recorded map.
- qa.md and approval-log.csv: checks, corrections, unperformed checks, exact versions, approver/evidence, processing/review/correction/waiting times when observed.
- Optional selected import derivative and object/GL PNGs: separate dimension-specific folder; synchronize all geometry and cropped offsets. Export BG when required. Preserve working-size source.

## Art Story grouping and naming
BG bottom outside GL and OBJ. OBJ/Layer_k contains numeric names 1…N; GL/Layer_k contains GL_1…GL_N matching exactly. Numbering is global, never reset per layer. Original OBJ-01_slug maps to 1 and GL_1; preserve the source ID in CSV. Technical authoring groups are not gameplay owners.

Hidden reference and review overlays are non-gameplay content, excluded from game exports. Exactly N primary objects and N guidelines. A GL may contain multiple partial strokes; no extra guideline IDs for individual strokes. Owner helpers must disappear with their owner. If the importer cannot represent required occlusion with the expected single numbered layer, flag an upstream/technical-profile conflict before conversion.

Equalities: accepted N = object IDs = GL IDs = mapping rows = actual reopened primary OBJ and GL layers. Exactly one matching owner each. Compare source and organized composites; do not assume regrouping preserves stacking.

## Exit
Human-approved guideline PSD plus a reopened genuine PSB and recorded QA. Game-import success requires actual observed target-environment evidence; otherwise mark import pending. Human export is an acceptable route, not an excuse to label a PSD as a PSB.
