"""Post-process a Skill 2 test package. Usage: s2_post.py <dir> <round_stack|none> <approvals:yes|no> [halo]"""
import sys, json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageChops
d=Path(sys.argv[1]); cfg=json.loads((d/'run.json').read_text())
if sys.argv[2]!='none': cfg['round_stack']=sys.argv[2]
(d/'run.json').write_text(json.dumps(cfg))
if sys.argv[3]=='yes':
    (d/'approval-log.csv').write_text('checkpoint,artifact,version,status,reviewer,evidence,date,affected_outputs,supersedes_version,notes\n'+''.join(f'{g},x,v01,Approved,Art lead,chat,,,,\n' for g in ['master','object plan','objects','stage 0','psd']))
if len(sys.argv)>4:  # thin 2px edge halo around every object in the rebuilt image (anti-alias noise)
    rec=Image.open(d/'reconstruction.png').convert('RGB'); m=Image.open(d/'MASTER_ARTWORK_APPROVED.png').convert('RGB')
    edges=ImageChops.difference(m,Image.open(d/'STAGE_0_APPROVED.png').convert('RGB')).convert('L').point(lambda v:255 if v else 0)
    ring=ImageChops.subtract(edges.filter(ImageFilter.MaxFilter(5)),edges)
    rec.paste((255,0,255),mask=ring); rec.save(d/'reconstruction.png')
