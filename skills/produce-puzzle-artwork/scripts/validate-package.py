#!/usr/bin/env python3
"""Skill 2 package validator.
  python scripts/validate-package.py <run-folder> --stage objects   # at the Objects gate
  python scripts/validate-package.py <run-folder> --stage stage0    # at the Stage 0 gate
  python scripts/validate-package.py <run-folder> --stage psd       # at the PSD gate
  python scripts/validate-package.py <run-folder> --stage handoff   # after final PSD approval
Checks structure, the 3000x4000 lock, empty rounds, stacking order vs reveal rounds,
Stage 0 vs master outside the removed areas, master-vs-rebuild drift, PSD structure (psd-tools if installed, else the bundled psdlite reader) and, at handoff, the five
recorded human approvals. It never replaces human review or approval."""
import sys, argparse, csv, json, math
from pathlib import Path

LOCK = (3000, 4000)
DEFAULT_ROUND_STACK = '1_bottom'   # DEFAULT, unconfirmed: round 1 lowest, last round on top. Confirm with the Unity importer owner and set round_stack in run.json.
GATES = ['master', 'object plan', 'objects', 'stage 0', 'psd']

def validate(root, stage='psd'):
    handoff = stage == 'handoff'
    from PIL import Image, ImageChops, ImageFilter
    errors, notes = [], []
    def check(ok, msg):
        if not ok: errors.append(msg)
    def rows(name):
        p = root / name
        if not p.is_file(): errors.append(f'Missing {name}'); return []
        with p.open(newline='', encoding='utf-8-sig') as f: return list(csv.DictReader(f))
    try: cfg = json.loads((root / 'run.json').read_text())
    except Exception as exc: return [f'run.json unreadable: {exc}'], notes
    for key in ('canvas_width', 'canvas_height', 'object_count', 'gameplay_layer_count'):
        if type(cfg.get(key)) is not int or cfg[key] < 1: errors.append(f'run.json: {key} must be a positive integer')
    if errors: return errors, notes
    W, H, N, K = (cfg[k] for k in ('canvas_width', 'canvas_height', 'object_count', 'gameplay_layer_count'))
    # FIX: canvas lock
    if (W, H) != LOCK and not str(cfg.get('canvas_override_evidence', '')).strip():
        errors.append(f'Canvas {W}x{H} is not the locked 3000x4000 and run.json has no canvas_override_evidence')
    # FIX (v2.1): disclose generation size. ChatGPT returns ~1086x1448; a 3000x4000 master is an upscale.
    if stage != 'objects':
        src = str(cfg.get('source_size', '')).lower().replace(' ', '').replace('×', 'x')
        try: sw, sh = (int(v) for v in src.split('x')); assert sw > 0 and sh > 0
        except Exception: errors.append('run.json: source_size must record the master\'s native generated size, e.g. "1086x1448"'); sw = sh = 0
        if sw and (sw, sh) != (W, H) and not str(cfg.get('upscaler', '')).strip():
            errors.append(f'run.json: master was generated at {sw}x{sh} but no upscaler is named for the {W}x{H} canvas')
    # FIX: stacking rule must be decided, never guessed
    stack = cfg.get('round_stack')
    if stack is None:
        if handoff: errors.append('run.json: round_stack must be set explicitly before handoff ("1_bottom" or "1_top", agreed with the game importer)')
        stack = DEFAULT_ROUND_STACK
        notes.append(f'round_stack not set: using DEFAULT {DEFAULT_ROUND_STACK} (unconfirmed)')
    elif stack not in ('1_bottom', '1_top'):
        errors.append('run.json: round_stack must be "1_bottom" or "1_top"')
    expected = {f'OBJ-{i:02d}' for i in range(1, N + 1)}
    names = ('object-plan.csv', 'object_manifest.csv') if stage == 'objects' else ('object-plan.csv', 'object_manifest.csv', 'layer_inventory.csv')
    tables = {n: rows(n) for n in names}
    owners = {}
    for name, table in tables.items():
        ids = [r.get('object_id', '') for r in table]
        check(len(ids) == N and set(ids) == expected, f'{name}: count/unique continuous IDs mismatch')
        owners[name] = {}
        for i, r in enumerate(table, 2):   # FIX: per-row errors instead of a crash
            try:
                owner = int(r['gameplay_layer'])
                check(1 <= owner <= K, f'{name} row {i}: gameplay layer {owner} outside 1..{K} for {r.get("object_id")}')
                owners[name][r.get('object_id')] = owner
            except Exception:
                errors.append(f'{name} row {i}: gameplay_layer "{r.get("gameplay_layer")}" is not a number for {r.get("object_id")}')
    if len({json.dumps(v, sort_keys=True) for v in owners.values()}) > 1: errors.append('Gameplay ownership differs across tables')
    # FIX: empty rounds need explicit acceptance
    used = set(owners.get('object_manifest.csv', {}).values())
    accepted = set(cfg.get('empty_layers_accepted', []))
    for k in range(1, K + 1):
        if k not in used and k not in accepted: errors.append(f'Gameplay layer {k} has no objects and is not listed in run.json empty_layers_accepted')
    placed, filenames = [], []
    for i, r in enumerate(tables['object_manifest.csv'], 2):
        label = r.get('object_id', f'row {i}')
        try:
            rel = Path(r['filename']); path = (root / rel).resolve()
            if rel.is_absolute() or not path.is_relative_to(root.resolve()): errors.append(f'{label}: path must stay inside package'); continue
            filenames.append(path)
            check(rel.parent.name == f'Layer_{int(r["gameplay_layer"]):02d}', f'{label}: folder does not match gameplay owner')
            check(rel.name.startswith(label + '_') and rel.suffix.lower() == '.png', f'{label}: asset naming mismatch')
            if not path.is_file(): errors.append(f'{label}: missing file {rel}'); continue
            with Image.open(path) as im:
                check(im.format == 'PNG', f'{label}: not PNG')
                check(im.size == (int(r['width']), int(r['height'])), f'{label}: stored dimensions mismatch')
                rgba = im.convert('RGBA'); alpha = rgba.getchannel('A'); lo, hi = alpha.getextrema()
                check(lo < 255 and hi > 0, f'{label}: fully opaque or empty asset')
            scale, rotation, x, y = map(float, (r['scale'], r['rotation'], r['x'], r['y']))
            check(all(math.isfinite(v) for v in (scale, rotation, x, y)) and scale > 0, f'{label}: invalid transform')
            hg = r.get('hidden_geometry', '').strip().lower()
            check(hg in ('none', 'completed'), f"{label}: hidden_geometry must be 'none' (nothing was hidden) or 'completed' (hidden parts drawn and joined); got {r.get('hidden_geometry')!r}. Texture-filled or missing hidden parts are not accepted")
            if hg == 'completed': check(bool(r.get('notes', '').strip()), f'{label}: hidden_geometry completed needs a note naming the completed parts and method')
            # FIX (v2.1 retest): yes/no were rejected; accept the common spellings, report anything else
            baked = {'true': 'true', 'yes': 'true', '1': 'true', 'false': 'false', 'no': 'false', '0': 'false'}.get(r['transforms_baked'].strip().lower(), r['transforms_baked'])
            check(baked in ('true', 'false'), f'{label}: transforms_baked must be true or false; got {r["transforms_baked"]!r}')
            if baked == 'true': check(scale == 1 and rotation == 0, f'{label}: baked transform would be applied twice')
            if scale == 1 and rotation == 0 and alpha.getbbox():
                l, t, rr, b = alpha.getbbox()
                check(bool(r['edge_exception'].strip()) or (x + l >= 0 and y + t >= 0 and x + rr <= W and y + b <= H), f'{label}: visible pixels outside canvas without exception')
                placed.append((int(r['z_order']), int(r['gameplay_layer']), label, rgba, int(x), int(y)))
            else: check(bool(r['notes'].strip()), f'{label}: non-baked transform requires documented bounds review')
        except Exception as exc:
            errors.append(f'{label}: unreadable manifest row ({exc})')
    check(len(filenames) == len(set(filenames)), 'Duplicate asset paths')
    found = {p.resolve() for p in root.glob('Layer_*/*.png')}
    check(found == set(filenames), 'Asset folder PNGs differ from manifest')
    zs = [p[0] for p in placed]; check(len(zs) == len(set(zs)), 'z_order values must be unique')
    imgs = {}
    want = {'objects': ('MASTER_ARTWORK_APPROVED.png',), 'stage0': ('MASTER_ARTWORK_APPROVED.png', 'STAGE_0_APPROVED.png')}
    for name in want.get(stage, ('MASTER_ARTWORK_APPROVED.png', 'STAGE_0_APPROVED.png', 'reconstruction.png')):
        if not (root / name).is_file(): errors.append(f'Missing {name}'); continue
        imgs[name] = Image.open(root / name).convert('RGB'); check(imgs[name].size == (W, H), f'{name}: canvas mismatch')
    # FIX: stacking order must be reproducible when objects are grouped by reveal round
    if stack in ('1_bottom', '1_top'):
        placed.sort()
        for a in range(len(placed)):
            for b in range(a + 1, len(placed)):
                za, la, na, ia, xa, ya = placed[a]; zb, lb, nb, ib, xb, yb = placed[b]
                if la == lb: continue
                bad = la > lb if stack == '1_bottom' else la < lb
                if not bad: continue
                box = (max(xa, xb), max(ya, yb), min(xa + ia.width, xb + ib.width), min(ya + ia.height, yb + ib.height))
                if box[0] >= box[2] or box[1] >= box[3]: continue
                ca = ia.getchannel('A').crop((box[0] - xa, box[1] - ya, box[2] - xa, box[3] - ya))
                cb = ib.getchannel('A').crop((box[0] - xb, box[1] - yb, box[2] - xb, box[3] - yb))
                if ImageChops.multiply(ca, cb).getbbox():
                    errors.append(f'Stacking conflict: {nb} (round {lb}) covers {na} (round {la}); with round_stack={stack} grouping by round would put it underneath')
    # FIX: master vs rebuild drift, tile-based so thin edge halos do not fail but moved or redrawn objects do
    def drift(a, b, label):
        diff = ImageChops.difference(a, b).convert('L').point(lambda v: 255 if v > 24 else 0)
        tile = max(8, W // 60); bad = []
        for ty in range(0, H, tile):
            for tx in range(0, W, tile):
                c = diff.crop((tx, ty, min(W, tx + tile), min(H, ty + tile)))
                if sum(c.histogram()[255:]) > 0.25 * c.width * c.height: bad.append((tx, ty))
        if bad:
            xs = [t[0] for t in bad]; ys = [t[1] for t in bad]
            errors.append(f'{label}: {len(bad)} changed {tile}px tiles in region ({min(xs)},{min(ys)})-({max(xs) + tile},{max(ys) + tile})')
    # FIX (v2.1 retest): Stage 0 had no validator. Outside the removed areas it must equal the master.
    if stage != 'objects' and 'MASTER_ARTWORK_APPROVED.png' in imgs and 'STAGE_0_APPROVED.png' in imgs:
        mpath = root / 'STAGE_0_MASK.png'
        extra = None
        if mpath.is_file():
            extra = Image.open(mpath).convert('L').point(lambda v: 255 if v > 127 else 0)
            if extra.size != (W, H): errors.append('STAGE_0_MASK.png: canvas mismatch'); extra = None
        mask = None
        if len(placed) < N and extra is None:
            errors.append('STAGE_0_MASK.png is needed: some objects have non-baked transforms, so the removed areas cannot be worked out from the assets')
        else:
            mask = Image.new('L', (W, H), 0)
            for _, _, _, rgba, x, y in placed: mask.paste(255, (x, y), rgba.getchannel('A').point(lambda v: 255 if v > 0 else 0))
            if extra is not None: mask = ImageChops.lighter(mask, extra)
            notes.append('Stage 0 compared outside the object cut-outs' + (' and STAGE_0_MASK.png' if extra is not None else ''))
        if mask is not None:
            feather = max(4, W // 375)   # small feather band around removed areas (8 px at 3000 wide)
            mask = mask.filter(ImageFilter.BoxBlur(feather)).point(lambda v: 255 if v > 0 else 0)
            diff = ImageChops.difference(imgs['MASTER_ARTWORK_APPROVED.png'], imgs['STAGE_0_APPROVED.png']).convert('L').point(lambda v: 255 if v > 24 else 0)
            outside = ImageChops.subtract(diff, mask)
            changed = outside.histogram()[255]
            area = W * H - mask.histogram()[255]
            if changed > 0.0005 * max(1, area):
                l, t, rr, b = outside.getbbox()
                errors.append(f'Stage 0 differs from master outside the removed areas: {changed} changed pixels in region ({l},{t})-({rr},{b}). Keep master pixels there; if the changes are removed shadows or fragments of movable objects, add them to STAGE_0_MASK.png (white = removed area)')
    if stage == 'stage0': return errors, notes
    if 'MASTER_ARTWORK_APPROVED.png' in imgs and 'reconstruction.png' in imgs:
        drift(imgs['MASTER_ARTWORK_APPROVED.png'], imgs['reconstruction.png'], 'Rebuilt image differs from master')
    # FIX: PSD structure, when a reader is available
    psd_path = root / 'FINAL_ARTWORK_APPROVED.psd'
    if stage == 'objects': return errors, notes
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from psdlite import open_any
    if True:
        if not psd_path.is_file(): errors.append('Missing FINAL_ARTWORK_APPROVED.psd')
        else:
            psd, reader = open_any(psd_path); notes.append(f'PSD read with {reader}')
            check(psd.size == (W, H), 'PSD canvas mismatch')
            check(len(psd) > 0 and psd[0].name == 'Layer 0', 'PSD bottom layer must be named Layer 0')
            check(len(psd) > 0 and not psd[-1].visible, 'PSD top layer must be the hidden master reference')
            stems = {Path(r['filename']).stem for r in tables['object_manifest.csv'] if r.get('filename')}
            pix = [l for l in psd.descendants() if not l.is_group() and l.name not in ('Layer 0',) and l is not psd[-1]]
            check(len(pix) == N and {l.name for l in pix} == stems, f'PSD has {len(pix)} object layers; expected {N} named like the PNGs')
            if 'reconstruction.png' in imgs:
                psd[-1].visible = False
                drift(psd.composite(force=True).convert('RGB'), imgs['reconstruction.png'], 'PSD composite differs from reconstruction')
    # FIX: approvals (handoff only; gates stay human)
    if handoff:
        log = rows('approval-log.csv')
        for g in GATES:
            mine = [r for r in log if r.get('checkpoint', '').strip().lower() == g]
            pilot = lambda r: 'pilot' in (r.get('status', '') + ' ' + r.get('notes', '')).lower() or 'test quality' in (r.get('status', '') + ' ' + r.get('notes', '')).lower().replace('-', ' ')
            ok = any(r.get('status', '').strip().lower() == 'approved' and r.get('version', '').strip() and not pilot(r) for r in mine)
            if not ok and any(pilot(r) for r in mine):
                check(False, f'approval-log.csv: "{g}" is approved for pilot/test quality only; a production handoff needs a production approval')
            else:
                check(ok, f'approval-log.csv: "{g}" is not approved with a version')
    return errors, notes

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('run_folder', type=Path)
    ap.add_argument('--stage', choices=['objects', 'stage0', 'psd', 'handoff'], default='psd'); ap.add_argument('--handoff', action='store_true', help='same as --stage handoff')
    a = ap.parse_args()
    errs, notes = validate(a.run_folder, 'handoff' if a.handoff else a.stage)
    print(json.dumps({'structural_checks_passed': not errs, 'errors': errs, 'notes': notes,
                      'not_certified': ['visual fidelity', 'semantic object isolation', 'style match', 'human approval quality']}, indent=2))
    raise SystemExit(1 if errs else 0)
