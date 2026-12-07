import sys, random; import os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'skills', 'produce-puzzle-artwork', 'scripts'))
from psdlite import Layer, Group, write
from PIL import Image, ImageDraw
random.seed(1); W,H=3000,4000
bg=Image.linear_gradient('L').resize((W,H)).convert('RGBA'); bg=Image.merge('RGBA',(bg.getchannel(0),Image.new('L',(W,H),90),Image.new('L',(W,H),140),Image.new('L',(W,H),255)))
objs=[]
for i in range(1,9):
    w,h=random.randint(200,600),random.randint(200,600); im=Image.new('RGBA',(w,h),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.ellipse((0,0,w-1,h-1),fill=(random.randint(0,255),random.randint(0,255),random.randint(0,255),255)); d.rectangle((w//4,h//4,w//2,h//2),fill=(255,255,255,128))
    objs.append((str(i),im,random.randint(0,W-w),random.randint(0,H-h)))
master=bg.copy()
for n,im,x,y in objs: master.alpha_composite(im,(x,y))
# Skill 2 PSD
write('skill2.psd',(W,H),[Layer('Layer 0',bg,locked=True)]+[Layer(f'OBJ_{int(n):03d}',im,x,y) for n,im,x,y in objs]+[Layer('MASTER_REFERENCE',master,visible=False)])
# Skill 3 PSB: BG, GL (Layer_1..3), OBJ (Layer_1..3)
rounds={1:['1','2'],2:['3','4'],3:['5','6','7','8']}
def gl(im):
    a=im.getchannel('A').point(lambda v:255 if v>0 else 0); e=Image.new('RGBA',im.size,(255,255,255,0)); edge=a.filter(__import__('PIL.ImageFilter',fromlist=['x']).FIND_EDGES); e.putalpha(edge); return e
O={n:(im,x,y) for n,im,x,y in objs}
tree=[Layer('BG',bg),Group('GL',[Group(f'Layer_{k}',[Layer(f'GL_{n}',gl(O[n][0]),O[n][1],O[n][2]) for n in ns]) for k,ns in rounds.items()]),
      Group('OBJ',[Group(f'Layer_{k}',[Layer(n,O[n][0],O[n][1],O[n][2]) for n in ns]) for k,ns in rounds.items()])]
write('skill3.psd',(W,H),tree); write('skill3.psb',(W,H),tree)
master.convert('RGB').save('master.png')
