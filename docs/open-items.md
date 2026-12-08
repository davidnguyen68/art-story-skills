# Open items: who does what

Last updated: 7 Dec 2026.

```mermaid
flowchart LR
    subgraph Done["✅ Done and tested"]
        d1["62 automated tests"]
        d2["psdlite files open in<br/>psd-tools, ImageMagick, GIMP"]
        d3["Repo, docs, zips"]
    end
    subgraph Retest["✅ Retest done (7 Dec)"]
        c1["Skill 2 + 3 re-run<br/>in ChatGPT with v2.1"]
        c2["8 image calls<br/>for one puzzle"]
    end
    subgraph Others["👥 Needs other people"]
        o1["Art Team: open PSD + PSB<br/>in Photoshop"]
        o2["Unity owner: round_stack,<br/>gl_position, import test"]
        o3["David: share with Mai V,<br/>decide repo access"]
    end
```

| # | Item | Who | Status | How to close it |
|---|---|---|---|---|
| 1 | Re-run Skill 2 and Skill 3 on real images with v2.1 | Claude, in ChatGPT | ✅ Done, pilot quality only | All 8 checkpoints ran and a real PSB was made and validated. Objects took 2 image calls (17 before). The PSD still drifts from the master (175 tiles), Stage 0 shows seams. 5 more fixes (20 to 24) came out of it. See [CHANGES.md](../CHANGES.md). |
| 2 | Image budget for one puzzle | Claude, during item 1 | ✅ | Skill 2 and 3 used 8 image calls in the retest (master 3, objects 2, Stage 0 3). |
| 2b | Art quality at Skill 2 (master occlusion, Stage 0 seams, PSD drift) | **Art Team**, with the next run | ⏳ | The new BLOCKING rules stop these at the checkpoint. A person fixes them in Photoshop or approves a re-made master. |
| 3 | psdlite files open in other programs | Claude | ✅ Done | psd-tools, ImageMagick, GIMP, Krita, ag-psd and Photopea all read them correctly, with exact pixels. See [tests/reader-compat](../tests/reader-compat/README.md). |
| 4 | **Photoshop open test** of one PSD and one PSB from psdlite | **Art Team** | ⏳ | Open both files. Check that layer names, groups, the hidden master, the Layer 0 lock and transparency look right, then save as PSB. Note the result in this file. |
| 5 | **Layer order decision**: `round_stack` (default `1_bottom`) and `gl_position` (default `below_obj`) | **Unity importer owner, with Mai V's team** | ⏳ | Say which game round is the bottom group, and whether guidelines sit under or over the objects. Update both skills' defaults. |
| 6 | **Unity import test** of one PSB | **Unity developer** | ⏳ | Import the PSB from item 4 and play one round |
| 7 | **Share the repo with Mai V** and agree that it is the single source of truth | **David** | ⏳ | Invite her to the GitHub repo. From then on, changes go here, not to copies in Slack. |
| 8 | Repo access | **David** | ✅ Private | Invite only the people who should see the pipeline |
| 9 | Try the v2.2 helper scripts in a live run (ChatGPT or Codex) | Next person to run a puzzle | ⏳ | Run one puzzle with the scripts the SKILL.md files name. Note any step where a script refused something it should have allowed, or the AI skipped a script. |
