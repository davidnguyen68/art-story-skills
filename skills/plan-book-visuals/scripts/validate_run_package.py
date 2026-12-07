#!/usr/bin/env python3
"""Check observable files, mappings and recorded approvals for a Skill 1 run.
Run without flags before requesting Gate 2; run with --handoff after Gate 2 approval.
Human review and approval are separate and cannot be replaced by this script."""
import argparse
import struct
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

REQUIRE_GATE2=False
SHEETS=['Overview','Puzzle Plan','Character Plan','Setting Plan','Handoff Map','Approval Log']
NS={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}

def read_book(path):
    with zipfile.ZipFile(path) as z:
        strings=[]
        if 'xl/sharedStrings.xml' in z.namelist():
            strings=[''.join(e.itertext()) for e in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si',NS)]
        meta=ET.fromstring(z.read('xl/workbook.xml'))
        rels=ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
        targets={r.get('Id'):r.get('Target') for r in rels}
        result={}
        for s in meta.findall('m:sheets/m:sheet',NS):
            target=targets[s.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')]
            target=target.lstrip('/') if target.startswith('/') else 'xl/'+target
            rows=[]
            for row in ET.fromstring(z.read(target)).findall('m:sheetData/m:row',NS):
                vals={}
                for c in row:
                    v=c.find('m:v',NS); ins=c.find('m:is',NS)
                    value=''.join(ins.itertext()) if ins is not None else (v.text or '') if v is not None else ''
                    if c.get('t')=='s':value=strings[int(value)]
                    vals[''.join(x for x in c.get('r','') if x.isalpha())]=value
                rows.append((int(row.get('r')),vals))
            headers=next((v for n,v in rows if n==5),{})
            result[s.get('name')]=[{headers.get(k,k):v for k,v in vals.items()} for n,vals in rows if n>=6]
        return result

def validate(root):
    issues=[]
    if not (root/'Art_Direction.txt').is_file() or not (root/'Art_Direction.txt').read_text(encoding='utf-8').strip():
        issues.append('Missing or empty Art_Direction.txt')
    books=list(root.glob('*.xlsx'))
    if len(books)!=1:return issues+['Expected one XLSX at run root']
    try:book=read_book(books[0])
    except Exception as exc:return issues+[f'Unreadable workbook: {exc}']
    if list(book)!=SHEETS:issues.append('Workbook must contain exactly six required tabs in order')
    puzzles=[r for r in book.get('Puzzle Plan',[]) if r.get('Puzzle ID')]
    ids=[r['Puzzle ID'] for r in puzzles]
    if not ids or len(ids)!=len(set(ids)):issues.append('Missing or duplicate puzzle IDs')
    mappings=[r for r in book.get('Handoff Map',[]) if r.get('Puzzle ID')]
    if sorted(r['Puzzle ID'] for r in mappings)!=sorted(ids):issues.append('Handoff must map every puzzle exactly once')
    # Pilot scope: rows marked out of scope are skipped only when a Pilot scope approval is logged.
    out_scope={r['Puzzle ID'] for r in puzzles if 'out of pilot scope' in r.get('Row Status','').lower()}
    if out_scope:
        prow=next((r for r in book.get('Approval Log',[]) if r.get('Checkpoint','').strip().lower().startswith('pilot scope')),None)
        if not prow or prow.get('Status','').strip()!='Approved' or not prow.get('Version','').strip():
            issues.append('Puzzles marked Out of pilot scope ('+', '.join(sorted(out_scope))+') but no Approved "Pilot scope" row with a version in the Approval Log')
            out_scope=set()
        elif out_scope==set(ids):issues.append('Pilot scope leaves no puzzle in scope');out_scope=set()
        else:print('NOTE: pilot scope approved; skipping '+', '.join(sorted(out_scope))+'. This is not a full-book validation.')
    mappings=[r for r in mappings if r['Puzzle ID'] not in out_scope]
    settings=[r for r in book.get('Setting Plan',[]) if r.get('Puzzle ID')]
    if set(r['Puzzle ID'] for r in settings)-set(ids):issues.append('Setting Plan contains unknown puzzle IDs')
    # Read ratio from labelled Overview cells directly (Overview is not a row table).
    ratio='3:4'
    with zipfile.ZipFile(books[0]) as z:
        # Template uses inline/shared strings; handle through a tiny whole-cell reader.
        ss=[]
        if 'xl/sharedStrings.xml' in z.namelist():ss=[''.join(e.itertext()) for e in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si',NS)]
        for row in ET.fromstring(z.read('xl/worksheets/sheet1.xml')).findall('m:sheetData/m:row',NS):
            vals={}
            for c in row:
                v=c.find('m:v',NS);ins=c.find('m:is',NS)
                t=''.join(ins.itertext()) if ins is not None else (v.text or '') if v is not None else ''
                if c.get('t')=='s':t=ss[int(t)]
                vals[''.join(x for x in c.get('r','') if x.isalpha())]=t
            if vals.get('A')=='Background ratio':ratio=vals.get('B','')
    try:rw,rh=[int(x) for x in ratio.lower().replace('x',':').split(':')];assert rw>0 and rh>0
    except Exception:
        hint=' (Excel turned it into a time: type it as text, e.g. 3x4)' if ratio.replace('.','',1).isdigit() else ''
        issues.append('Background ratio must be recorded as positive width:height'+hint);rw=rh=0
    def file_check(value,png=True,where=''):
        if not value:issues.append(f'Blank required file mapping{(" ("+where+")") if where else ""}');return None
        p=(root/value).resolve()
        if not p.is_relative_to(root.resolve()):issues.append(f'Path escapes package: {value}');return None
        if not p.is_file():issues.append(f'Missing reference: {value}');return None
        if png:
            data=p.read_bytes()
            if p.suffix.lower()!='.png' or len(data)<24 or data[:8]!=b'\x89PNG\r\n\x1a\n' or data[12:16]!=b'IHDR':
                issues.append(f'Invalid PNG header: {value}');return None
            return struct.unpack('>II',data[16:24])
        return p
    for r in mappings:
        pid=r['Puzzle ID'];views=[r.get(f'Background View {i}','') for i in range(1,5)]
        if len(set(views))!=4:issues.append(f'{pid}: four distinct background files required')
        for v in views:
            size=file_check(v)
            if size and rw and size[0]*rh!=size[1]*rw:issues.append(f'{pid}: wrong background ratio: {v}')
        rec=r.get('Recommended View ID')
        if rec not in ['V01','V02','V03','V04']:issues.append(f'{pid}: invalid recommended view')
        elif r.get('Recommended Background','').strip()!=views[int(rec[-1])-1]:issues.append(f'{pid}: Recommended Background must equal the {rec} file path')
        for field in ['Approved Book Plan Version','Approved Art Direction Version','Sheet / Panel Mapping']:
            if not r.get(field):issues.append(f'{pid}: missing {field}')
        if r.get('Character IDs'):
            if not r.get('Expression / Face-angle IDs'):issues.append(f'{pid}: missing expression/angle IDs')
            for v in r.get('Character Reference Filenames','').split(';'):
                file_check(v.strip(),where=f'{pid} Character Reference Filenames')
        rows=[s for s in settings if s['Puzzle ID']==pid]
        if sorted(s.get('View ID','') for s in rows)!=['V01','V02','V03','V04']:issues.append(f'{pid}: Setting Plan requires V01–V04')
        if sum(s.get('Recommended View','').lower()=='yes' for s in rows)!=1:issues.append(f'{pid}: exactly one recommended setting view required')
        for s in rows:
            for f in ['Angle','Shot Distance','Narrative Purpose','Canonical Layout / Landmarks','Continuity Locks']:
                if not s.get(f):issues.append(f'{pid} {s.get("View ID")}: missing {f}')
            vid=s.get('View ID','')
            if vid in ['V01','V02','V03','V04'] and s.get('Reference Filename')!=views[int(vid[-1])-1]:issues.append(f'{pid}: setting/handoff filename mismatch')
    characters=[r for r in book.get('Character Plan',[]) if r.get('Character ID')]
    known={r['Character ID'] for r in characters}
    if out_scope:
        import re
        def in_scope(r):
            pz=set(re.findall(r'[A-Za-z]+-?\d+',r.get('Puzzle IDs / Frequency',''))) & set(ids)
            return not pz or bool(pz-out_scope)
        characters=[r for r in characters if in_scope(r)]
    for r in mappings:
        if set(x.strip() for x in r.get('Character IDs','').split(';') if x.strip())-known:issues.append(f'{r["Puzzle ID"]}: unknown character ID')
    if characters:
        casts=list((root/'Visual References'/'Characters').glob('CAST-MASTER*.png'))
        if not casts:issues.append('Missing master-cast PNG')
        for c in casts:file_check(str(c.relative_to(root)))
    for r in characters:
        cid=r['Character ID']
        if r.get('Reference Priority','').strip().lower()=='recurring prop':
            for v in r.get('Model Sheet Files','').split(';'):file_check(v.strip(),where=f'{cid} Model Sheet Files')
            if r.get('Coverage Blockers'):issues.append(f'{cid}: unresolved coverage blockers')
            continue
        for count,detail in [('Expression Count','Expression IDs / Puzzle IDs'),('Face-angle Count','Face-angle IDs / Puzzle IDs')]:
            listed=[x for x in r.get(detail,'').split(';') if x.strip()]
            try:
                if listed and int(float(r.get(count,'0')))!=len(listed):issues.append(f'{cid}: {count} is {r.get(count)} but {len(listed)} IDs are listed in {detail}')
            except Exception:pass
        for count,detail in [('Expression Count','Expression IDs / Puzzle IDs'),('Face-angle Count','Face-angle IDs / Puzzle IDs')]:
            try:assert int(float(r.get(count,'0')))>0
            except Exception:issues.append(f'{cid}: missing positive {count}')
            if not r.get(detail):issues.append(f'{cid}: missing {detail}')
        if not r.get('Sheet Panel Mapping'):issues.append(f'{cid}: missing sheet/panel mapping')
        for field in ['Model Sheet Files','Face-angle Sheet Files','Expression Sheet Files']:
            for v in r.get(field,'').split(';'):file_check(v.strip(),where=f'{cid} {field}')
        if r.get('Key Moments / Emotions / Puzzle IDs'):
            for v in r.get('Key-moment Sheet Files','').split(';'):file_check(v.strip(),where=f'{cid} Key-moment Sheet Files')
        if r.get('Coverage Blockers'):issues.append(f'{cid}: unresolved coverage blockers')
    # Generation log: every mapped background must be logged with its real final size.
    glog=root/'Visual References'/'generation-log.csv'
    if not glog.is_file():issues.append('Missing Visual References/generation-log.csv (one row per generated file: asset_id, file, native_width, native_height, final_width, final_height, method, attempts, status)')
    else:
        import csv
        try:rows=list(csv.DictReader(glog.open(encoding='utf-8-sig')))
        except Exception as exc:rows=[];issues.append(f'Unreadable generation-log.csv: {exc}')
        need={'asset_id','file','native_width','native_height','final_width','final_height','method','attempts','status'}
        if rows and need-set(rows[0]):issues.append('generation-log.csv missing columns: '+', '.join(sorted(need-set(rows[0]))))
        else:
            byfile={}
            for i,g in enumerate(rows,start=2):
                st=g.get('status','').strip().lower(); m=g.get('method','').strip().lower()
                if st not in ('accepted','gate2_candidate','rejected','blocked'):issues.append(f'generation-log.csv line {i}: bad status {g.get("status")!r}')
                if m not in ('native','outpaint','crop','upscale'):issues.append(f'generation-log.csv line {i}: bad method {g.get("method")!r}')
                try:nw,nh,fw,fh=(int(float(g[k])) for k in ('native_width','native_height','final_width','final_height'))
                except Exception:issues.append(f'generation-log.csv line {i}: sizes must be numbers');continue
                if m=='native' and (nw,nh)!=(fw,fh):issues.append(f'generation-log.csv line {i}: method native but size changed {nw}x{nh} -> {fw}x{fh}')
                if st in ('accepted','gate2_candidate'):
                    byfile[g.get('file','').strip()]=st
                    p=root/g.get('file','').strip()
                    if p.is_file() and p.suffix.lower()=='.png':
                        d=p.read_bytes()[:24]
                        if len(d)==24 and struct.unpack('>II',d[16:24])!=(fw,fh):issues.append(f'generation-log.csv line {i}: logged final size {fw}x{fh} does not match file {struct.unpack(">II",d[16:24])}')
            for r in mappings:
                for v in [r.get(f'Background View {k}','') for k in range(1,5)]:
                    if v and v.strip() not in byfile:issues.append(f'{r["Puzzle ID"]}: {v} has no accepted/gate2_candidate row in generation-log.csv')
                    elif v and REQUIRE_GATE2 and byfile[v.strip()]!='accepted':issues.append(f'{r["Puzzle ID"]}: {v} is still a gate2_candidate; the Gate 2 reviewer must accept it before handoff')
            # Character references (cast, sheets, per-puzzle mappings) follow the same rule as backgrounds.
            cfiles=[]
            if characters:cfiles+=[str(c.relative_to(root)) for c in (root/'Visual References'/'Characters').glob('CAST-MASTER*.png')]
            for r in characters:
                for field in ['Model Sheet Files','Face-angle Sheet Files','Expression Sheet Files','Key-moment Sheet Files']:
                    cfiles+=[v.strip() for v in r.get(field,'').split(';') if v.strip()]
            for r in mappings:cfiles+=[v.strip() for v in r.get('Character Reference Filenames','').split(';') if v.strip()]
            for v in dict.fromkeys(cfiles):
                if v not in byfile:issues.append(f'{v}: character reference has no accepted/gate2_candidate row in generation-log.csv')
                elif REQUIRE_GATE2 and byfile[v]!='accepted':issues.append(f'{v}: character reference is still a gate2_candidate; the Gate 2 reviewer must accept it before handoff')
    log={r.get('Checkpoint','').strip():r for r in book.get('Approval Log',[]) if r.get('Checkpoint')}
    def approved(name):
        row=next((v for k,v in log.items() if k.lower().startswith(name.lower())),None)
        return row if row and row.get('Status','').strip()=='Approved' and row.get('Version','').strip() else None
    ad=approved('Art Direction Approval'); g1=approved('Gate 1')
    if not ad:issues.append('Approval Log: Art Direction Approval is not Approved with a version')
    if not g1:issues.append('Approval Log: Gate 1 — Book Plan is not Approved with a version')
    g2=next((v for k,v in log.items() if k.lower().startswith('gate 2')),{})
    if REQUIRE_GATE2 and not approved('Gate 2'):issues.append('Approval Log: Gate 2 — Visual Reference Package is not Approved with a version (needed for handoff)')
    for r in mappings:
        if g1 and r.get('Approved Book Plan Version','').strip()!=g1['Version'].strip():issues.append(f"{r['Puzzle ID']}: Approved Book Plan Version does not match Gate 1 version {g1['Version']}")
        if ad and r.get('Approved Art Direction Version','').strip()!=ad['Version'].strip():issues.append(f"{r['Puzzle ID']}: Approved Art Direction Version does not match approved {ad['Version']}")
    for p in root.rglob('*'):
        if p.is_file() and (p.suffix.lower() in ['.psd','.psb'] or any(t in p.stem.lower() for t in ['master_artwork','stage_0','stage0','playable_object'])):
            issues.append(f'Out-of-scope asset: {p.relative_to(root)}')
    return issues

def main():
    global REQUIRE_GATE2
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('run_directory',type=Path);ap.add_argument('--handoff',action='store_true',help='also require Gate 2 approval');args=ap.parse_args()
    REQUIRE_GATE2=args.handoff
    if not args.run_directory.is_dir():ap.error('Run directory not found')
    try:issues=validate(args.run_directory.resolve())
    except Exception as exc:print(f'Cannot validate package: {exc}');return 2
    for issue in issues:print('- '+issue)
    if issues:return 1
    print('Observable file/mapping checks passed. Review image readability, spatial/character continuity, expression counts and explicit version approvals manually.')
    return 0

if __name__=='__main__':raise SystemExit(main())
