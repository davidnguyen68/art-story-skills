#!/usr/bin/env python3
"""Book Plan workbook writer: write Book Plan.xlsx from structured data and fill the fields that can be worked
out, so nobody types paths, counts or versions by hand.

  python scripts/book_plan.py write <run> --data plan.json     # new or updated plan (before Gate 1)
  python scripts/book_plan.py fill  <run>                      # after images exist (before Gate 2): paths, sizes, versions
  python scripts/book_plan.py check <run>                      # this script's checks + validate_run_package.py

plan.json (every key optional except puzzles; names are the exact column headers of each tab):
  {"overview":   {"Run ID": "...", "Book title": "...", "Proposed exact puzzle count": 2, "Background ratio": "3:4", ...},
   "puzzles":    [{"Puzzle ID": "PZ-01", "Story Sequence": 1, "Puzzle Title": "...", "Setting ID": "SET-01", ...}],
   "characters": [{"Character ID": "CH-01", "Expression IDs / Puzzle IDs": "EX-01 calm/PZ-01;EX-02 fear/PZ-02", ...}],
   "settings":   [{"Setting ID": "SET-01", "Puzzle ID": "PZ-01", "View ID": "V01", "Recommended View": "Yes", ...}],
   "handoff":    [{"Puzzle ID": "PZ-01", "Character IDs": "CH-01", ...}]}
Overview keys are the labels in column A; the value goes in column B.

What is filled for you
  * Character Plan: Expression Count and Face-angle Count from the ID lists (a typed count that disagrees is an error).
  * Setting Plan: Reference Filename = Visual References/Backgrounds/<Puzzle>/<Puzzle>_BG-<View>_v01.png when blank;
    Width px / Height px measured from the file once it exists.
  * Handoff Map, one row per puzzle: Puzzle Title, Setting ID, Background View 1-4 (the V01-V04 files),
    Recommended View ID and Recommended Background (the view marked Recommended View = Yes),
    Approved Book Plan Version and Approved Art Direction Version (from the Approved rows of the Approval Log).
  * Ratio and version cells are written as text, so Excel cannot turn 3:4 into a time.
Unknown column names are refused (with the valid names), so a typo never becomes a silent new column."""
import sys, json, re, shutil, argparse, subprocess
from pathlib import Path

try:
    import openpyxl
except ImportError:
    sys.exit('book_plan.py needs openpyxl')

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE.parent / 'assets' / 'Book Plan.xlsx'
TABS = {'puzzles': 'Puzzle Plan', 'characters': 'Character Plan', 'settings': 'Setting Plan', 'handoff': 'Handoff Map'}
KEYS = {'Puzzle Plan': ('Puzzle ID',), 'Character Plan': ('Character ID',), 'Setting Plan': ('Puzzle ID', 'View ID'), 'Handoff Map': ('Puzzle ID',)}
TEXT_LABELS = ('ratio', 'version', 'run id')
FORMULA_COLS = {'Puzzle Plan': ('Narration Word Count',)}

def headers(ws):
    return {str(c.value).strip(): c.column for c in ws[5] if c.value not in (None, '')}

def data_rows(ws, key):
    col = headers(ws)[key]
    return [r for r in range(6, ws.max_row + 1) if str(ws.cell(r, col).value or '').strip()]

def find_row(ws, keys, rec):
    h = headers(ws)
    for r in range(6, ws.max_row + 1):
        if all(str(ws.cell(r, h[k]).value or '').strip() == str(rec.get(k, '')).strip() for k in keys): return r
    return None

def next_row(ws, key):
    used = data_rows(ws, key)
    return (max(used) + 1) if used else 6

def setv(ws, r, c, v, text=False):
    cell = ws.cell(r, c)
    if v is None: return
    if text: cell.number_format = '@'; v = str(v)
    cell.value = v

def ids(s): return [x.strip() for x in str(s or '').split(';') if x.strip()]

