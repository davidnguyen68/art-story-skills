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
| **Photoshop** | ⏳ | ⏳ | ⏳ | **Not tested yet. This needs the Art Team (see docs/open-items.md).** |

`gimp-layers.txt` is GIMP's own layer listing (top layer first).

Known cost: psdlite writes uncompressed pixels, so a 3000 × 4000 Skill 2 PSD is about 130 MB. Photoshop saves it much smaller.
