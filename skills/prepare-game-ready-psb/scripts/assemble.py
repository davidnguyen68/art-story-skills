#!/usr/bin/env python3
"""File writer and checker: build the tables and the layered files from the real cut-out files, so the
numbers in the tables always match the pixels.

Skill 2
  python scripts/assemble.py objects <run> --from work/objects [--z-order OBJ-03,OBJ-01,...]
        One PNG per object in --from, named OBJ-01_slug.png: either a full-canvas RGBA layer, or a cut-out
        with OBJ-01_slug.json next to it ({"x": -62, "y": 1900}, its top-left on the canvas).
        Writes Layer_0k/OBJ-0n_slug.png (cropped to the visible pixels), object_manifest.csv and
        layer_inventory.csv, then runs validate-package.py --stage objects.
        gameplay_layer comes from object-plan.csv. z_order (bottom to top) comes from --z-order, else from a
        z_order column in object-plan.csv. If a donor_patch.py report (<png>.json with "mode": "object") sits
        next to a PNG, hidden_geometry is set to completed with a note naming the donor.
  python scripts/assemble.py psd <run>
        Builds reconstruction.png (Stage 0 + objects in z order) and FINAL_ARTWORK_APPROVED.psd
        (Layer 0 = Stage 0, object layers, hidden MASTER_REFERENCE on top), reopens it, and runs
        validate-package.py --stage psd.

Skill 3
  python scripts/assemble.py game <skill3-run> --skill2 <skill2-run> --guidelines <folder> [--out NAME.psd|.psb]
        [--gl-position below_obj|above_obj] [--color FFFFFF]
        Guideline images in --guidelines are named like the object (OBJ-01_*.png, full canvas or cut-out + .json).
        Writes id-mapping.csv and the game file: BG; GL/Layer_k/GL_n; OBJ/Layer_k/n (global numbers 1..N in
        object-ID order), round order from Skill 2 run.json round_stack (DEFAULT 1_bottom, unconfirmed).
        A .psb is a real PSB (version 2). Then writes psb-layer-inventory.csv from the REOPENED file and runs
        validate-guidelines.py (--stage full for .psd, --stage psb for .psb).

Any file
  python scripts/assemble.py verify <file.psd|.psb> [--against reconstruction.png]
        Opens the file with every reader available here (psdlite always; psd-tools if installed) and checks that
        they agree on canvas, layer tree, layer pixels and composite.

Exit 0 = written and checked, 1 = a check failed, 2 = bad input."""
import sys, csv, json, re, argparse, subprocess
from pathlib import Path
from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import psdlite

MANIFEST_COLS = ['object_id', 'name', 'filename', 'gameplay_layer', 'x', 'y', 'width', 'height', 'scale', 'rotation', 'z_order',
                 'hidden_geometry', 'extraction_method', 'transforms_baked', 'edge_exception', 'notes']
INVENTORY_COLS = ['object_id', 'psd_layer_name', 'technical_group', 'gameplay_layer', 'z_order']
MAPPING_COLS = ['object_id', 'source_layer_name', 'object_layer_name', 'guideline_layer_name', 'gameplay_layer', 'object_group_path',
                'guideline_group_path', 'z_order', 'notes']
ID_RE = re.compile(r'^(OBJ-\d+)_(.+)\.png$', re.I)

def rows(p):
    with open(p, newline='', encoding='utf-8') as f: return list(csv.DictReader(f))