def cmd_write(run, a):
    data = json.loads(Path(a.data).read_text(encoding='utf-8'))
    book = run / 'Book Plan.xlsx'
    new = not book.is_file()
    if new: print(f'Starting {book.name} from the skill template')
    wb = openpyxl.load_workbook(TEMPLATE if new else book); errors = []
    ov = wb['Overview']; labels = {str(ov.cell(r, 1).value).strip(): r for r in range(1, ov.max_row + 1) if ov.cell(r, 1).value}
    for k, v in (data.get('overview') or {}).items():
        if k not in labels: errors.append(f'Overview has no label {k!r}'); continue
        setv(ov, labels[k], 2, v, text=any(t in k.lower() for t in TEXT_LABELS))
    for key, tab in TABS.items():
        ws = wb[tab]; h = headers(ws)
        for i, rec in enumerate(data.get(key) or [], 1):
            bad = [k for k in rec if k not in h]
            if bad: errors.append(f'{tab} row {i}: unknown column(s) {bad}. Valid: {list(h)}'); continue
            if any(not str(rec.get(k, '')).strip() for k in KEYS[tab]): errors.append(f'{tab} row {i}: needs {" and ".join(KEYS[tab])}'); continue
            r = find_row(ws, KEYS[tab], rec) or next_row(ws, KEYS[tab][0])
            for k, v in rec.items():
                if k in FORMULA_COLS.get(tab, ()): continue
                setv(ws, r, h[k], v, text=('version' in k.lower()))
    if errors:
        print('NOT WRITTEN:'); [print('  ' + e) for e in errors]; return 1
    notes = derive(wb, run)
    if any(n.startswith('ERROR') for n in notes):
        print('NOT WRITTEN (fix these first):'); report(wb, run); return 1
    run.mkdir(parents=True, exist_ok=True); wb.save(book); print(f'Wrote {book}')
    return report(wb, run)

def derive(wb, run):
    notes = []
    # Character counts from the ID lists
    cp = wb['Character Plan']; h = headers(cp)
    for r in data_rows(cp, 'Character ID'):
        if str(cp.cell(r, h['Reference Priority']).value or '').strip().lower() == 'recurring prop': continue
        for cnt, lst in (('Expression Count', 'Expression IDs / Puzzle IDs'), ('Face-angle Count', 'Face-angle IDs / Puzzle IDs')):
            n = len(ids(cp.cell(r, h[lst]).value)); cur = cp.cell(r, h[cnt]).value
            if not n: continue
            if cur in (None, ''): cp.cell(r, h[cnt]).value = n
            elif int(float(cur)) != n: notes.append(f'ERROR Character Plan {cp.cell(r, h["Character ID"]).value}: {cnt} is {cur} but {n} IDs are listed')
    # Setting filenames and sizes
    sp = wb['Setting Plan']; hs = headers(sp)
    for r in data_rows(sp, 'Puzzle ID'):
        pid, vid = (str(sp.cell(r, hs[k]).value).strip() for k in ('Puzzle ID', 'View ID'))
        if not str(sp.cell(r, hs['Reference Filename']).value or '').strip() and re.fullmatch(r'V0[1-4]', vid):
            sp.cell(r, hs['Reference Filename']).value = f'Visual References/Backgrounds/{pid}/{pid}_BG-{vid}_v01.png'
        f = run / str(sp.cell(r, hs['Reference Filename']).value)
        if f.is_file():
            try:
                from PIL import Image
                with Image.open(f) as im: sp.cell(r, hs['Width px']).value, sp.cell(r, hs['Height px']).value = im.size
            except Exception as e: notes.append(f'ERROR {f.name}: unreadable image ({e})')
    # Approved versions
    al = wb['Approval Log']; ha = headers(al)
    def approved(prefix):
        v = None
        for r in range(6, al.max_row + 1):
            cp_ = str(al.cell(r, ha['Checkpoint']).value or '').strip().lower()
            if cp_.startswith(prefix.lower()):
                st = str(al.cell(r, ha['Status']).value or '').strip()
                if st == 'Approved' and str(al.cell(r, ha['Version']).value or '').strip(): v = str(al.cell(r, ha['Version']).value).strip()
                elif st: v = None if st != 'Approved' else v
        return v
    bp, ad = approved('Gate 1'), approved('Art Direction Approval')
    # Handoff rows
    pp = wb['Puzzle Plan']; hp = headers(pp); hm = wb['Handoff Map']; hh = headers(hm)
    for r in data_rows(pp, 'Puzzle ID'):
        pid = str(pp.cell(r, hp['Puzzle ID']).value).strip()
        hr = find_row(hm, ('Puzzle ID',), {'Puzzle ID': pid}) or next_row(hm, 'Puzzle ID')
        hm.cell(hr, hh['Puzzle ID']).value = pid
        for src, dst in (('Puzzle Title', 'Puzzle Title'), ('Setting ID', 'Setting ID')):
            if hm.cell(hr, hh[dst]).value in (None, '') and pp.cell(r, hp[src]).value not in (None, ''): hm.cell(hr, hh[dst]).value = pp.cell(r, hp[src]).value
        views = {}; rec = []; sids = set()
        for s in data_rows(sp, 'Puzzle ID'):
            if str(sp.cell(s, hs['Puzzle ID']).value).strip() == pid:
                vid = str(sp.cell(s, hs['View ID']).value).strip(); views[vid] = sp.cell(s, hs['Reference Filename']).value
                if sp.cell(s, hs['Setting ID']).value: sids.add(str(sp.cell(s, hs['Setting ID']).value).strip())
                if str(sp.cell(s, hs['Recommended View']).value or '').strip().lower() == 'yes': rec.append(vid)
        if hm.cell(hr, hh['Setting ID']).value in (None, '') and len(sids) == 1: hm.cell(hr, hh['Setting ID']).value = sids.pop()
        for i in range(1, 5):
            if f'V0{i}' in views: hm.cell(hr, hh[f'Background View {i}']).value = views[f'V0{i}']
        if len(rec) == 1:
            hm.cell(hr, hh['Recommended View ID']).value = rec[0]; hm.cell(hr, hh['Recommended Background']).value = views.get(rec[0])
            pv = pp.cell(r, hp['Recommended View ID'])
            if pv.value in (None, ''): pv.value = rec[0]
            elif str(pv.value).strip() != rec[0]: notes.append(f'ERROR {pid}: Puzzle Plan Recommended View ID {pv.value} but Setting Plan marks {rec[0]}')
        else: notes.append(f'ERROR {pid}: Setting Plan must mark exactly one Recommended View = Yes (found {len(rec)})')
        if sorted(views) != ['V01', 'V02', 'V03', 'V04']: notes.append(f'ERROR {pid}: Setting Plan needs V01-V04 (found {sorted(views)})')
        for col, val in (('Approved Book Plan Version', bp), ('Approved Art Direction Version', ad)):
            if val: c = hm.cell(hr, hh[col]); c.number_format = '@'; c.value = val
    if not bp: notes.append('note: Gate 1 is not Approved yet, so Approved Book Plan Version is left for later (run fill after approval)')
    if not ad: notes.append('note: Art Direction is not Approved yet, so Approved Art Direction Version is left for later')
    ov = wb['Overview']
    for rr in range(1, ov.max_row + 1):
        if str(ov.cell(rr, 1).value or '').strip() == 'Background ratio':
            c = ov.cell(rr, 2)
            if not isinstance(c.value, str):
                import datetime
                if isinstance(c.value, (datetime.time, datetime.datetime)): c.value = f'{c.value.hour}:{c.value.minute}'; notes.append(f'fixed: Background ratio had been turned into a time; written back as text {c.value}')
                elif c.value is None: c.value = '3:4'
            c.number_format = '@'
    wb._bp_notes = notes
    return notes

