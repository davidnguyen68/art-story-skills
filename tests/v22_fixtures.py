"""Fixtures for the v2.2 shared-script tests. Usage: v22_fixtures.py <what> <out> [args]
  donor <outdir>              small textured scene: master, true Stage 0, object mask, good/bad donors, object masks
  layers <skill2-run> <dir>   full-canvas RGBA layers from a Skill 2 run (soft edges), for assemble.py objects
  gl <skill3-psd> <dir>       guideline pieces (OBJ-0n_gl.png + .json) from a Skill 3 PSD and its id-mapping.csv
  plan <skill1-run> <json>    plan.json from a Skill 1 workbook without the derived fields
  ratio <png> <w> <h>         solid PNG of a given size"""
import sys, csv, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

what = sys.argv[1]
if what == 'donor':
    out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    W, H = 600, 800; rng = np.random.default_rng(7)
    base = rng.normal(0, 1, (H // 8, W // 8, 3))
    tex = np.asarray(Image.fromarray(((base - base.min()) / np.ptp(base) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), float)
    yy, xx = np.mgrid[0:H, 0:W]
    room = np.dstack([150 + 40 * np.sin(xx / 37), 120 + 30 * np.cos(yy / 53), 90 + 20 * np.sin((xx + yy) / 71)]) + (tex - 128) * 0.35
    stage0 = Image.fromarray(np.clip(room, 0, 255).astype(np.uint8))
    master = stage0.copy(); d = ImageDraw.Draw(master); mask = Image.new('L', (W, H), 0); md = ImageDraw.Draw(mask)
    for box, col in (((80, 420, 260, 700), (90, 50, 30)), ((330, 200, 470, 560), (40, 70, 140))):
        d.ellipse(box, fill=col); md.ellipse(box, fill=255)
    stage0.save(out / 'stage0_true.png'); master.save(out / 'master.png'); mask.save(out / 'mask.png')
    def edit(src, s, dx, dy, bright, name):
        cx, cy = W / 2, H / 2
        t = src.transform((W, H), Image.AFFINE, (1 / s, 0, cx - (cx + dx) / s, 0, 1 / s, cy - (cy + dy) / s), resample=Image.BICUBIC)
        ImageEnhance.Brightness(t).enhance(bright).resize((362, 483), Image.LANCZOS).save(out / name)
    edit(stage0, 1.01, 5, -4, 1.07, 'donor_good.png')
    stage0.transpose(Image.FLIP_LEFT_RIGHT).rotate(9).resize((362, 483)).save(out / 'donor_bad.png')
    # object mode: the blue object, its bottom third "hidden"; donor = master edit that shows it whole
    a = np.zeros((H, W), bool); Y, X = np.ogrid[:H, :W]; a[((X - 400) / 70.0) ** 2 + ((Y - 380) / 180.0) ** 2 <= 1] = True
    vis = a.copy(); vis[500:] = False; add = a & ~vis
    Image.fromarray((vis * 255).astype(np.uint8)).save(out / 'obj_visible.png'); Image.fromarray((add * 255).astype(np.uint8)).save(out / 'obj_add.png')
    edit(master, 0.995, -3, 2, 0.94, 'donor_obj.png')
elif what == 'layers':
    run, out = Path(sys.argv[2]), Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
    cfg = json.load(open(run / 'run.json')); W, H = cfg['canvas_width'], cfg['canvas_height']
    s0 = Image.open(run / 'STAGE_0_APPROVED.png').convert('RGBA')
    for r in sorted(csv.DictReader(open(run / 'object_manifest.csv')), key=lambda r: int(r['z_order'])):
        im = Image.open(run / r['filename']).convert('RGBA'); im.putalpha(im.getchannel('A').filter(ImageFilter.GaussianBlur(1.2)))
        full = Image.new('RGBA', (W, H), (0, 0, 0, 0)); full.paste(im, (int(r['x']), int(r['y']))); full.save(out / f"{r['object_id']}_{r['name']}.png")
        s0.alpha_composite(full)
    s0.convert('RGB').save(run / 'MASTER_ARTWORK_APPROVED.png')   # master = Stage 0 + the soft-edged objects
elif what == 'gl':
    psd, out = Path(sys.argv[2]), Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, sys.argv[4]); import psdlite
    mp = {r['guideline_layer_name']: r['object_id'] for r in csv.DictReader(open(psd.parent / 'id-mapping.csv'))}
    for l in psdlite.read(psd).descendants():
        if not l.is_group() and l.name in mp:
            l.image.save(out / f'{mp[l.name]}_gl.png'); json.dump({'x': l.left, 'y': l.top}, open(out / f'{mp[l.name]}_gl.json', 'w'))
elif what == 'plan':
    import openpyxl
    wb = openpyxl.load_workbook(Path(sys.argv[2]) / 'Book Plan.xlsx')
    def tab(name, drop):
        ws = wb[name]; h = [c.value for c in ws[5]]; rows = []
        for row in ws.iter_rows(min_row=6, values_only=True):
            if not row[0]: continue
            rows.append({k: v for k, v in zip(h, row) if k and v not in (None, '') and k not in drop and not (isinstance(v, str) and v.startswith('='))})
        return rows
    keep = ('Puzzle ID', 'Character IDs', 'Character Reference Filenames', 'Expression / Face-angle IDs', 'Sheet / Panel Mapping')
    plan = {'overview': {'Run ID': 'TEST-1', 'Book title': 'Test book', 'Background ratio': '3:4'},
            'puzzles': tab('Puzzle Plan', ()), 'characters': tab('Character Plan', ('Expression Count', 'Face-angle Count')),
            'settings': tab('Setting Plan', ('Reference Filename', 'Width px', 'Height px')),
            'handoff': [{k: v for k, v in d.items() if k in keep} for d in tab('Handoff Map', ())]}
    json.dump(plan, open(sys.argv[3], 'w'), indent=1, default=str)
elif what == 'ratio':
    Image.new('RGB', (int(sys.argv[3]), int(sys.argv[4])), (120, 90, 60)).save(sys.argv[2])