def wcsv(p, cols, data):
    with open(p, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore'); w.writeheader()
        for r in data: w.writerow({c: r.get(c, '') for c in cols})

def canvas(run):
    cfg = json.loads((run / 'run.json').read_text()) if (run / 'run.json').is_file() else {}
    W, H = int(cfg.get('canvas_width', 3000)), int(cfg.get('canvas_height', 4000))
    return cfg, W, H

def load_piece(p, W, H):
    """Return (rgba, x, y): a cut-out and its top-left on the canvas."""
    im = Image.open(p).convert('RGBA')
    side = p.with_suffix('.json')
    off = None
    if side.is_file():
        try:
            j = json.loads(side.read_text())
            if 'x' in j and 'y' in j: off = (int(j['x']), int(j['y']))
        except Exception: off = None
    if off is None:
        if im.size != (W, H): raise SystemExit(f'{p.name}: {im.size[0]}x{im.size[1]} is not the {W}x{H} canvas and has no {side.name} with its x and y')
        off = (0, 0)
    bb = im.getchannel('A').getbbox()
    if not bb: raise SystemExit(f'{p.name}: no visible pixels')
    return im.crop(bb), off[0] + bb[0], off[1] + bb[1]

def donor_report(p):
    for cand in (Path(str(p) + '.json'), p.with_suffix('.donor.json')):
        if cand.is_file():
            try:
                j = json.loads(cand.read_text())
                if j.get('mode') == 'object': return j
            except Exception: pass
    return None

def run_validator(argv):
    p = subprocess.run([sys.executable] + argv, capture_output=True, text=True)
    out = (p.stdout + p.stderr).strip()
    print(out); return p.returncode

# ------------------------------------------------------------------ Skill 2: objects
def cmd_objects(a):
    run = a.run; cfg, W, H = canvas(run)
    plan_p = run / 'object-plan.csv'
    if not plan_p.is_file(): print('object-plan.csv is missing: the approved object plan gives each object its gameplay layer'); return 2
    plan = {r['object_id'].strip(): r for r in rows(plan_p)}
    src = Path(a.src) if Path(a.src).is_absolute() else run / a.src
    pieces = {}
    for p in sorted(src.glob('*.png')):
        m = ID_RE.match(p.name)
        if not m: continue
        oid = m.group(1).upper()
        if oid in pieces: print(f'two files for {oid}: {pieces[oid][0].name} and {p.name}'); return 2
        pieces[oid] = (p, m.group(2))
    missing = sorted(set(plan) - set(pieces)); extra = sorted(set(pieces) - set(plan))
    if missing or extra:
        print('The object files do not match the approved object plan.' + (f' Missing: {", ".join(missing)}.' if missing else '') + (f' Not in the plan: {", ".join(extra)}.' if extra else '')); return 1
    N = int(cfg.get('object_count', len(plan)))
    if N != len(plan): print(f'run.json object_count {N} but object-plan.csv has {len(plan)} objects'); return 1
    if a.z_order: z = [s.strip().upper() for s in a.z_order.split(',') if s.strip()]
    elif all(str(r.get('z_order', '')).strip() for r in plan.values()): z = sorted(plan, key=lambda k: float(plan[k]['z_order']))
    else: print('Give the stacking order: --z-order OBJ-..,OBJ-.. (bottom to top), or a z_order column in object-plan.csv'); return 2
    if sorted(z) != sorted(plan): print(f'--z-order must list each of the {len(plan)} objects once'); return 2
    edge = dict(e.split('=', 1) for e in (a.edge_exception or []))
    manifest, inventory = [], []
    for zi, oid in enumerate(z, 1):
        p, slug = pieces[oid]; r = plan[oid]
        try: k = int(str(r['gameplay_layer']).strip())
        except Exception: print(f'{oid}: gameplay_layer {r.get("gameplay_layer")!r} in object-plan.csv is not a number'); return 1
        img, x, y = load_piece(p, W, H)
        rel = f'Layer_{k:02d}/{oid}_{slug}.png'
        (run / rel).parent.mkdir(exist_ok=True); img.save(run / rel)
        off = x < 0 or y < 0 or x + img.width > W or y + img.height > H
        rep = donor_report(p)
        hg = str(r.get('hidden_geometry', '')).strip().lower() or ('completed' if rep else 'none')
        note = str(r.get('notes', '')).strip()
        if rep and not note:
            note = (f'hidden parts drawn from donor {Path(rep["donor"]).name} and joined to master pixels with donor_patch.py '
                    f'(match {rep["registration"]["match"]}, seam {rep["seam_ratio"]}, {"passed" if rep["passed"] else "FAILED"})')
        if off and oid not in edge: print(f'WARNING {oid}: visible pixels go past the canvas edge ({x},{y} {img.width}x{img.height}). '
                                          f'If the object plan approved this placement, rerun with --edge-exception "{oid}=reason"')
        manifest.append(dict(object_id=oid, name=slug, filename=rel, gameplay_layer=k, x=x, y=y, width=img.width, height=img.height,
                             scale=1, rotation=0, z_order=zi, hidden_geometry=hg, extraction_method=r.get('extraction_method', '') or 'mask',
                             transforms_baked='true', edge_exception=edge.get(oid, ''), notes=note))
        inventory.append(dict(object_id=oid, psd_layer_name=f'{oid}_{slug}', technical_group=(r.get('technical_group') or 'Objects').strip(),
                              gameplay_layer=k, z_order=zi))
    keep = {(run / m['filename']).resolve() for m in manifest}
    stale = [p for p in run.glob('Layer_*/*.png') if p.resolve() not in keep]
    for p in stale: print(f'WARNING: {p.relative_to(run)} is not one of the objects; move it out of the Layer folders')
    wcsv(run / 'object_manifest.csv', MANIFEST_COLS, manifest)
    wcsv(run / 'layer_inventory.csv', INVENTORY_COLS, inventory)
    print(f'Wrote {len(manifest)} object PNGs, object_manifest.csv and layer_inventory.csv from the files.')
    return run_validator([str(HERE / 'validate-package.py'), str(run), '--stage', 'objects'])

# ------------------------------------------------------------------ Skill 2: psd
def placed(run, manifest):
    out = []
    for r in sorted(manifest, key=lambda r: int(r['z_order'])):
        out.append((r, Image.open(run / r['filename']).convert('RGBA'), int(r['x']), int(r['y'])))
    return out

def flatten(base, items, W, H):
    canv = base.convert('RGBA').copy()
    for _, img, x, y in items:
        layer = Image.new('RGBA', (W, H), (0, 0, 0, 0)); layer.paste(img, (x, y)); canv.alpha_composite(layer)
    return canv.convert('RGB')

def cmd_psd(a):
    run = a.run; cfg, W, H = canvas(run)
    for f in ('MASTER_ARTWORK_APPROVED.png', 'STAGE_0_APPROVED.png', 'object_manifest.csv'):
        if not (run / f).is_file(): print(f'missing {f}'); return 2
    man = rows(run / 'object_manifest.csv')
    inv = {r['object_id']: r for r in rows(run / 'layer_inventory.csv')} if (run / 'layer_inventory.csv').is_file() else {}
    stage0 = Image.open(run / 'STAGE_0_APPROVED.png').convert('RGBA'); master = Image.open(run / 'MASTER_ARTWORK_APPROVED.png').convert('RGBA')
    if stage0.size != (W, H) or master.size != (W, H): print('Stage 0 or master is not the run canvas'); return 1
    items = placed(run, man)
    recon = flatten(stage0, items, W, H); recon.save(run / 'reconstruction.png')
    # contiguous runs of the same technical group become one PSD group, so the z order is kept exactly
    tree = [psdlite.Layer('Layer 0', stage0)]
    cur, curname, used = [], None, {}
    def close():
        if cur:
            n = used.get(curname, 0) + 1; used[curname] = n
            tree.append(psdlite.Group(curname if n == 1 else f'{curname} ({n})', list(cur)))
    for r, img, x, y in items:
        g = (inv.get(r['object_id'], {}).get('technical_group') or 'Objects').strip()
        if g != curname: close(); cur, curname = [], g
        cur.append(psdlite.Layer(Path(r['filename']).stem, img, left=x, top=y))
    close()
    tree.append(psdlite.Layer('MASTER_REFERENCE', master, visible=False))
    out = run / 'FINAL_ARTWORK_APPROVED.psd'
    psdlite.write(out, (W, H), tree)
    print(f'Wrote reconstruction.png and {out.name} ({len(items)} object layers in {len(tree) - 2} group(s)).')
    bad = verify_file(out, run / 'reconstruction.png')
    v = run_validator([str(HERE / 'validate-package.py'), str(run), '--stage', 'psd'])
    return 1 if (bad or v) else 0

# ------------------------------------------------------------------ Skill 3: game
def cmd_game(a):
    run, s2 = a.run, a.skill2
    run.mkdir(parents=True, exist_ok=True)
    cfg, W, H = canvas(s2)
    man = sorted(rows(s2 / 'object_manifest.csv'), key=lambda r: int(re.sub(r'\D', '', r['object_id']) or 0))
    stack = cfg.get('round_stack') or '1_bottom'
    if not cfg.get('round_stack'): print('NOTE: round_stack not set in the Skill 2 run.json: using DEFAULT 1_bottom (unconfirmed)')
    if stack not in ('1_bottom', '1_top'): print(f'round_stack {stack!r} must be 1_bottom or 1_top'); return 2
    gdir = Path(a.guidelines)
    gl = {}
    for p in sorted(gdir.glob('*.png')):
        m = ID_RE.match(p.name)
        if m: gl[m.group(1).upper()] = p
    ids = [r['object_id'].upper() for r in man]
    missing = [i for i in ids if i not in gl]; extra = [i for i in gl if i not in ids]
    if missing or extra:
        print('Guideline files do not match the objects.' + (f' Missing: {", ".join(missing)}.' if missing else '') + (f' Unknown: {", ".join(extra)}.' if extra else '')); return 1
    bg = Image.open(s2 / 'STAGE_0_APPROVED.png').convert('RGBA')
    K = int(cfg.get('gameplay_layer_count', max(int(r['gameplay_layer']) for r in man)))
    order = list(range(1, K + 1)) if stack == '1_bottom' else list(range(K, 0, -1))
    mapping, objg, glg = [], {k: [] for k in order}, {k: [] for k in order}
    # inside a round, keep the Skill 2 z order (bottom to top)
    for n, r in enumerate(man, 1):
        k = int(r['gameplay_layer'])
        mapping.append(dict(object_id=r['object_id'], source_layer_name=Path(r['filename']).stem, object_layer_name=str(n), guideline_layer_name=f'GL_{n}',
                            gameplay_layer=k, object_group_path=f'OBJ/Layer_{k}/{n}', guideline_group_path=f'GL/Layer_{k}/GL_{n}', z_order=r['z_order'], notes=''))
    for r, m in sorted(zip(man, mapping), key=lambda t: int(t[0]['z_order'])):
        k = int(r['gameplay_layer']); n = m['object_layer_name']
        objg[k].append(psdlite.Layer(n, Image.open(s2 / r['filename']).convert('RGBA'), left=int(r['x']), top=int(r['y'])))
        gimg, gx, gy = load_piece(gl[r['object_id'].upper()], W, H)
        glg[k].append(psdlite.Layer(f'GL_{n}', gimg, left=gx, top=gy))
    GL = psdlite.Group('GL', [psdlite.Group(f'Layer_{k}', glg[k]) for k in order])
    OBJ = psdlite.Group('OBJ', [psdlite.Group(f'Layer_{k}', objg[k]) for k in order])
    tree = [psdlite.Layer('BG', bg)] + ([GL, OBJ] if a.gl_position == 'below_obj' else [OBJ, GL])
    out = run / (a.out or 'PSD_WITH_GUIDELINES_REVIEW_v01.psd')
    psdlite.write(out, (W, H), tree)
    mp = run / 'id-mapping.csv'; wcsv(mp, MAPPING_COLS, mapping)
    print(f'Wrote {out.name} ({"PSB, version 2" if out.suffix.lower() == ".psb" else "PSD"}) and id-mapping.csv: {len(mapping)} objects, round order {stack}, gl_position {a.gl_position}.')
    # inventory from the REOPENED file
    doc = psdlite.read(out); inv = []
    for top in doc:
        if top.is_group() and top.name in ('OBJ', 'GL'):
            for grp in top:
                for l in grp:
                    inv.append(dict(group=f'{top.name}/{grp.name}', layer=l.name, left=l.left, top=l.top, width=l.image.width if l.image else 0, height=l.image.height if l.image else 0))
    wcsv(run / ('psb-layer-inventory.csv' if out.suffix.lower() == '.psb' else 'layer-inventory-reopened.csv'), ['group', 'layer', 'left', 'top', 'width', 'height'], inv)
    bad = verify_file(out, None)
    stage = 'psb' if out.suffix.lower() == '.psb' else 'full'
    v = run_validator([str(HERE / 'validate-guidelines.py'), str(out), str(s2), str(mp), '--stage', stage, '--gl-position', a.gl_position, '--color', a.color])
    return 1 if (bad or v) else 0

# ------------------------------------------------------------------ verify
def tree_of(doc, reader):
    out = []
    def walk(items, path):
        for l in items:
            name = f'{path}/{l.name}' if path else l.name
            if l.is_group(): out.append((name, 'group', bool(l.visible), None)); walk(list(l), name)
            else:
                img = l.topil() if hasattr(l, 'topil') else None
                if img is not None and img.mode != 'RGBA': img = img.convert('RGBA')
                out.append((name, 'pixel', bool(l.visible), (l.left, l.top, img) if img is not None else None))
    walk(list(doc), '')
    return out

def verify_file(path, against=None):
    path = Path(path)
    head = open(path, 'rb').read(6)
    problems = []
    if head[:4] != b'8BPS': print(f'{path.name}: not a Photoshop file'); return 1
    ver = int.from_bytes(head[4:6], 'big')
    if path.suffix.lower() == '.psb' and ver != 2: problems.append(f'{path.name} is named .psb but its header says version {ver} (a PSD)')
    if path.suffix.lower() == '.psd' and ver != 1: problems.append(f'{path.name} is named .psd but its header says version {ver}')
    docs = [('psdlite', psdlite.read(path))]
    try:
        from psd_tools import PSDImage
        docs.append(('psd-tools', PSDImage.open(path)))
    except ImportError: pass
    except Exception as e: problems.append(f'psd-tools could not open it: {e}')
    trees = {n: tree_of(d, n) for n, d in docs}
    ref_name, ref = docs[0][0], trees[docs[0][0]]
    for n, t in trees.items():
        if n == ref_name: continue
        if [(a[0], a[1], a[2]) for a in t] != [(a[0], a[1], a[2]) for a in ref]: problems.append(f'{n} and {ref_name} read different layer trees'); continue
        for (name, kind, _, pa), (_, _, _, pb) in zip(ref, t):
            if kind != 'pixel' or pa is None or pb is None: continue
            if (pa[0], pa[1]) != (pb[0], pb[1]) or pa[2].size != pb[2].size or ImageChops.difference(pa[2], pb[2]).getbbox():
                problems.append(f'{n} and {ref_name} disagree on the pixels or position of layer {name}')
    comps = {}
    for n, d in docs:
        if n == 'psdlite': comps[n] = psdlite.composite(d)
        else:
            # hide the same layers psdlite hides and composite the visible ones
            comps[n] = d.composite(force=True).convert('RGB')
    if against is not None and Path(against).is_file():
        ref_img = Image.open(against).convert('RGB')
        for n, c in comps.items():
            dd = ImageChops.difference(c, ref_img).convert('L').point(lambda v: 255 if v > 24 else 0)
            changed = dd.histogram()[255]
            if changed > 0.0005 * c.size[0] * c.size[1]: problems.append(f'{n}: composite differs from {Path(against).name} in {changed} pixels')
    readers = ', '.join(n for n, _ in docs)
    print(f'verify {path.name}: {"PSB" if ver == 2 else "PSD"} {docs[0][1].size[0]}x{docs[0][1].size[1]}, {sum(1 for x in ref if x[1] == "pixel")} pixel layers, '
          f'{sum(1 for x in ref if x[1] == "group")} groups; readers: {readers}')
    for p in problems: print('  PROBLEM:', p)
    if not problems: print('  all readers agree' + (f'; composite matches {Path(against).name}' if against else ''))
    if len(docs) == 1: print('  (only psdlite is available here; the Art Team still opens the file in Photoshop)')
    return 1 if problems else 0

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    o = sub.add_parser('objects'); o.add_argument('run', type=Path); o.add_argument('--from', dest='src', required=True)
    o.add_argument('--z-order'); o.add_argument('--edge-exception', action='append', help='OBJ-01="reason" for an approved off-canvas placement')
    p = sub.add_parser('psd'); p.add_argument('run', type=Path)
    g = sub.add_parser('game'); g.add_argument('run', type=Path); g.add_argument('--skill2', type=Path, required=True); g.add_argument('--guidelines', required=True)
    g.add_argument('--out'); g.add_argument('--gl-position', default='below_obj', choices=['below_obj', 'above_obj']); g.add_argument('--color', default='FFFFFF')
    v = sub.add_parser('verify'); v.add_argument('file', type=Path); v.add_argument('--against')
    a = ap.parse_args()
    if a.cmd == 'verify': return verify_file(a.file, a.against)
    return {'objects': cmd_objects, 'psd': cmd_psd, 'game': cmd_game}[a.cmd](a)

if __name__ == '__main__': raise SystemExit(main())
