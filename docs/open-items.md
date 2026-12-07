# Open items: who does what

Last updated: 7 Dec 2026.

```mermaid
flowchart LR
    subgraph Done["✅ Done and tested"]
        d1["57 automated tests"]
        d2["psdlite files open in<br/>psd-tools, ImageMagick, GIMP"]
        d3["Repo, docs, zips"]
    end
    subgraph Claude["⏳ Claude, once David approves"]
        c1["Re-run Skill 2 + Skill 3 sample<br/>in ChatGPT with v2.1"]
        c2["Count image calls<br/>for one puzzle"]
    end
    subgraph Others["👥 Needs other people"]
        o1["Art Team: open PSD + PSB<br/>in Photoshop"]
        o2["Unity owner: round_stack,<br/>gl_position, import test"]
        o3["David: share with Mai V,<br/>decide repo access"]
    end
```

| # | Item | Who | Status | How to close it |
|---|---|---|---|---|
| 1 | Re-run Skill 2 (and the Skill 3 sample) on real images with v2.1, to prove the art fixes | Claude, in ChatGPT | ⏳ Waiting for David's go-ahead on the retest checkpoints | Run P001 again: new master with the occlusion check, objects with donor repair, Stage 0 that keeps master pixels, PSD and PSB through psdlite, validators |
| 2 | Image budget for one puzzle | Claude, during item 1 | ⏳ | The pilot used about 60 calls. Item 1 records the exact count with v2.1. |
| 3 | psdlite files open in other programs | Claude | ✅ Done | psd-tools, ImageMagick and GIMP all read them correctly. See [tests/reader-compat](../tests/reader-compat/README.md). |
| 4 | **Photoshop open test** of one PSD and one PSB from psdlite | **Art Team** | ⏳ | Open both files. Check that layer names, groups, the hidden master, the Layer 0 lock and transparency look right, then save as PSB. Note the result in this file. |
| 5 | **Layer order decision**: `round_stack` (default `1_bottom`) and `gl_position` (default `below_obj`) | **Unity importer owner, with Mai V's team** | ⏳ | Say which game round is the bottom group, and whether guidelines sit under or over the objects. Update both skills' defaults. |
| 6 | **Unity import test** of one PSB | **Unity developer** | ⏳ | Import the PSB from item 4 and play one round |
| 7 | **Share the repo with Mai V** and agree that it is the single source of truth | **David** | ⏳ | Invite her to the GitHub repo. From then on, changes go here, not to copies in Slack. |
| 8 | Repo access | **David** | ✅ Private | Invite only the people who should see the pipeline |
