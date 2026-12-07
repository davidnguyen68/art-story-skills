"""Build a synthetic Skill 1 run package and variants. Usage: s1_build.py <template.xlsx> <outdir> <variant>"""
import sys, shutil, openpyxl
from pathlib import Path
from PIL import Image, ImageDraw
tpl, out, variant = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
if out.exists(): shutil.rmtree(out)
out.mkdir(parents=True)
(out/'Art_Direction.txt').write_text('ART DIRECTION — Test — v01\nStatus: Approved\n', encoding='utf-8')
bgsize = (1024,1536) if variant=='bg_2x3' else (1200,1600)
def png(rel, size, color):
    p = out/rel; p.parent.mkdir(parents=True, exist_ok=True)
    im = Image.new('RGB', size, color); ImageDraw.Draw(im).text((20,20), rel, fill='black'); im.save(p)
    return rel
book = out/'Book Plan.xlsx'; shutil.copy(tpl, book)
wb = openpyxl.load_workbook(book)
pp, cp, sp, hm, al = (wb[n] for n in ['Puzzle Plan','Character Plan','Setting Plan','Handoff Map','Approval Log'])
chars = [('CH-01','Geppetto','Must-lock')]
if variant=='prop': chars.append(('PR-01','Talking log (recurring prop)','Recurring prop'))
r=6
for cid,name,prio in chars:
    files={}
    for kind in ['MODEL','FACE-ANGLES','EXPRESSIONS-01']:
        files[kind]=png(f'Visual References/Characters/{cid}/{cid}_{kind}_v01.png',(2000,1200),'#ddd')
    row={'A':cid,'B':name,'D':prio,'E':'PZ-01;PZ-02'}
    if prio!='Recurring prop':
        row.update({'S':3,'T':'EX-01 calm/PZ-01;EX-02 fear/PZ-02;EX-03 relief/PZ-02','U':'front;3/4;profile','V':3,'W':'FA-01 front/PZ-01;FA-02 3-4/PZ-02;FA-03 profile/PZ-02',
                    'Y':files['MODEL'],'Z':files['FACE-ANGLES'],'AA':files['EXPRESSIONS-01'],'AC':'EX-01=EXPRESSIONS-01#P1'})
    else:
        row.update({'Y':files['MODEL'],'AC':'MODEL#P1'})
    for k,v in row.items(): cp[f'{k}{r}']=v
    r+=1
png('Visual References/Characters/CAST-MASTER_v01.png',(2400,1200),'#eee')
srow=6
for i,pid in enumerate(['PZ-01','PZ-02'],start=6):
    pp[f'A{i}']=pid; pp[f'B{i}']=i-5; pp[f'D{i}']=f'Title {pid}'
    views=[png(f'Visual References/Backgrounds/{pid}/{pid}_BG-V0{v}_v01.png', bgsize, '#cde') for v in range(1,5)]
    if variant=='dup_view' and pid=='PZ-02': views[3]=views[2]
    for v in range(4):
        vals={'A':'SET-01','B':'Workshop','C':pid,'D':f'V0{v+1}','E':'eye level','F':['wide','medium','close','medium'][v],'G':'establish',
              'H':'Yes' if v==0 else 'No','J':'bench left, door right','O':'door/window fixed','R':views[v]}
        for k,val in vals.items(): sp[f'{k}{srow}']=val
        srow+=1
    hv={'A':pid,'C':'BP-v01','D':'SET-01','E':views[0],'F':'CH-01' + (';PR-01' if variant=='prop' else ''),
        'G':'Visual References/Characters/CH-01/CH-01_MODEL_v01.png','N':views[0],'O':views[1],'P':views[2],'Q':views[3],
        'R':'V01','S':'EX-01;FA-01','U':'EX-01=EXPRESSIONS-01#P1','V':'AD-v01'}
    for k,val in hv.items(): hm[f'{k}{i}']=val
# Generation log (v2.1): one row per generated reference, real sizes.
if variant!='nolog':
    import csv
    rows=[]
    for f in sorted((out/'Visual References').rglob('*.png')):
        from PIL import Image as _I
        w,h=_I.open(f).size
        st='gate2_candidate' if ((variant=='candidate' and 'BG-V02' in f.name) or (variant=='charcandidate' and 'MODEL' in f.name)) else 'accepted'
        if variant=='charunlogged' and 'MODEL' in f.name: continue
        fw,fh=(w+10,h) if (variant=='badsize' and 'BG-V01' in f.name) else (w,h)
        rows.append({'asset_id':f.stem,'file':str(f.relative_to(out)),'native_width':1086,'native_height':1448,'final_width':fw,'final_height':fh,'method':'upscale','attempts':1,'status':st})
    with open(out/'Visual References'/'generation-log.csv','w',newline='') as fh_:
        wr=csv.DictWriter(fh_,fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)
if variant in ('pilot','pilot_noapproval'):
    pp['Z7']='Out of pilot scope'
    import shutil as _sh; _sh.rmtree(out/'Visual References'/'Backgrounds'/'PZ-02')
    if variant=='pilot':
        al['A12']='Pilot scope'; al['B12']='PZ-01 only (skill test)'; al['C12']='PS-v01'; al['E12']='Approved'; al['F12']='David'
# Approval log intentionally left with NO approvals (statuses blank) for every variant
wb.save(book)
print('built', out, variant)
