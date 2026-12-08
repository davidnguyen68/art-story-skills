#!/usr/bin/env python3
"""Checkpoint helper, shared by the three Art Story skills.

It does the paperwork around each human checkpoint, so it is done the same way every time:

  python scripts/gate.py list                                   # the checkpoints of this skill
  python scripts/gate.py check <run> --gate objects --version v02 [--mark 1=pass ...] [-- <extra validator args>]
  python scripts/gate.py log   <run> --gate objects --version v02 --status Approved --reviewer "David" --evidence "approve objects v02"

check  runs the checkpoint's validator (if it has one), reads the checklist for that checkpoint from
       references/gate-checklists.md, and writes a review sheet to <run>/gates/<checkpoint>_<version>.md
       (plus a .json record). Every checklist line that the validator does not cover must be marked
       with --mark N=pass|fail|na[:note]. The checkpoint is offered for approval only if the validator
       passed, every line is marked, and no BLOCKING line failed. Otherwise the sheet says BLOCKED.
log    writes the human's decision to the approval log in the exact format the validators read.
       An approval (Approved or Approved-pilot) is refused unless the review sheet for that checkpoint
       and version was offered for approval. The reviewer's own words go in --evidence.

The script never approves anything. Exit codes: 0 offered / logged, 1 blocked / refused, 3 checklist incomplete."""
import sys, os, re, csv, json, argparse, subprocess, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

def detect_skill():
    if (HERE / 'validate_run_package.py').is_file(): return 'skill1'
    if (HERE / 'validate-guidelines.py').is_file(): return 'skill3'
    if (HERE / 'validate-package.py').is_file(): return 'skill2'
    sys.exit('gate.py: cannot tell which skill this is (no validator next to it)')

PY = sys.executable or 'python3'
# key: (checklist heading prefix, approval-log checkpoint name, validator command or None)
GATES = {
    'skill1': {
        'art direction': ('Gate A', 'Art Direction Approval', None),
        'book plan': ('Gate 1', 'Gate 1 — Book Plan', None),
        'visual references': ('Gate 2', 'Gate 2 — Visual Reference Package', ['validate_run_package.py', '{run}']),
        'pilot scope': (None, 'Pilot scope', None),
    },
    'skill2': {
        'intake': ('Intake', None, None),
        'master': ('Gate 1', 'master', None),
        'object plan': ('Gate 2', 'object plan', None),
        'objects': ('Gate 3', 'objects', ['validate-package.py', '{run}', '--stage', 'objects']),
        'stage 0': ('Gate 4', 'stage 0', ['validate-package.py', '{run}', '--stage', 'stage0']),
        'psd': ('Gate 5', 'psd', ['validate-package.py', '{run}', '--stage', 'psd']),
    },
    'skill3': {
        'intake': ('Intake', None, ['validate-skill2-package.py', '{skill2}', '--stage', 'psd']),
        'sample guidelines': ('Gate 1', 'sample guidelines', ['validate-guidelines.py', '{file}', '{skill2}', '{mapping}', '--stage', 'sample']),
        'guideline psd': ('Gate 2', 'guideline psd', ['validate-guidelines.py', '{file}', '{skill2}', '{mapping}', '--stage', 'full']),
        'psb': ('Gate 3', 'psb', ['validate-guidelines.py', '{file}', '{skill2}', '{mapping}', '--stage', 'psb']),
        'game import': ('Gate 4', 'game import', None),
    },
}
STATUSES = ['Approved', 'Approved-pilot', 'Changes requested', 'Rejected']
CSV_FIELDS = ['checkpoint', 'artifact', 'version', 'status', 'reviewer', 'evidence', 'date', 'affected_outputs', 'supersedes_version', 'notes']

def slug(s): return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')

def checklist(heading):
    """Return ([(kind, blocking, text)], human_line) for one checkpoint section."""
    if heading is None: return [], 'Human decides: the approved subset. Record it with a version.'
    text = (ROOT / 'references' / 'gate-checklists.md').read_text(encoding='utf-8').splitlines()
    out, human, inside, kind = [], '', False, 'self'
    for line in text:
        if line.startswith('## '):
            if inside: break
            inside = line[3:].strip().lower().startswith(heading.lower())
            kind = 'self'; continue
        if not inside: continue
        s = line.strip()
        if s.lower() in ('auto', 'auto:'): kind = 'auto'; continue
        if s.lower().startswith('self-check'): kind = 'self'; continue
        if s.startswith('- [ ]'):
            body = s[5:].strip()
            out.append((kind, '**BLOCKING**' in body, body.replace('**BLOCKING** · ', '').replace('**BLOCKING**', '').strip()))
        elif s.lower().startswith('human decides'):
            human = s
    if not inside and not out: sys.exit(f'gate.py: no "## {heading}" section in references/gate-checklists.md')
    return out, human

