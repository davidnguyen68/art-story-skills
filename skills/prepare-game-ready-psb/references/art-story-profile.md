# Art Story profile and unresolved settings

Use this when the run selects Art Story's regular portrait puzzle pipeline. Explicit current decisions and accepted source artwork take precedence. See sources.md for provenance.

- Working artwork: 3000 × 4000 px; historical art metadata is 72 ppi. Preserve accepted source metadata or record deliberate changes. Physical dpi alone does not change pixel geometry.
- Guideline intake: ask for thickness and color before production. Use 5 px at 3000 × 4000 and white (#FFFFFF) for unspecified settings. Explicit current-run choices override defaults. The 15 px rule in Puzzle Design Guideline 2025 is historical and must not override this user update of 2026-09-15.
- Partial contours: follow the user's preference and selected approved example. Smooth consistent strokes; use the selected/default color and width; determine opacity/caps from the actual reference.
- Safe zone: Skill 3 test says 20–30 px inside canvas edge. It does not fix one exact value or full shape; record selected margin and safe-zone mask. Never guess coordinates from unavailable screenshots.
- Same gameplay layer: avoid touching/crossing guideline strokes. Reduce or revise cues rather than move accepted objects.
- Layer order: BG bottom; then GL and OBJ per `gl_position` (default below_obj, unconfirmed); Layer_k groups per `round_stack` (default 1_bottom, unconfirmed).
- Grouping/names: BG; OBJ/Layer_k/number; GL/Layer_k/GL_number. Some older text permits Background; choose BG for this standard and retain a map.
- Large characters/furniture: retain Skill 2 ownership and any approved splits. Do not introduce anatomical fragments or apply legacy suggestions about body/accessory ordering to regroup accepted assets.
- Historical import derivative: 900 × 1200 at 72 ppi. Produce only when explicitly selected for this run. Preserve original working PSD. Uniform scale is 0.3 for artwork. Do not scale guidelines down (5 px would become 1.5 px): redraw the GL layers at derivative size with their own approved thickness, recorded in run-brief.md. Record rounding/offsets; never scale width/height independently.
- Legacy Unity checklist: Use layer grouping, Center pivot; matching puzzle/folder names; Art Story Convert PSD to Prefab; check hidden layers and Order in layer against approved composite, GL/OBJ pairing and progressive reveal. Verify the actual current converter/settings before execution.
- PNG count: N OBJ + N GL + one BG is 2N+1 only when that profile exports BG. Do not infer completeness from odd parity.
- No automatic deletion of imported sources or unrequested uploads from historical instructions.
- Sticker 3100 × 3100 profile is out of scope unless explicitly selected.

Before a real run, fill unresolved reference, safe-zone, visual treatment, derivative and target importer fields. These do not block writing or installing the generic skill.
