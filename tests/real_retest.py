"""Run the v2.2 scripts on the real files from the ChatGPT v2.1 retest (not in the repo: 150 MB + 120 MB).
Usage: python3 tests/real_retest.py <Skill 2 FINAL_ARTWORK_APPROVED.psd> <Skill 3 P001_PILOT_v01.psb> <work dir>
Prints one line per case, like run_tests.sh."""
import sys, json, csv, subprocess
from pathlib import Path
R = Path(__file__).resolve().parent.parent
S2, S3 = R / 'skills/produce-puzzle-artwork/scripts', R / 'skills/prepare-game-ready-psb/scripts'
sys.path.insert(0, str(S2)); import psdlite
from PIL import Image, ImageChops, ImageEnhance
psd_in, psb_in, w = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
run = w / 'run'; (run / 'work/objects').mkdir(parents=True, exist_ok=True); (w / 'gl').mkdir(exist_ok=True)
def res(label, exp, got): print(f'REAL {label:<46} expect={exp:<4} got={got:<4} {"OK" if exp == got else "MISMATCH"}')
def sh(*a): return subprocess.run([sys.executable] + [str(x) for x in a], capture_output=True, text=True)
d = psdlite.read(psd_in); W, H = d.size
d[-1].image.convert('RGB').save(run / 'MASTER_ARTWORK_APPROVED.png'); d[0].image.convert('RGB').save(run / 'STAGE_0_APPROVED.png')
b = psdlite.read(psb_in)
owner = {}
for grp in [l for l in b if l.name == 'OBJ'][0]:
    for l in grp: owner[int(l.name)] = int(grp.name.split('_')[1])
plan, z = [], []
for g in [l for l in d if l.is_group()]:
    for l in g:
        oid, slug = l.name.split('_', 1); n = int(oid.split('-')[1])
        l.image.save(run / f'work/objects/{l.name}.png'); json.dump({'x': l.left, 'y': l.top}, open(run / f'work/objects/{l.name}.json', 'w'))
        plan.append(dict(object_id=oid, name=slug, gameplay_layer=owner[n], technical_group=g.name)); z.append(oid)
with open(run / 'object-plan.csv', 'w', newline='') as f:
    wr = csv.DictWriter(f, fieldnames=list(plan[0])); wr.writeheader(); wr.writerows(plan)
json.dump(dict(project_id='P001', puzzle_id='P001', version='v01', canvas_width=W, canvas_height=H, object_count=len(plan),
               gameplay_layer_count=len(set(owner.values())), round_stack='1_bottom', source_size='1086x1448', upscaler='as recorded in the retest'),
          open(run / 'run.json', 'w'), indent=1)
for grp in [l for l in b if l.name == 'GL'][0]:
    for l in grp:
        n = int(l.name[3:]); l.image.save(w / f'gl/OBJ-{n:02d}_gl.png'); json.dump({'x': l.left, 'y': l.top}, open(w / f'gl/OBJ-{n:02d}_gl.json', 'w'))
edges = [a for o in ('OBJ-01', 'OBJ-02') for a in ('--edge-exception', f'{o}=off-canvas placement in the retest')]
p = sh(S2 / 'assemble.py', 'objects', run, '--from', 'work/objects', '--z-order', ','.join(z), *edges)
res('objects tables built from the real cut-outs', 'pass', 'pass' if p.returncode == 0 else 'fail')
p = sh(S2 / 'assemble.py', 'psd', run)
a2 = psdlite.read(run / 'FINAL_ARTWORK_APPROVED.psd')
fa = {l.name: l for l in a2.descendants() if not l.is_group()}; fb = {l.name: l for l in d.descendants() if not l.is_group()}
same = set(fa) == set(fb) and not [n for n in fa if (fa[n].left, fa[n].top) != (fb[n].left, fb[n].top) or ImageChops.difference(fa[n].image.convert('RGBA'), fb[n].image.convert('RGBA')).getbbox()]
res('rebuilt PSD = retest PSD, layer for layer', 'pass', 'pass' if same else 'fail')
res('psd validator: 175-tile drift found', 'pass', 'pass' if 'Rebuilt image differs from master: 175 changed' in p.stdout else 'fail')
res('psd validator: Stage 0 outside-mask change found', 'pass', 'pass' if 'Stage 0 differs from master outside' in p.stdout else 'fail')
p = sh(S2 / 'gate.py', 'check', run, '--gate', 'psd', '--version', 'v01', '--mark', '1=pass', '--mark', '2=pass')
res('psd checkpoint offered for approval', 'fail', 'pass' if p.returncode == 0 else 'fail')
p = sh(S2 / 'gate.py', 'log', run, '--gate', 'psd', '--version', 'v01', '--status', 'Approved-pilot', '--reviewer', 'T', '--evidence', 'standing test approval')
res('psd logged as Approved-pilot anyway', 'fail', 'pass' if p.returncode == 0 else 'fail')
p = sh(S3 / 'assemble.py', 'game', w / 's3', '--skill2', run, '--guidelines', w / 'gl', '--out', 'P001_PILOT_v02.psb')
res('game PSB from the pieces, psb validator', 'pass', 'pass' if p.returncode == 0 else 'fail')
def flat(doc):
    out = []
    def walk(it, pth):
        for l in it:
            n = pth + '/' + l.name; out.append((n, None if l.is_group() else l))
            if l.is_group(): walk(l, n)
    walk(doc, ''); return out
x, y = flat(psdlite.read(w / 's3/P001_PILOT_v02.psb')), flat(b)
same = [n for n, _ in x] == [n for n, _ in y] and not [n for (n, la), (_, lb) in zip(x, y) if la and ((la.left, la.top) != (lb.left, lb.top) or ImageChops.difference(la.image.convert('RGBA'), lb.image.convert('RGBA')).getbbox())]
res('rebuilt PSB = retest PSB, layer for layer', 'pass', 'pass' if same else 'fail')
# donor: an edit of the true empty room, moved 9,-6 px, scaled 1.2%, 6% brighter, at ChatGPT size
mask = Image.new('L', (W, H), 0)
for l in a2.descendants():
    if not l.is_group() and l.name.startswith('OBJ-'): mask.paste(255, (l.left, l.top), l.image.getchannel('A').point(lambda v: 255 if v > 0 else 0))
mask.save(w / 'objmask.png')
s0 = Image.open(run / 'STAGE_0_APPROVED.png'); cx, cy, sc, dx, dy = W / 2, H / 2, 1.012, 9, -6
t = s0.transform((W, H), Image.AFFINE, (1 / sc, 0, cx - (cx + dx) / sc, 0, 1 / sc, cy - (cy + dy) / sc), resample=Image.BICUBIC)
ImageEnhance.Brightness(t).enhance(1.06).resize((1086, 1448), Image.LANCZOS).save(w / 'donor.png')
p = sh(S2 / 'donor_patch.py', 'stage0', '--master', run / 'MASTER_ARTWORK_APPROVED.png', '--donor', w / 'donor.png', '--mask', w / 'objmask.png', '--out', w / 'stage0_joined.png')
rep = json.loads(Path(str(w / 'stage0_joined.png') + '.json').read_text())
res('donor Stage 0 on the real master', 'pass', 'pass' if p.returncode == 0 and rep['pixels_changed_outside_allowed'] == 0 else 'fail')
print('     ', rep['notes'][-1], '| join residual', rep['join_residual'], '| seam', rep['seam_ratio'])
