"""Synthetic Skill 3 run from a Skill 2 package. Usage: s3_build.py <s2_dir> <outdir> <layer_order: 1_bottom|1_top>"""
import sys, csv, shutil, os
from pathlib import Path
from PIL import Image, ImageChops, ImageFilter, ImageDraw
from psd_tools import PSDImage
from psd_tools.api.layers import PixelLayer, Group
src, out, order = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
if out.exists(): shutil.rmtree(out)
out.mkdir(parents=True)
STROKE=5; COLOR=(255,255,255)
man=list(csv.DictReader(open(src/'object_manifest.csv')))
s2=PSDImage.open(src/'FINAL_ARTWORK_APPROVED.psd')
W,H=s2.size
byname={l.name:l for l in s2.descendants()}
bg=byname['Layer 0'].topil().convert('RGB')
K=max(int(r['gameplay_layer']) for r in man)
def partial_gl(alpha):
    # outline ring of STROKE px just outside silhouette, then keep only corner/segment regions (partial cue)
    ring=ImageChops.subtract(alpha.filter(ImageFilter.MaxFilter(2*STROKE+1)),alpha)
    l,t,r,b=alpha.getbbox(); keep=Image.new('L',alpha.size,0); kd=ImageDraw.Draw(keep)
    cw,ch=max(1,(r-l)//3),max(1,(b-t)//3)
    corners=[(l-STROKE,t-STROKE),(r-cw,t-STROKE),(l-STROKE,b-ch),(r-cw,b-ch)]
    if os.environ.get('S3_CORNERS')=='2': corners=[corners[0],corners[3]]
    if os.environ.get('S3_CORNERS')=='1': corners=[corners[1]]
    for x0,y0 in corners:
        kd.rectangle([x0,y0,x0+cw+STROKE,y0+ch+STROKE],fill=255)
    return ImageChops.multiply(ring,keep)
gls={}
rows=[]
for n,r in enumerate(man,1):
    a=Image.open(src/r['filename']).convert('RGBA'); x,y=int(r['x']),int(r['y'])
    full=Image.new('L',(W,H),0); full.paste(a.getchannel('A'),(x,y))
    gl=partial_gl(full); gls[n]=(int(r['gameplay_layer']),gl)
    rows.append(dict(object_id=r['object_id'],source_layer_name=Path(r['filename']).stem,object_layer_name=str(n),guideline_layer_name=f'GL_{n}',
        gameplay_layer=r['gameplay_layer'],object_group_path=f"OBJ/Layer_{r['gameplay_layer']}/{n}",guideline_group_path=f"GL/Layer_{r['gameplay_layer']}/GL_{n}",z_order=r['z_order'],notes=''))
with open(out/'id-mapping.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
# same-layer collision audit
print('Same-layer GL collisions:')
for i in gls:
    for j in gls:
        if i<j and gls[i][0]==gls[j][0]:
            ov=ImageChops.multiply(gls[i][1],gls[j][1]).getbbox()
            if ov: print(f'  GL_{i} x GL_{j} (Layer_{gls[i][0]}) touch/cross at {ov}')
# assemble: BG bottom, then GL group, then OBJ group (GL-vs-OBJ order is NOT specified by the skill; we put GL under OBJ)
psd=PSDImage.new('RGB',(W,H)); psd.create_pixel_layer(bg,name='BG')
layer_ids=list(range(1,K+1)) if order=='1_bottom' else list(range(K,0,-1))
glg=psd.create_group(name='GL'); objg=psd.create_group(name='OBJ')
for k in layer_ids:
    gk=Group.new(glg,name=f'Layer_{k}'); ok=Group.new(objg,name=f'Layer_{k}')
    for n,r in enumerate(man,1):
        if int(r['gameplay_layer'])!=k: continue
        PixelLayer.frompil(Image.open(src/r['filename']).convert('RGBA'),ok,name=str(n),top=int(r['y']),left=int(r['x']))
        if os.environ.get('S3_BROKEN') and n==6: continue
        tgt=gk
        if os.environ.get('S3_BROKEN') and n==3: tgt=[g for g in glg if g.name!=f'Layer_{k}'][0] if len(list(glg))>1 else gk
        gl=gls[n][1]; bb=gl.getbbox(); rgba=Image.new('RGBA',(W,H),COLOR+(0,)); rgba.putalpha(gl)
        PixelLayer.frompil(rgba.crop(bb),tgt,name=f'GL_{n}',top=bb[1],left=bb[0])
psd.save(out/'PSD_WITH_GUIDELINES_REVIEW_v01.psd')
# PSB attempt: flip header version to 2 and save
psd._record.header = psd._record.header._replace(version=2) if hasattr(psd._record.header,'_replace') else psd._record.header
try:
    psd._record.header.version=2
except Exception as e: pass
psd.save(out/'FINAL_GAME_PRODUCTION.psb')
# Reopen & audit
for fn in ['PSD_WITH_GUIDELINES_REVIEW_v01.psd','FINAL_GAME_PRODUCTION.psb']:
    p=PSDImage.open(out/fn); raw=open(out/fn,'rb').read(6)
    objs=[l for l in p.descendants() if l.parent is not None and l.parent.name.startswith('Layer_') and l.parent.parent.name=='OBJ']
    gl=[l for l in p.descendants() if l.name.startswith('GL_')]
    print(fn,'header version',int.from_bytes(raw[4:6],'big'),'| OBJ layers',len(objs),'| GL layers',len(gl))
    # hide GL, composite, compare to Skill 2 reconstruction
    for l in p.descendants():
        if l.name=='GL': l.visible=False
    comp=p.composite(force=True).convert('RGB'); rec=Image.open(src/'reconstruction.png').convert('RGB')
    d=ImageChops.difference(comp,rec); bb=d.getbbox()
    npx=sum(1 for v in d.convert('L').point(lambda v:255 if v else 0).getdata() if v) if bb else 0
    print('   OBJ+BG composite vs Skill 2 reconstruction: diff bbox',bb,'changed px',npx)
