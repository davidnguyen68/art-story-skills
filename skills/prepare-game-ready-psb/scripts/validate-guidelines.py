#!/usr/bin/env python3
"""Skill 3 validator.
  python scripts/validate-guidelines.py <file.psd|.psb> <skill2_run_folder> <id-mapping.csv> --stage sample|full|psb
      [--color FFFFFF] [--margin 20] [--gl-position below_obj|above_obj]
sample: checks the guidelines present (colour, edge margin, same-layer collisions).
full:   also BG/GL/OBJ structure and order, 1..N / GL_1..GL_N pairing, ownership, unchanged artwork.
psb:    full + genuine PSB header (version 2) + no extra top-level layers.
Round order comes from round_stack in the Skill 2 run.json (DEFAULT 1_bottom, unconfirmed).
Guideline usefulness, smoothness, Art Team approval and Unity import stay human checks."""
import sys, argparse, csv, json
from pathlib import Path
from PIL import Image, ImageChops, ImageFilter, ImageStat

DEFAULT_ROUND_STACK = '1_bottom'   # DEFAULT, unconfirmed: confirm with the Unity importer owner
DEFAULT_GL_POSITION = 'below_obj'  # DEFAULT, unconfirmed: GL group under OBJ so a placed object covers its hint

def tiles_changed(a, b, W, H):
    diff = ImageChops.difference(a, b).convert('L').point(lambda v: 255 if v > 24 else 0)
    tile = max(8, W // 60); n = 0
    for ty in range(0, H, tile):
        for tx in range(0, W, tile):
            c = diff.crop((tx, ty, min(W, tx + tile), min(H, ty + tile)))
            if sum(c.histogram()[255:]) > 0.25 * c.width * c.height: n += 1
    return n, tile

def validate(path, s2, mapping, color, margin, stage, gl_position):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from psdlite import open_any
    errors, notes = [], []
    psb = stage == 'psb'
    raw = path.read_bytes()[:6]
    if raw[:4] != b'8BPS': return ['Not a Photoshop file'], notes
    ver = int.from_bytes(raw[4:6], 'big')
    if psb and ver != 2: errors.append(f'Header version {ver}: a PSB must be version 2 (renamed PSD?)')
    psd, reader = open_any(path); W, H = psd.size; notes.append(f'File read with {reader}')
    run = json.loads((s2 / 'run.json').read_text()); N, K = run['object_count'], run['gameplay_layer_count']
    if (W, H) != (run['canvas_width'], run['canvas_height']): errors.append(f'Canvas {W}x{H} differs from Skill 2 {run["canvas_width"]}x{run["canvas_height"]}')
    top = list(psd)
    names = [l.name for l in top]
    stack = run.get('round_stack')
    if stack is None: stack = DEFAULT_ROUND_STACK; notes.append(f'round_stack not set in Skill 2 run.json: using DEFAULT {stack} (unconfirmed)')
    if not top or top[0].name != 'BG' or top[0].is_group(): errors.append(f'Bottom layer must be a pixel layer named BG (found {names[:1]})')
    elif top[0].bbox != (0, 0, W, H): errors.append('BG must cover the full canvas')
    groups = {l.name: l for l in top if l.is_group()}
    for g in ('OBJ', 'GL'):
        if g not in groups: errors.append(f'Missing top-level group {g}')
    extra = [n for n in names if n not in ('BG', 'OBJ', 'GL')]
    if extra and psb: errors.append(f'Game file has extra top-level layers {extra} (reference/review layers must be excluded)')
    if errors: return errors, notes
    if stage != 'sample':
        want = ['BG', 'GL', 'OBJ'] if gl_position == 'below_obj' else ['BG', 'OBJ', 'GL']
        if [n for n in names if n in ('BG', 'GL', 'OBJ')] != want: errors.append(f'Top-level order bottom to top must be {want} (gl_position={gl_position}); found {names}')
    for g in ('OBJ', 'GL'):
        ks = [int(l.name.split('_')[1]) for l in groups[g] if l.is_group() and l.name.startswith('Layer_') and l.name.split('_')[1].isdigit()]
        if ks != sorted(ks, reverse=(stack == '1_top')): errors.append(f'{g}: Layer_k groups must run {"Layer_1 at the bottom" if stack == "1_bottom" else "Layer_1 at the top"} (round_stack={stack}); found bottom-to-top {ks}')
    def collect(g, prefix):
        out = {}
        for lk in groups[g]:
            if not lk.is_group() or not lk.name.startswith('Layer_'): errors.append(f'{g}: unexpected child {lk.name}'); continue
            k = int(lk.name.split('_')[1])
            if not 1 <= k <= K: errors.append(f'{g}/{lk.name}: round outside 1..{K}')
            for l in lk:
                if l.name in out: errors.append(f'{g}: duplicate layer {l.name}')
                out[l.name] = (k, l)
        return out
    obj, gl = collect('OBJ', ''), collect('GL', 'GL_')
    want_obj = {str(i) for i in range(1, N + 1)}; want_gl = {f'GL_{i}' for i in range(1, N + 1)}
    if stage != 'sample' and set(obj) != want_obj: errors.append(f'OBJ names must be exactly 1..{N}: missing {sorted(want_obj - set(obj))}, extra {sorted(set(obj) - want_obj)}')
    if stage != 'sample' and set(gl) != want_gl: errors.append(f'GL names must be exactly GL_1..GL_{N}: missing {sorted(want_gl - set(gl))}, extra {sorted(set(gl) - want_gl)}')
    for n in want_obj & set(obj):
        if f'GL_{n}' in gl and gl[f'GL_{n}'][0] != obj[n][0]: errors.append(f'GL_{n} is in Layer_{gl[f"GL_{n}"][0]} but object {n} is in Layer_{obj[n][0]}')
    # mapping file and Skill 2 ownership
    with open(mapping, newline='', encoding='utf-8-sig') as f: rows = list(csv.DictReader(f))
    if stage != 'sample' and len(rows) != N: errors.append(f'id-mapping.csv has {len(rows)} rows; expected {N}')
    for r in rows:
        n = r['object_layer_name']
        if n in obj and int(r['gameplay_layer']) != obj[n][0]: errors.append(f'Object {n} ({r["object_id"]}) moved from round {r["gameplay_layer"]} to Layer_{obj[n][0]}')
    # artwork unchanged: hide GL, compare with Skill 2 reconstruction
    groups['GL'].visible = False
    comp = psd.composite(force=True).convert('RGB')
    rec = Image.open(s2 / 'reconstruction.png').convert('RGB')
    n_bad, tile = tiles_changed(comp, rec, W, H)
    if n_bad and stage != 'sample': errors.append(f'Artwork changed after regrouping: {n_bad} changed {tile}px tiles (check round stacking order)')
    groups['GL'].visible = True
    # guideline pixels: colour, margin, same-round collisions
    target = tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))
    masks = {}
    for name, (k, l) in gl.items():
        im = l.topil()
        if im is None: errors.append(f'{name} is empty'); continue
        im = im.convert('RGBA'); a = im.getchannel('A')
        if not a.getbbox(): errors.append(f'{name} is empty'); continue
        full = Image.new('L', (W, H), 0); full.paste(a, (l.left, l.top)); masks[name] = (k, full)
        l0, t0, r0, b0 = full.getbbox()
        if l0 < margin or t0 < margin or r0 > W - margin or b0 > H - margin: errors.append(f'{name} is closer than {margin}px to the canvas edge')
        solid = a.point(lambda v: 255 if v > 128 else 0)
        if not solid.getbbox(): errors.append(f'{name} has no solid stroke pixels'); continue
        mean = ImageStat.Stat(im.convert('RGB'), mask=solid).mean
        if max(abs(mean[i] - target[i]) for i in range(3)) > 24: errors.append(f'{name} colour {tuple(round(v) for v in mean)} is not #{color}')
    items = sorted(masks.items(), key=lambda kv: int(kv[0].split('_')[1]))
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            (ni, (ki, mi)), (nj, (kj, mj)) = items[i], items[j]
            if ki != kj: continue
            if ImageChops.multiply(mi.filter(ImageFilter.MaxFilter(3)), mj).getbbox(): errors.append(f'{ni} and {nj} touch or cross in Layer_{ki}')
    return errors, notes

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('file', type=Path); ap.add_argument('skill2', type=Path); ap.add_argument('mapping', type=Path)
    ap.add_argument('--stage', choices=['sample', 'full', 'psb'], default='full'); ap.add_argument('--gl-position', choices=['below_obj', 'above_obj'], default=DEFAULT_GL_POSITION)
    ap.add_argument('--color', default='FFFFFF'); ap.add_argument('--margin', type=int, default=20)
    a = ap.parse_args()
    try: errs, notes = validate(a.file, a.skill2, a.mapping, a.color.lstrip('#'), a.margin, a.stage, a.gl_position)
    except Exception as exc: errs, notes = [f'Cannot validate: {exc}'], []
    print(json.dumps({'checks_passed': not errs, 'errors': errs, 'notes': notes, 'not_certified': ['guideline usefulness', 'stroke smoothness', 'Art Team approval', 'Unity import']}, indent=2))
    raise SystemExit(1 if errs else 0)
