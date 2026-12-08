#!/usr/bin/env python3
"""Copy the shared scripts into each skill's scripts/ folder, so every skill zip stays self-contained.

  python shared/sync.py          # copy
  python shared/sync.py --check  # exit 1 if any copy differs from its source (used by tests/run_tests.sh)

Edit a shared script only in shared/scripts/ (or, for the Skill 2 validator, in Skill 2), then run this."""
import sys, shutil, filecmp
from pathlib import Path
R = Path(__file__).resolve().parent.parent
S1, S2, S3 = (R / 'skills' / n / 'scripts' for n in ('plan-book-visuals', 'produce-puzzle-artwork', 'prepare-game-ready-psb'))
SH = R / 'shared' / 'scripts'
COPIES = [  # (source, [destinations])
    (SH / 'psdlite.py', [S2 / 'psdlite.py', S3 / 'psdlite.py']),
    (SH / 'gate.py', [S1 / 'gate.py', S2 / 'gate.py', S3 / 'gate.py']),
    (SH / 'handoff.py', [S1 / 'handoff.py', S2 / 'handoff.py', S3 / 'handoff.py']),
    (SH / 'donor_patch.py', [S2 / 'donor_patch.py']),
    (SH / 'image_log.py', [S1 / 'image_log.py', S2 / 'image_log.py']),
    (SH / 'assemble.py', [S2 / 'assemble.py', S3 / 'assemble.py']),
    (SH / 'book_plan.py', [S1 / 'book_plan.py']),
    # Skill 3 runs Skill 2's validator at intake, so it carries a copy of it.
    (S2 / 'validate-package.py', [S3 / 'validate-skill2-package.py']),
]
check = '--check' in sys.argv
bad = 0
for src, dests in COPIES:
    if not src.is_file():
        print(f'missing source: {src.relative_to(R)}'); bad += 1; continue
    for d in dests:
        same = d.is_file() and filecmp.cmp(src, d, shallow=False)
        if check:
            if not same: print(f'DIFFERS: {d.relative_to(R)} (source {src.relative_to(R)})'); bad += 1
        elif not same:
            shutil.copy2(src, d); print(f'copied {src.relative_to(R)} -> {d.relative_to(R)}')
if check: print('shared copies identical' if not bad else f'{bad} copy problem(s)')
sys.exit(1 if bad else 0)
