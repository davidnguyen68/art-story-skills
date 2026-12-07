# Running this skill in ChatGPT (web app, no API)

Tested on 7 Dec 2026 with ChatGPT Images 2.6 on a Business workspace, at Plus-level settings. These rules come from problems seen in that run. They apply to every skill in this set.

## Settings
- Model picker: Thinking at **High** effort for planning, gates, QA and image turns. Plus gets images with thinking; Free and Go do not.
- Don't use Instant for production references. It skips the reasoning pass that keeps geometry and identity consistent.
- Extra High or Pro (Pro plans only) are not needed. In the test, High already followed the skill's gates and wrote the workbook.
- Drafts: Instant is fine for throwaway style probes only. Never record its output as a reference.

## One asset per turn (required)
- Make exactly **one image-tool call per turn**. Never ask for a set of images, a "package" or a contact sheet in one turn. In the test, asking for 23 images in one turn returned 0 usable images. The tool sent back a fake "report" picture with made-up file counts.
- **The turn ends as soon as an image appears.** Any QA you planned to do after the image in that turn will not run. Use this rhythm:
  1. Start of turn: QA the image from the previous turn and record the result in the generation log.
  2. Then make one image-tool call for the next pending asset.
  3. The user (or operator) replies `next` to continue.
- Keep a running tally in every reply: `Accepted X/N · Gate candidates Y · Rejected attempts Z · Pending W`.

## Stage 0 (Skill 2)
- The same donor rule applies to the empty background: an image edit that removes the objects redraws the whole scene and moves or adds architecture, props and light (in the test it moved a window, added a door and shelves, and changed dusk to daylight). Keep the master pixels outside the removed areas and join only the exposed regions from the donor, or from the approved empty background view from Skill 1, which is usually closer to the master. Check the result with a pixel diff against the master outside the removed areas.

## Packages
- ChatGPT's sandbox has no package index, so `pip install` fails. Use only what is installed (Pillow, NumPy, OpenCV are usually there) and the scripts bundled with the skills. For PSD/PSB files use `scripts/psdlite.py` (Skill 2 and Skill 3) when psd-tools is missing; run its `--selftest` first.

## Errors and resuming
- ChatGPT sometimes shows "Error in message stream" or "Something went wrong" mid-run. Press Retry (or resend the same message). Keep every decision, log and approval in files in the run folder, so a retried or restarted turn can pick up from the files without redoing approved work.
- Before resuming, re-read the generation log / manifest and approval log, and state the next pending item in one line.
- `next` (or `continue`) means: do the next pending step of the current run only. It is never approval for a gate and never a request for new work outside the run (for example rewriting or repackaging the skills). When the run is finished, say so and stop.
- Long code steps on full-size images can hit ChatGPT's execution time limit. Process one object or one image per code cell, save each result to the run folder as soon as it is done, and check which files exist before redoing anything.

## Anchors and references
- Text-only prompts drift between camera views: the test added new architecture and wrong cameras. For every dependent view, pass the **accepted anchor image from this conversation** to the image tool as the reference image. Ask for the same room or place from the new camera, with only the camera changed.
- The image tool cannot open files from the code sandbox (for example `/mnt/data/x.png`) as an edit target. To edit or reference an image, use an image that is shown in the conversation, or ask the user to attach it.
- Character sheets: start from the accepted master-cast calibration image. Ask for a plain light background, and state that no environment is to be shown. In the test, the first calibration attempt repeated the previous scene's setting.

## QA, retries and the human gate
- Self-QA is advisory, not final. In the test it rejected a correct reverse-angle view (it took the door window for the round north window).
- At most **2 retries** per asset. Then keep the **best attempt** as a `gate_candidate`, with your concerns written down. Never delete or hide an attempt. The human decides at the gate.
- Reject at once, and don't count as an attempt, any output that contains report text, panels, tables or claimed file counts when one illustration was asked for. Numbers drawn inside an image are never evidence.
- **Hard stop per asset: 5 image-tool calls in total**, whatever happened to them (accepted, rejected, report-style, or the call returned no image). The "don't count" rule above applies only to the 2-retry quality budget, never to this hard stop. After the 5th call, keep the best real illustration as a `gate_candidate`; if there is none, mark the asset `blocked` with the reason and move on. In the v2.1 test, the master cast calibration looped on rejected composite layouts and failed calls with no image until this cap was added.
- **Blocking checks beat the retry budget.** If a check marked BLOCKING in the gate checklist (for example the master occlusion check) still fails when the 2-retry budget runs out, keep going on that one problem up to the 5-call hard stop. If it still fails, stop and show the user the failure and the best attempt, and ask them to decide. Never log it as approved under a standing or pilot approval. In the v2.1 retest, master v03 failed the occlusion check but was logged as Approved-pilot after 3 calls because the retry budget had run out.
- A call that returns no image is logged as a failed call (no file row needed) and counts toward the hard stop. If 2 calls in a row return no image, tell the user: it may be a usage limit.
- **Split QA and image turns when calls fail.** In the test, an image call made in the same turn as code work (QA, log updates) returned no image about half the time; an image call alone in a turn worked. If an image call fails, use two turns per asset from then on: a QA/log turn with no image call, then an image turn whose only action is the image-tool call.

## Pixel size
- ChatGPT returns about **1086 × 1448** for 3:4 portrait, and 1536 × 1024 or 1024 × 1536 for other shapes. It does not return 3000 × 4000.
- Record native and final size for every file in `Visual References/generation-log.csv` (Skill 1) or the manifest (Skill 2). Any fit or upscale must be disclosed: name the method (outpaint, crop or upscaler) and keep the native file.

## Pilot scope
- For a skill test or pilot, the user may approve a subset (for example one puzzle). Mark the other Puzzle Plan rows `Out of pilot scope` in Row Status. Add an Approval Log row named `Pilot scope`, with the approved subset as the Artifact / Scope, a version and the status Approved. The validator then skips the out-of-scope puzzles, and the characters that appear only in them. This approval does not count as approval of the full book.

## Completing hidden parts of cut-out objects (Skill 2)
- ChatGPT's image edit redraws the whole object; it does not keep the visible pixels, and proportions and details drift (in the test, redrawn furniture came back with different proportions, supports and hardware).
- So use each edit only as a **donor for the hidden parts**: in code, keep the original visible pixels from the master and take only the missing region (legs, feet, teeth, handles) from the donor, aligned and colour-matched. Show the joined object alone on neutral grey at the objects gate.
- Judge a donor only on the hidden region (is the missing leg, foot, tooth or handle right, and can it be aligned?). Differences in parts that are visible in the master don't count, because those pixels come from the master. Stop at the first usable donor. In the test, judging donors as whole redraws used all 5 calls on every object.
- When joining, match the donor's colour and value to the master pixels next to the seam (sample a band on both sides) and feather the edge a few pixels; check the joined object at 100% for colour seams before the gate. In the test the first joins showed visible seams.
- Expect 1–3 calls per object. Budget the 5-call hard stop per object and tell the user how many objects need completing before starting, because this uses a lot of image calls.
