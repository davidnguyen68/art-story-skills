# AS Puzzle Design Guideline 2025 — extracted rules and precedence

Source: [AS Puzzle Design Guideline 2025](https://app.notion.com/p/24021cb750be8055b110db3835c2e597), fetched from the Hyper Cats Studio Notion workspace on 17 September 2026.

Read this for every Art Story Skill 3 run. Treat it as a production profile source, not permission to override current user decisions or an approved Skill 2 handoff.

## Rules retained for Skill 3

- Draw each GL from the corresponding accepted object silhouette. The cue should remain recognizably tied to the object's shape while small irrelevant contour details may be simplified.
- Keep exactly one primary GL layer per object ID. A single GL layer may contain separated partial contour segments when useful; those segments must not create new IDs.
- Avoid GL strokes that touch, cross or visually merge, especially within the same gameplay `Layer_k`. Same-layer cues should be spatially distinguishable without moving approved objects.
- Object names are global numeric IDs `1…N`; matching guideline names are `GL_1…GL_N`. The mapping is one-to-one and numbering never resets per gameplay layer.
- Keep a full-canvas background named `BG` at the bottom, outside the `GL` and `OBJ` groups.
- Final hierarchy mirrors gameplay ownership: `GL/Layer_k/GL_n` and `OBJ/Layer_k/n`. Matching GL and object layers always have the same `Layer_k` owner.
- Long or large objects may use several contour segments inside their one GL layer. Do not split an approved Skill 2 object into new gameplay IDs during Skill 3.
- Deliver a genuine PSB for the engine only through a verified export route, preserve the 3000 × 4000 artist PSD separately, reopen the PSB, and keep game-import verification distinct from file validation.

## Historical profile values that require precedence handling

- The page specifies a 15 px GL at 3000 × 4000. The current Skill 3 intake supersedes this: ask for width and color; use 5 px and white only when the user leaves them unspecified or requests defaults.
- The page describes full outline GLs. Current user direction requires useful partial contour cues. Use the page for silhouette fidelity and simplification, not as authority to convert cues into full outlines.
- The page cites a 280 × 280 px minimum object size, a preferred approximate 1:3 width/height proportion with few exceptions, and safe-zone placement. These are legacy design checks. Report violations against the selected production profile, but do not resize, replace, split or regroup an approved Skill 2 object without upstream approval.
- The page suggests 3–5 gameplay groups, semantic grouping, body before accessories, and principal characters last. These are historical reveal-design suggestions. Skill 3 must preserve the exact `Layer_k` ownership locked in Skill 2 unless the user explicitly sends the puzzle back for replanning and reapproval.
- Any safe-zone image or example PSD must be inspected directly before converting it into exact coordinates. Do not infer a complete mask from prose or an unavailable screenshot.

## Audit fields

Record in `run-brief.md` and QA: source page/version read, selected guideline width/color and provenance, partial-contour treatment, safe-zone evidence, N/K, one-to-one GL/OBJ mapping, same-layer collision results, BG placement, PSB reopen result, and separate game-import status.