def report(wb, run):
    notes = getattr(wb, '_bp_notes', [])
    for n in notes: print('  ' + n)
    # narration limit
    ov = wb['Overview']; mx = None
    for r in range(1, ov.max_row + 1):
        if str(ov.cell(r, 1).value or '').strip() == 'Maximum narration words':
            try: mx = int(ov.cell(r, 2).value)
            except Exception: mx = None
    errs = [n for n in notes if n.startswith('ERROR')]
    if mx:
        pp = wb['Puzzle Plan']; hp = headers(pp)
        for r in data_rows(pp, 'Puzzle ID'):
            w = len(str(pp.cell(r, hp['Narration / Voice-over']).value or '').split())
            if w > mx: errs.append(f'{pp.cell(r, hp["Puzzle ID"]).value}: narration has {w} words (maximum {mx})'); print('  ERROR ' + errs[-1])
    return 1 if errs else 0

def cmd_fill(run, a):
    book = run / 'Book Plan.xlsx'
    if not book.is_file(): print(f'{book} not found'); return 2
    wb = openpyxl.load_workbook(book); derive(wb, run); wb.save(book); print(f'Filled derived fields in {book}')
    return report(wb, run)

def cmd_check(run, a):
    book = run / 'Book Plan.xlsx'
    wb = openpyxl.load_workbook(book); derive(wb, run)   # in memory only: shows what fill would change
    r1 = report(wb, run)
    v = [sys.executable, str(HERE / 'validate_run_package.py'), str(run)] + (['--handoff'] if a.handoff else [])
    p = subprocess.run(v, capture_output=True, text=True); print((p.stdout + p.stderr).strip())
    return 1 if (r1 or p.returncode) else 0

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['write', 'fill', 'check']); ap.add_argument('run', type=Path)
    ap.add_argument('--data'); ap.add_argument('--handoff', action='store_true')
    a = ap.parse_args()
    if a.cmd == 'write' and not a.data: ap.error('write needs --data plan.json')
    return {'write': cmd_write, 'fill': cmd_fill, 'check': cmd_check}[a.cmd](a.run, a)

if __name__ == '__main__': raise SystemExit(main())
