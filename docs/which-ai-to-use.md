# Which AI should run these skills?

Short answer: **ChatGPT Plus alone is enough** to run all three skills. Adding Claude (or another agent with a real Python setup) for the checking and file-building steps is the setup most likely to need fewer fixes. It does cost an extra subscription and some file moving.

## Who is good at what

```mermaid
flowchart LR
    subgraph GPT["ChatGPT Plus"]
        g1["Makes every image<br/>(backgrounds, characters,<br/>master, object repairs)"]
        g2["Runs the whole pipeline<br/>in one chat"]
    end
    subgraph CL["Claude / Codex / terminal"]
        c1["Planning and Book Plan"]
        c2["Code steps: cut-outs,<br/>Stage 0 joins, PSD, guidelines"]
        c3["Validators and tests<br/>with psd-tools installed"]
        c4["Second-opinion review<br/>of images and files"]
    end
    g1 -- "image files" --> c2
    c3 -- "fix list" --> g1
```

| Step | ChatGPT Plus only | ChatGPT + Claude |
|---|---|---|
| Making images | ChatGPT | ChatGPT (Claude can't make images) |
| Book Plan, prompts, checklists | ChatGPT | Either one |
| Cut-outs, Stage 0 joins, PSD, guidelines | ChatGPT's sandbox: no `pip`, time limits, uses `psdlite.py` | Full Python: psd-tools, no time limit, re-runnable scripts |
| Validators | Runs with psdlite | Runs with psd-tools and the full test suite |
| Reviewing results | Self-review in the same chat | An independent second check |
| Moving files | None | Download from ChatGPT, put them in the run folder |

## Recommendation

- **Newcomers and small tests:** use ChatGPT Plus only. Follow the README settings (Thinking, High effort, one image per turn).
- **Production runs:** use ChatGPT for images and an agent with a real Python environment for Skill 3, PSD assembly and every validator run. Most of the pilot's problems were in code steps inside ChatGPT's sandbox: missing packages, timeouts and drift checks. Those steps are more reliable with a full environment.
- **Either way:** a person approves all 12 checkpoints, and the Art Team opens the final files in Photoshop.

This is a recommendation based on the pilot. The mixed setup has not yet been measured head to head against ChatGPT alone.
