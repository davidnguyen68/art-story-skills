# Output specification

## Inputs
- Complete source book as TXT; record identity, edition, provenance and scope.
- Folder of actual photo/design/illustration references (ZIP or accessible folder accepted).
- Production requirements collected in conversation or supplied as a brief: count/range, narration, audience, adaptation and technical constraints. Record them in Overview.

## Run outputs
- Art_Direction.txt: UTF-8 text with identified version and approval in workbook.
- Book Plan.xlsx: one editable workbook with six tabs in the existing order.
- Visual References/Backgrounds/<Puzzle-ID>/<Puzzle-ID>_BG-V01_v01.png through BG-V04: four separate views per puzzle, PNG, default 3:4 portrait. No pixel-size default; record actual dimensions and any explicit ratio override in Overview.
- Visual References/Characters/CAST-MASTER_v01.png.
- Visual References/Characters/<Character-ID>/<Character-ID>_MODEL_v01.png, FACE-ANGLES_v01.png, EXPRESSIONS-01_v01.png, and KEY-<moment-ID>_v01.png as required. Split sheets when needed for readability. Stable panel IDs belong in workbook mapping.

Keep the approved input images accessible in the handoff or retain a reliable reference-folder location. Never redistribute inaccessible references as if included. Do not include production master artwork, playable-object PNGs, Stage 0, PSD, PSB or guidelines.

## Art Direction TXT
Include version, reference inventory and reference-to-rule mapping; observed evidence versus proposed synthesis; mood, medium, rendering, palette, linework, textures, lighting, character/facial treatment, setting/material rules, density, continuity, avoid rules, technical requirements, scoped artist advice and resolved conflicts. Obtain explicit approval before planning.

## Workbook specification
Preserve the existing six tabs and core columns. The bundled template adds the following fields; keep equivalent labels stable for the package validator. Header row is 5; data starts at row 6.

### Overview
Retain run/source identity, requested/proposed/approved count, narration, adaptation, production constraints and summaries. Add reference-folder location, Art Direction filename/version/approval, background format PNG, background ratio 3:4 or explicit override, pixel-size requirement if supplied, artist instructions and current workflow state. Background view count is four per puzzle. Do not infer image dimensions from the final puzzle canvas.

### Puzzle Plan
Retain detailed existing fields: sequence/source, title/beat, narration/word count, setting, foreground/midground/background composition, cast/emotions/costumes/states, focal/secondary action, object recommendation/rationale, props, continuity, references, omissions, risks/status. Add time of day, weather/atmosphere, essential story visual facts, recommended view ID and artist instructions. Treat small props as later artwork requirements, not background-reference fill.

### Character Plan
Retain identity, role/priority, puzzle usage, age/proportions, facial landmarks, costumes/states, expression needs, consistency, cast/model requirements, files/status. Add Expression Count, Expression IDs / Puzzle IDs, Required Face Angles, Face-angle Count, Face-angle IDs / Puzzle IDs, Key Moments / Emotions / Puzzle IDs, Model Sheet Files, Face-angle Sheet Files, Expression Sheet Files, Key-moment Sheet Files, Sheet Panel Mapping, Coverage Blockers.
Count all distinct required expressions/angles from the plan; keep a labelled ID-to-panel index. Write ID lists as `ID description/Puzzle IDs` entries separated by semicolons (for example `EX-01 calm/PZ-01;EX-02 fear/PZ-02`); the count fields must equal the number of entries. Recurring prop rows need Model Sheet Files only. A semicolon-separated list of relative paths is accepted for file fields. Multiple sheets are allowed and preferred to illegible panels.

### Setting Plan
Use one row per puzzle view (four rows per puzzle) rather than one row per location. Share Setting ID and canonical geometry text for repeated settings. Fields: Setting ID, Location, Puzzle ID, View ID, Angle, Shot Distance, Narrative Purpose, Recommended View, Artist Direction, Canonical Layout / Landmarks, Large Scene-defining Elements, Materials, Palette / Lighting, Time / Weather / Story State, Continuity Locks, Allowed Variations, Prohibited Changes, Reference Filename, Width px, Height px, Approval Status.
Use view IDs V01–V04 per puzzle and exactly one Yes in Recommended View. Width px / Height px record the final saved size; if the image was fitted to 3:4, record the original size and method in Artist Direction. Record both angle and distance; four crops of the same image do not constitute four proposed views. Preserve the physical space while varying cameras creatively.

### Handoff Map
Retain existing fields. The former Setting Reference Filename column is now Recommended Background: the exact path of the view named by Recommended View ID. Add Background View 1, Background View 2, Background View 3, Background View 4, Recommended View ID, Expression / Face-angle IDs, Key-moment References, Sheet / Panel Mapping, Approved Art Direction Version. Background View fields contain exact relative PNG paths, one per field; their order corresponds to V01–V04. All file-list fields use semicolon separators. Every puzzle must have its own complete four-view mapping. No unapproved substitution of a shared setting pack.

### Approval Log
Retain version, reviewer, date, status, revisions and impact fields. Include Art Direction Approval, Gate 1 — Book Plan, Gate 2 — Visual Reference Package. Record candidate versus approved versions distinctly. Track intermediate anchor/coverage reviews without adding unnecessary full-production gates.

## Acceptance
Approve Art Direction first, detailed Book Plan second, complete actual visual references and mapping third. Verify all expressions, face angles and key moments have the required sheet/panel mapping. Maintain stable geometry and character identity. Actual reference images are mandatory. Structure checks are only part of acceptance: human visual review and explicit approval remain required.