def is_validator_line(text): return bool(re.search(r'validate[-_a-z]*\.py', text))

def run_validator(cmd, args):
    ab = lambda x: str(Path(x).resolve()) if x else ''
    vals = {'run': ab(args.run), 'file': ab(args.file), 'skill2': ab(args.skill2), 'mapping': ab(args.mapping)}
    for k in re.findall(r'\{(\w+)\}', ' '.join(cmd)):
        if not vals.get(k): return None, f'missing --{k} (needed to run {cmd[0]})', ''
    full = [PY, str(HERE / cmd[0])] + [c.format(**vals) for c in cmd[1:]] + list(args.extra or [])
    if args.production and cmd[0] == 'validate-skill2-package.py':
        full = [c if c != 'psd' else 'handoff' for c in full]
    p = subprocess.run(full, capture_output=True, text=True)
    run_validator.last = full
    return p.returncode, ' '.join(full[1:]), (p.stdout + p.stderr).strip()

def cmd_list(skill):
    for k, (h, cp, v) in GATES[skill].items():
        print(f'{k!r:22} checklist "{h}"  log name: {cp or "(no approval: intake)"}  validator: {" ".join(v) if v else "none"}')

def cmd_check(skill, args):
    gate = args.gate.lower()
    if gate not in GATES[skill]: sys.exit(f'gate.py: unknown checkpoint {args.gate!r}. Use one of: {", ".join(GATES[skill])}')
    heading, logname, cmd = GATES[skill][gate]
    lines, human = checklist(heading)
    vcode = vcmd = vout = None
    if cmd:
        vcode, vcmd, vout = run_validator(cmd, args)
    marks = {}
    for m in args.mark or []:
        mm = re.match(r'^(\d+)=(pass|fail|na)(?::(.*))?$', m.strip(), re.I)
        if not mm: sys.exit(f'gate.py: bad --mark {m!r}; use N=pass, N=fail:reason or N=na:reason')
        marks[int(mm.group(1))] = (mm.group(2).lower(), (mm.group(3) or '').strip())
    rows, reasons, n, unmarked = [], [], 0, []
    for kind, blocking, text in lines:
        if cmd and is_validator_line(text):
            ok = vcode == 0
            rows.append(('PASS' if ok else ('NOT RUN' if vcode is None else 'FAIL'), blocking, text, 'validator, see below', None))
            if vcode is not None and not ok:
                reasons.append(f'validator failed (exit {vcode})')
                try: errs = json.loads(vout[vout.index('{'):]).get('errors', [])
                except Exception: errs = [l.strip(' -') for l in vout.splitlines() if l.strip().startswith('-')]
                reasons += [f'  {e}' for e in errs[:8]] + ([f'  ... {len(errs) - 8} more in the validator output below'] if len(errs) > 8 else [])
            continue
        n += 1
        st, note = marks.get(n, (None, ''))
        if st is None: unmarked.append(n)
        if st == 'na' and not note: reasons.append(f'line {n} marked na without a reason')
        if st == 'fail' and blocking: reasons.append(f'BLOCKING line {n} failed: {text[:80]}')
        rows.append(({'pass': 'PASS', 'fail': 'FAIL', 'na': 'N/A'}.get(st, 'NOT CHECKED'), blocking, text, note, n))
    if cmd and vcode is None: reasons.append('validator not run: ' + vcmd)
    if unmarked: reasons.append('not checked yet: line(s) ' + ', '.join(map(str, unmarked)))
    extra_bad = [k for k in marks if k > n]
    if extra_bad: sys.exit(f'gate.py: --mark for line(s) {extra_bad} but this checklist has {n} lines to mark')
    offered = not reasons
    out = Path(args.run) / 'gates'; out.mkdir(parents=True, exist_ok=True)
    base = out / f'{slug(gate)}_{slug(args.version)}'
    artifact = args.artifact or f'{gate} {args.version}'
    md = [f'# Checkpoint: {gate} — version {args.version}', '']
    if logname is None:
        md.append('**INTAKE CHECK — no approval is asked here.** ' + ('Passed.' if offered else 'BLOCKED: fix the items below before starting work.'))
    elif reasons and all(r.startswith('not checked') for r in reasons):
        md.append('**NOT READY — finish the checklist before asking for approval.** Mark every line with --mark N=pass|fail|na:reason.')
        md += [''] + [f'- {r}' for r in reasons]
    elif offered:
        md.append(f'**APPROVAL REQUIRED — This is not the final output. Review and approve `{artifact}` before the next step.**')
    else:
        md.append('**BLOCKED — this checkpoint is not offered for approval.** No standing, pilot or test-quality approval covers it. Fix it, or show the failure and let the person decide what to do next.')
        md += [''] + [f'- {r}' for r in reasons]
    md += ['', '## Checklist', '']
    for st, blocking, text, note, num in rows:
        md.append(f'- {"[x]" if st in ("PASS", "N/A") else "[ ]"} {st}{" · BLOCKING" if blocking else ""}{f" · line {num}" if num else ""} · {text}' + (f' — {note}' if note else ''))
    if cmd:
        md += ['', '## Validator output (verbatim)', '', f'Command: `{vcmd}`', f'Exit code: {vcode}', '', '```', vout or '(no output)', '```']
    if human: md += ['', '## The person decides', '', human]
    md += ['', f'_Made by scripts/gate.py on {datetime.datetime.now().isoformat(timespec="seconds")}. The script never approves._']
    base.with_suffix('.md').write_text('\n'.join(md) + '\n', encoding='utf-8')
    rec = {'gate': gate, 'version': args.version, 'offered': offered, 'reasons': reasons, 'validator_exit': vcode,
           'validator_command': vcmd, 'validator_argv': getattr(run_validator, 'last', None) if cmd else None, 'marks': {str(k): v for k, v in marks.items()}, 'time': datetime.datetime.now().isoformat(timespec='seconds')}
    base.with_suffix('.json').write_text(json.dumps(rec, indent=2), encoding='utf-8')
    print('\n'.join(md))
    print(f'\n[review sheet: {base.with_suffix(".md")}]')
    if unmarked and not [r for r in reasons if not r.startswith('not checked')]:
        return 3
    return 0 if offered else 1

