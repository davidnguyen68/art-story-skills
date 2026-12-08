# PSD/PSB reader compatibility test (7 Dec 2026)

This checks whether files written by `psdlite.py` open correctly in other programs. It uses full-size 3000 × 4000 test files:

- `skill2.psd`: Layer 0 (locked), 8 object layers, and a hidden master
- `skill3.psd` and `skill3.psb`: BG, a GL group and an OBJ group, each holding Layer_1..3 groups

Make the files with `python make_test_files.py`.

| Reader | skill2.psd | skill3.psd | skill3.psb | Notes |
|---|---|---|---|---|
| psd-tools 1.x | ✅ | ✅ | ✅ | Names, groups, hidden master and Layer 0 lock all read correctly. Composite within ±1 of the master (rounding). |
| ImageMagick 6.9 | ✅ | — | ✅ | All layers listed with correct sizes and offsets. Embedded composite matches the master exactly. |
| GIMP 2.10 | ✅ | ✅ | not supported | Groups, order and visibility are correct. Flattened image matches the master exactly. GIMP doesn't import Photoshop layer locks, and renames duplicate group names (`Layer_1 #1`). GIMP 2.10 can't open PSB files at all. |
| Krita 5 | ✅ | ✅ | ✅ | Opened headless (`krita --export`). Layer tree, groups, order and hidden master correct. Flattened image matches the master exactly (0 difference). Krita doesn't show the Layer 0 lock. |
| ag-psd (JavaScript, used by many web editors) | ✅ | ✅ | ✅ | Names, groups, sizes, offsets, hidden master and the Layer 0 lock all correct. Embedded composite matches the master exactly. Script: `agcheck.js`, `agpix.js`. |
| Photopea (web editor that copies Photoshop, tested 8 Dec 2026) | ✅ | — | ✅ | Tested with the same structure at 300 × 400 (the browser test can't carry 130 MB files). Layer names, groups, order, hidden master and the Layer 0 lock all correct. Photopea's own flattened render is pixel-identical to the master. |
| **Photoshop** | ⏳ | ⏳ | ⏳ | **Not tested yet. This needs the Art Team (see docs/open-items.md).** |

`gimp-layers.txt` is GIMP's own layer listing (top layer first).

Known cost: psdlite writes uncompressed pixels, so a 3000 × 4000 Skill 2 PSD is about 130 MB. Photoshop saves it much smaller.

## Real files from the ChatGPT retest (8 Dec 2026)

The two real files ChatGPT wrote with psdlite in the v2.1 retest were downloaded and checked here:

- `FINAL_ARTWORK_APPROVED.psd` (Skill 2, 154 MB)
- `P001_PILOT_v01.psb` (Skill 3, 122 MB, header version 2)

| Check | Skill 2 PSD | Skill 3 PSB |
|---|---|---|
| Opens in psd-tools, ag-psd, ImageMagick, Krita | ✅ | ✅ |
| Layer tree | Layer 0 (locked), Furniture / Tabletop props / Characters groups, 8 OBJ layers, hidden MASTER_REFERENCE on top | BG (locked), GL and OBJ groups, each with Layer_1..3, 8 numbered OBJ layers and 8 matching GL_n layers. No master reference left in. |
| Same names, groups, sizes and offsets in every reader | ✅ | ✅ |
| Flattened image | psd-tools and Krita agree (Krita differs by 1 shade on 208 of 12 million pixels, rounding) | Embedded composite, psd-tools, psdlite, ImageMagick and Krita agree (Krita differs by 1 shade on 497 pixels) |
| The 8 object layers in the PSB are pixel-identical to the Skill 2 PSD, at the same positions | | ✅ |

Notes:

- The workbench starts 62 px to the left of the canvas and the stove ends 64 px to the right. Photoshop keeps pixels outside the canvas. Whether the Unity importer clips them is not known. This is the canvas-edge cropping that fix 21 now stops at the master gate.
- These checks confirm the files are well formed and readable. They don't judge the art, and Photoshop itself is still untested.
