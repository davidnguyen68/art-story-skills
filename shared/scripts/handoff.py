#!/usr/bin/env python3
"""Handoff check: fingerprint a run folder when one skill hands it to the next, and check it on arrival.

  python scripts/handoff.py seal   <run-folder>      # last step of Skill 1 / Skill 2 / Skill 3
  python scripts/handoff.py verify <run-folder>      # first step of the next skill (intake)

seal   runs this skill's handoff validator, then writes <run>/handoff-manifest.json: every file with its
       size, sha256 fingerprint and (for images) pixel size, the approval decisions, and whether the
       package is production-ready (validator passed at the handoff level). A pilot package can be
       sealed too; it is marked production_ready: false with the validator's reasons.
verify recomputes every fingerprint. A missing or changed file fails (exit 1). New files are listed
       as a warning. With --production it also fails unless the package was production-ready.

Skipped: handoff-manifest.json itself, __pycache__, .DS_Store, Thumbs.db, *.tmp, and the work/ and scratch/ folders."""
import sys, os, json, hashlib, argparse, subprocess, datetime, csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKIP_DIRS = {'__pycache__', 'work', 'scratch', '.git'}
SKIP_FILES = {'handoff-manifest.json', '.DS_Store', 'Thumbs.db'}
NAME = 'handoff-manifest.json'

def skill():
    if (HERE / 'validate_run_package.py').is_file(): return 'skill1', [str(HERE / 'validate_run_package.py'), '{run}', '--handoff']
    if (HERE / 'validate-guidelines.py').is_file(): return 'skill3', None
    if (HERE / 'validate-package.py').is_file(): return 'skill2', [str(HERE / 'validate-package.py'), '{run}', '--stage', 'handoff']
    sys.exit('handoff.py: cannot tell which skill this is')

def files(root):
    for dp, dn, fn in os.walk(root):
        dn[:] = sorted(d for d in dn if d not in SKIP_DIRS)
        for f in sorted(fn):
            if f in SKIP_FILES or f.endswith('.tmp'): continue
            yield Path(dp) / f

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def pixel_size(p):
    if p.suffix.lower() not in ('.png', '.jpg', '.jpeg', '.webp', '.psd', '.psb'): return None
    try:
        if p.suffix.lower() in ('.psd', '.psb'):
            with open(p, 'rb') as f: h = f.read(26)
            if h[:4] == b'8BPS': return [int.from_bytes(h[18:22], 'big'), int.from_bytes(h[14:18], 'big')]
            return None
        from PIL import Image
        with Image.open(p) as im: return list(im.size)
    except Exception: return None

def approvals(root):
    out = []
    p = root / 'approval-log.csv'
    if p.is_file():
        for r in csv.DictReader(p.open(encoding='utf-8')):
            out.append({k: r.get(k, '') for k in ('checkpoint', 'version', 'status', 'reviewer', 'date')})
    b = root / 'Book Plan.xlsx'
    if b.is_file():
        try:
            import openpyxl
            ws = openpyxl.load_workbook(b, data_only=True)['Approval Log']
            hdr = [str(c.value or '').strip() for c in ws[5]]
            for row in ws.iter_rows(min_row=6, values_only=True):
                r = dict(zip(hdr, row))
                if r.get('Status'): out.append({'checkpoint': r.get('Checkpoint'), 'version': r.get('Version'), 'status': r.get('Status'), 'reviewer': r.get('Approver'), 'date': str(r.get('Approval Date') or '')})
        except Exception as e: out.append({'error': f'could not read Approval Log: {e}'})
    return out

def seal(root, args):
    sk, cmd = skill()
    reasons, vcmd = [], None
    if cmd:
        full = [sys.executable] + [c.format(run=str(root.resolve())) for c in cmd]; vcmd = ' '.join(full[1:])
        p = subprocess.run(full, capture_output=True, text=True)
        ok = p.returncode == 0
        if not ok:
            try: reasons = [str(e) for e in json.loads(p.stdout).get('errors', [])] or ['validator failed']
            except Exception: reasons = [l.strip(' -') for l in (p.stdout + p.stderr).splitlines() if l.strip()][-15:]
    else:
        ok = None  # Skill 3: the PSB gate and game import evidence are checked by gate.py; record approvals only
        log = approvals(root)
        need = ['sample guidelines', 'guideline psd', 'psb', 'game import']
        last = {r['checkpoint']: r['status'] for r in log if 'checkpoint' in r}
        missing = [n for n in need if last.get(n) != 'Approved']
        ok = not missing
        if missing: reasons = [f'not Approved (production): {", ".join(missing)}']
    entries = []
    for p in files(root):
        rel = p.relative_to(root).as_posix()
        entries.append({'path': rel, 'bytes': p.stat().st_size, 'sha256': sha(p), 'pixels': pixel_size(p)})
    man = {'skill': sk, 'sealed': datetime.datetime.now().isoformat(timespec='seconds'), 'run_folder': root.name,
           'production_ready': bool(ok), 'validator': vcmd, 'not_ready_because': reasons,
           'approvals': approvals(root), 'files': entries}
    (root / NAME).write_text(json.dumps(man, indent=2), encoding='utf-8')
    print(f'Sealed {len(entries)} files in {root / NAME}. production_ready: {bool(ok)}')
    for r in reasons: print('  not ready:', r)
    return 0

def verify(root, args):
    mp = Path(args.manifest) if args.manifest else root / NAME
    if not mp.is_file(): print(f'FAILED: no {NAME} in {root}. The sending skill must run handoff.py seal as its last step.'); return 1
    man = json.loads(mp.read_text(encoding='utf-8'))
    want = {e['path']: e for e in man['files']}
    have = {p.relative_to(root).as_posix(): p for p in files(root)}
    missing = sorted(set(want) - set(have)); extra = sorted(set(have) - set(want))
    changed = [k for k in sorted(set(want) & set(have)) if have[k].stat().st_size != want[k]['bytes'] or sha(have[k]) != want[k]['sha256']]
    bad = bool(missing or changed)
    print(f'Handoff from {man.get("skill")} sealed {man.get("sealed")}: {len(want)} files listed.')
    for k in missing: print('  MISSING:', k)
    for k in changed: print('  CHANGED since sealing:', k)
    for k in extra: print('  new file (not in the handoff, check it is expected):', k)
    print(f'  production_ready: {man.get("production_ready")}' + ('' if man.get('production_ready') else ' (' + '; '.join(man.get('not_ready_because', [])[:3]) + ')'))
    if args.production and not man.get('production_ready'):
        print('FAILED: a production run needs a production-ready handoff (all approvals Approved, handoff validator passed).'); return 1
    print('FAILED: the received files are not the files that were approved and sealed.' if bad else 'PASSED: every sealed file is present and unchanged.')
    return 1 if bad else 0

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['seal', 'verify']); ap.add_argument('run', type=Path)
    ap.add_argument('--manifest'); ap.add_argument('--production', action='store_true')
    a = ap.parse_args()
    if not a.run.is_dir(): sys.exit(f'handoff.py: {a.run} is not a folder')
    return seal(a.run, a) if a.cmd == 'seal' else verify(a.run, a)

if __name__ == '__main__': raise SystemExit(main())