def cmd_log(skill, args):
    gate = args.gate.lower()
    if gate not in GATES[skill]: sys.exit(f'gate.py: unknown checkpoint {args.gate!r}. Use one of: {", ".join(GATES[skill])}')
    heading, logname, cmd = GATES[skill][gate]
    if logname is None: sys.exit('gate.py: the intake check has no approval to log')
    status = next((s for s in STATUSES if s.lower() == args.status.strip().lower()), None)
    if not status: sys.exit(f'gate.py: status must be one of {STATUSES}')
    if not args.reviewer.strip(): sys.exit('gate.py: --reviewer is required')
    if status.startswith('Approved'):
        if not args.evidence.strip(): sys.exit('gate.py: an approval needs --evidence: the reviewer\'s own words')
        rec_path = Path(args.run) / 'gates' / f'{slug(gate)}_{slug(args.version)}.json'
        if not rec_path.is_file():
            print(f'REFUSED: no review sheet for {gate} {args.version}. Run gate.py check first and show it to the person.'); return 1
        rec = json.loads(rec_path.read_text())
        if not rec.get('offered'):
            print(f'REFUSED: the review sheet for {gate} {args.version} is BLOCKED ({"; ".join(rec.get("reasons", []))}). '
                  'A blocked checkpoint cannot be approved, not even as a pilot.'); return 1
        if rec.get('validator_argv'):
            p = subprocess.run(rec['validator_argv'], capture_output=True, text=True)
            if p.returncode != 0:
                print(f'REFUSED: the validator no longer passes for {gate} {args.version} (the files changed after the review sheet was made). '
                      'Run gate.py check again.'); return 1
        if gate == 'game import' and not (args.evidence_file and Path(args.evidence_file).is_file()):
            print('REFUSED: game import needs --evidence-file (a screenshot or recording of the import).'); return 1
    today = datetime.date.today().isoformat()
    notes = args.notes or ''
    if status == 'Approved-pilot' and 'pilot' not in notes.lower(): notes = ('pilot / test quality. ' + notes).strip()
    if skill == 'skill1':
        try: import openpyxl
        except ImportError: sys.exit('gate.py: Skill 1 logs to Book Plan.xlsx and needs openpyxl')
        book = Path(args.run) / 'Book Plan.xlsx'
        if not book.is_file(): sys.exit(f'gate.py: {book} not found')
        wb = openpyxl.load_workbook(book); ws = wb['Approval Log']
        hdr = {str(c.value).strip(): c.column for c in ws[5] if c.value}
        cp_col, st_col = hdr['Checkpoint'], hdr['Status']
        # Fill the template's empty row for this checkpoint; a later decision gets a new row (the validator reads the last one).
        ver_col = hdr['Version']; art_col = hdr.get('Artifact / Scope', 2)
        same = [r for r in range(6, ws.max_row + 1) if str(ws.cell(r, cp_col).value or '').strip().lower().startswith(logname.lower()[:12])]
        open_status = lambda r: str(ws.cell(r, st_col).value or '').strip().lower() in ('', 'submitted', 'pending', 'in review')
        same_ver = lambda r: str(ws.cell(r, ver_col).value or '').strip() in ('', args.version)
        row = next((r for r in same if open_status(r) and same_ver(r)), None)
        template_artifact = ws.cell(same[0], art_col).value if same else None
        if row is None:
            row = max([r for r in range(6, ws.max_row + 1) if ws.cell(r, cp_col).value not in (None, '')] or [5]) + 1
            if template_artifact and not args.artifact: ws.cell(row, art_col).value = template_artifact
        vals = {'Checkpoint': logname, 'Artifact / Scope': args.artifact or logname, 'Version': args.version, 'Submitted Date': today,
                'Status': status, 'Approver': args.reviewer, 'Approval Date': today if status.startswith('Approved') else '',
                'Required Revisions': args.evidence if not status.startswith('Approved') else '', 'Notes': (f'Evidence: {args.evidence}. ' + notes).strip()}
        if not args.artifact and ws.cell(row, hdr.get('Artifact / Scope', 2)).value: vals.pop('Artifact / Scope')
        for k, v in vals.items():
            if k in hdr: ws.cell(row, hdr[k]).value = v
        wb.save(book)
        print(f'Logged in {book.name} / Approval Log row {row}: {logname} {args.version} {status} by {args.reviewer}')
    else:
        path = Path(args.run) / 'approval-log.csv'
        new = not path.is_file() or path.stat().st_size == 0
        with path.open('a', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=CSV_FIELDS)
            if new: w.writeheader()
            w.writerow({'checkpoint': logname, 'artifact': args.artifact or logname, 'version': args.version, 'status': status,
                        'reviewer': args.reviewer, 'evidence': args.evidence + (f' [{args.evidence_file}]' if args.evidence_file else ''),
                        'date': today, 'affected_outputs': args.affected or '', 'supersedes_version': args.supersedes or '', 'notes': notes})
        print(f'Logged in {path.name}: {logname} {args.version} {status} by {args.reviewer}')
    return 0

def main():
    skill = detect_skill()
    argv = sys.argv[1:]; extra = []
    if '--' in argv: i = argv.index('--'); argv, extra = argv[:i], argv[i + 1:]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('list')
    c = sub.add_parser('check'); l = sub.add_parser('log')
    for p in (c, l):
        p.add_argument('run', type=Path); p.add_argument('--gate', required=True); p.add_argument('--version', required=True)
        p.add_argument('--artifact')
    c.add_argument('--mark', action='append'); c.add_argument('--file', type=Path); c.add_argument('--skill2', type=Path); c.add_argument('--mapping', type=Path)
    c.add_argument('--production', action='store_true', help='intake/psd: use the stricter handoff stage')
    l.add_argument('--status', required=True); l.add_argument('--reviewer', required=True); l.add_argument('--evidence', default='')
    l.add_argument('--evidence-file'); l.add_argument('--notes'); l.add_argument('--affected'); l.add_argument('--supersedes')
    a = ap.parse_args(argv); a.extra = extra
    if a.cmd == 'list': cmd_list(skill); return 0
    return cmd_check(skill, a) if a.cmd == 'check' else cmd_log(skill, a)

if __name__ == '__main__': raise SystemExit(main())
