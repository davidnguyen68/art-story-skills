"""Synthetic Skill 2 run: master, objects, Stage 0, CSVs, PSD. Usage: s2_build.py <outdir> <variant>"""
import sys, csv, json, shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageChops
from psd_tools import PSDImage
out, variant = Path(sys.argv[1]), sys.argv[2]
if out.exists(): shutil.rmtree(out)
out.mkdir(parents=True)
W,H = (1024,1536) if variant=='small_canvas' else (3000,4000)
s = W/3000
K = 3 if variant=='empty_layer' else 2
# Static environment (Stage 0 truth)
bg = Image.new('RGBA',(W,H),(214,196,160,255)); d=ImageDraw.Draw(bg)
d.rectangle([0,int(2600*s),W,H],fill=(150,110,80,255)); d.rectangle([int(200*s),int(300*s),int(900*s),int(1200*s)],fill=(120,170,210,255))
# objects: id, name, layer, shape, bbox, color ; z_order = list order (bottom->top)
objs=[('OBJ-01','workbench',2,'rect',(400,2200,2000,2900),(110,70,40)),
      ('OBJ-02','geppetto',2,'ellipse',(1700,1200,2500,3300),(60,90,160)),
      ('OBJ-03','log',1,'rect',(700,1900,1500,2300),(160,120,70)),        # layer1 object sits ON TOP of layer2 bench
      ('OBJ-04','axe',1,'poly',(1500,1500,1900,2400),(180,180,190)),      # overlaps geppetto (layer2) and is above it
      ('OBJ-05','chair',2,'rect',(2300,2600,2900,3600),(130,80,50)),
      ('OBJ-06','cup',1,'ellipse',(900,1700,1150,1950),(230,230,230))]
master=bg.copy(); assets=[]
for z,(oid,name,layer,shape,bb,col) in enumerate(objs,1):
    bb=tuple(int(v*s) for v in bb)
    m=Image.new('L',(W,H),0); md=ImageDraw.Draw(m)
    if shape=='rect': md.rectangle(bb,fill=255)
    elif shape=='ellipse': md.ellipse(bb,fill=255)
    else: md.polygon([(bb[0],bb[3]),(bb[2],bb[1]),(bb[2],bb[1]+int(120*s)),(bb[0]+int(80*s),bb[3])],fill=255)
    layer_img=Image.new('RGBA',(W,H),col+(255,)); layer_img.putalpha(m)
    master.alpha_composite(layer_img)
    pad=8; l,t,r,b=m.getbbox(); l,t=max(0,l-pad),max(0,t-pad); r,b=min(W,r+pad),min(H,b+pad)
    crop=layer_img.crop((l,t,r,b))
    if variant=='shifted' and oid=='OBJ-04': l+=int(150*s)   # placement drift
    rel=f'Layer_{layer:02d}/{oid}_{name}.png'; (out/rel).parent.mkdir(exist_ok=True); crop.save(out/rel)
    assets.append(dict(object_id=oid,name=name,filename=rel,gameplay_layer=layer,x=l,y=t,width=crop.width,height=crop.height,scale=1,rotation=0,z_order=z,hidden_geometry='none',extraction_method='mask',transforms_baked=('Yes' if variant=='baked_yes' else 'true'),edge_exception='',notes=''))
if variant=='blank_layer': assets[2]['gameplay_layer']=''
master.convert('RGB').save(out/'MASTER_ARTWORK_APPROVED.png'); bg.convert('RGB').save(out/'STAGE_0_APPROVED.png')
if variant=='stage0_drift':   # Stage 0 adds a door outside every removed object
    s0=bg.copy(); ImageDraw.Draw(s0).rectangle([int(2550*s),int(200*s),int(2950*s),int(1100*s)],fill=(90,60,40,255)); s0.convert('RGB').save(out/'STAGE_0_APPROVED.png')
if variant=='stage0_shadow':  # a removed shadow outside the object alpha, declared in STAGE_0_MASK.png
    m0=master.copy(); ImageDraw.Draw(m0).rectangle([int(2300*s),int(3600*s),int(2900*s),int(3700*s)],fill=(40,30,20,255)); m0.convert('RGB').save(out/'MASTER_ARTWORK_APPROVED.png')
    mk=Image.new('L',(W,H),0); ImageDraw.Draw(mk).rectangle([int(2300*s),int(3600*s),int(2900*s),int(3700*s)],fill=255); mk.save(out/'STAGE_0_MASK.png')
recon=bg.copy()
for a in assets:
    recon.alpha_composite(Image.open(out/a['filename']).convert('RGBA'),(a['x'],a['y']))
recon.convert('RGB').save(out/'reconstruction.png')

json.dump(dict(project_id='TEST',puzzle_id='PZ-01',version='v01',canvas_width=W,canvas_height=H,object_count=len(objs),gameplay_layer_count=K,**({} if variant=='nosource' else dict(source_size='1086x1448',upscaler='Real-ESRGAN x4 (test)'))),open(out/'run.json','w'))
def wcsv(name,fields,rows):
    with open(out/name,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore'); w.writeheader(); w.writerows(rows)
wcsv('object_manifest.csv',list(assets[0].keys()),assets)
wcsv('object-plan.csv',['object_id','name','gameplay_layer','marker_x','marker_y','includes','excludes','static_context','occlusion_notes','reveal_notes'],[dict(a,marker_x=a['x'],marker_y=a['y']) for a in assets])
wcsv('layer_inventory.csv',['object_id','psd_layer_name','technical_group','gameplay_layer','z_order'],[dict(a,psd_layer_name=Path(a['filename']).stem,technical_group='scene') for a in assets])
# PSD: Layer 0 bottom, objects in z order, hidden master on top
psd=PSDImage.new('RGB',(W,H))
psd.create_pixel_layer(bg.convert('RGB'),name='Layer 0')
grp=psd.create_group(name='Objects')
for a in assets:
    from psd_tools.api.layers import PixelLayer
    PixelLayer.frompil(Image.open(out/a['filename']).convert('RGBA'),grp,name=Path(a['filename']).stem,top=a['y'],left=a['x'])
ref=psd.create_pixel_layer(master.convert('RGB'),name='MASTER_REFERENCE'); ref.visible=False
psd.save(out/'FINAL_ARTWORK_APPROVED.psd')
print('built',variant)
if variant=='missing_png': (out/assets[0]['filename']).unlink()
