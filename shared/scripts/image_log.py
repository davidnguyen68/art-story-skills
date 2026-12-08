#!/usr/bin/env python3
"""Image intake and log: measure every generated image, fit it to the canvas ratio, upscale it when asked,
log it, and count image-tool calls so the 5-call hard stop is kept.

After EVERY image-tool call, record what came back:
  python scripts/image_log.py add    <run> --asset BG_PZ01_V01 --file downloaded.png --out "Visual References/Backgrounds/BG_PZ01_V01.png" [--fit crop] [--size 3000x4000] [--status accepted]
  python scripts/image_log.py failed <run> --asset BG_PZ01_V01 --note "no file returned"
Before an image-tool call (optional, it is also checked by add/failed):
  python scripts/image_log.py can-call <run> --asset BG_PZ01_V01
At any time:
  python scripts/image_log.py status <run>

What add does
  * measures the real pixel size of the file that came back (never trust a size the tool claims);
  * keeps that native file in <log folder>/native/ (never deleted, never overwritten);
  * if the picture is not 3:4 (or --ratio; --ratio any for character sheets): --fit crop centre-crops it; without --fit it stops and asks for
    an outpaint (never stretches);
  * --size WxH upscales with Pillow Lanczos, named as the upscaler (Skill 2 master: 3000x4000);
  * writes the final file to --out and one row per file in the generation log, with native and final size,
    method, attempts and status. For Skill 2 --asset master also writes run.json source_size and upscaler.
Calls are counted per asset in image-calls.csv. A 6th call for one asset is refused: take the best attempt to
the checkpoint (status gate2_candidate with concerns) or mark it blocked. Two failed calls in a row print a
warning: the next turn must hold only the image call.

Log location: Skill 1 = <run>/Visual References/generation-log.csv, Skill 2 = <run>/generation-log.csv."""
import sys, csv, json, argparse, datetime, shutil
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
SKILL = 'skill1' if (HERE / 'validate_run_package.py').is_file() else 'skill2'
MAX_CALLS = 5
COLS = ['asset_id', 'file', 'native_width', 'native_height', 'final_width', 'final_height', 'method', 'attempts', 'status', 'native_file', 'upscaler', 'concerns']
CALL_COLS = ['asset_id', 'call', 'time', 'result', 'file', 'note', 'sha256']
STATUSES = ('accepted', 'gate2_candidate', 'rejected', 'blocked')

def log_dir(run): return run / 'Visual References' if SKILL == 'skill1' else run

def read(p, cols):
    if not p.is_file(): return []
    return list(csv.DictReader(p.open(encoding='utf-8')))

def write(p, cols, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore'); w.writeheader()
        for r in rows: w.writerow({c: r.get(c, '') for c in cols})

def calls(run, asset):
    return [r for r in read(log_dir(run) / 'image-calls.csv', CALL_COLS) if r['asset_id'] == asset]

def record_call(run, asset, result, file='', note='', digest=''):
    p = log_dir(run) / 'image-calls.csv'; rows = read(p, CALL_COLS)
    mine = [r for r in rows if r['asset_id'] == asset]
    if digest:
        for r in mine:
            if r.get('sha256') == digest:
                print(f'{asset}: same file as call {r["call"]}; not counted again.'); return int(r['call'])
    if len(mine) >= MAX_CALLS:
        print(f'REFUSED: {asset} already used {len(mine)} of {MAX_CALLS} image calls (hard stop). Take the best attempt to the checkpoint '
              '(status gate2_candidate, with concerns) or mark the item blocked, and ask the person.'); return None
    rows.append({'asset_id': asset, 'call': len(mine) + 1, 'time': datetime.datetime.now().isoformat(timespec='seconds'), 'result': result, 'file': file, 'note': note, 'sha256': digest})
    write(p, CALL_COLS, rows)
    n = len(mine) + 1
    print(f'{asset}: image call {n} of {MAX_CALLS} recorded ({result}).')
    if result == 'failed' and mine and mine[-1]['result'] == 'failed':
        print('WARNING: 2 failed image calls in a row. Make the next turn ONLY the image call, with no code or QA work in it, '
              'and if it fails again tell the person (ChatGPT image calls fail far more often after code work in the same turn).')
    if n == MAX_CALLS: print(f'This was the last allowed call for {asset}.')
    elif n >= 3: print(f'{MAX_CALLS - n} call(s) left for {asset}. The usual budget is 1 call plus 2 retries; go on only for a BLOCKING problem.')
    return n

def parse_size(s):
    w, h = s.lower().replace('×', 'x').split('x'); return int(w), int(h)

def cmd_add(run, a):
    src = Path(a.file)
    if not src.is_file(): print(f'{src} not found. If the call returned no file, use: image_log.py failed'); return 2
    try:
        with Image.open(src) as im: im.load(); img = im.copy(); fmt = im.format
    except Exception as e: print(f'{src} is not a readable image ({e}). Record it with: image_log.py failed'); return 2
    nw, nh = img.size
    target = parse_size(a.size) if a.size else None
    any_ratio = a.ratio.lower() == 'any' and not target
    rw, rh = target if target else ((nw, nh) if any_ratio else parse_size(a.ratio.replace(':', 'x')))
    out = (run / a.out) if a.out else None
    if out is None: print('add needs --out (where the final file goes, relative to the run folder)'); return 2
    if not out.resolve().is_relative_to(run.resolve()): print(f'--out must be inside the run folder {run}'); return 2
    import hashlib
    n = record_call(run, a.asset, 'file', str(src.name), a.note or '', hashlib.sha256(src.read_bytes()).hexdigest())
    if n is None: return 1
    ndir = log_dir(run) / 'native'; ndir.mkdir(parents=True, exist_ok=True)
    native = ndir / f'{a.asset}_call{n}_{nw}x{nh}{src.suffix.lower() or ".png"}'
    shutil.copy2(src, native)
    methods, concerns = [], [c for c in [a.concerns] if c]
    if abs(nw / nh - rw / rh) > 0.005:
        if a.fit != 'crop':
            print(f'STOP: {src.name} is {nw}x{nh}, not {rw}:{rh} (ratio {nw / nh:.4f} vs {rw / rh:.4f}). Outpaint the short side with the image tool '
                  '(then add the outpainted file), or rerun with --fit crop to centre-crop. Never stretch. The native file is kept in ' + str(native.relative_to(run)))
            return 1
        from math import gcd
        g = gcd(rw, rh); ux, uy = rw // g, rh // g; k = min(nw // ux, nh // uy)   # exact ratio, e.g. 3k x 4k
        cw, ch = ux * k, uy * k; l, t = (nw - cw) // 2, (nh - ch) // 2
        img = img.crop((l, t, l + cw, t + ch))
        methods.append('crop'); concerns.append(f'centre-cropped {nw}x{nh} -> {img.size[0]}x{img.size[1]}; check nothing important was cut')
    upscaler = ''
    if target and img.size != target:
        if img.size[0] > target[0]: concerns.append(f'downscaled {img.size[0]}x{img.size[1]} -> {target[0]}x{target[1]}')
        keep_alpha = 'A' in img.getbands() or (img.mode == 'P' and 'transparency' in img.info)
        img = img.convert('RGBA' if keep_alpha else 'RGB').resize(target, Image.LANCZOS)
        methods.append('upscale'); upscaler = 'Pillow Lanczos'
    if a.outpainted: methods.insert(0, 'outpaint')
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.suffix.lower() == '.png' and img.mode not in ('RGB', 'RGBA', 'L', 'LA'): img = img.convert('RGB')
    img.save(out)
    with Image.open(out) as chk: fw, fh = chk.size   # measured again from the saved file
    method = 'outpaint' if 'outpaint' in methods else ('crop' if 'crop' in methods else ('upscale' if 'upscale' in methods else 'native'))
    lp = log_dir(run) / 'generation-log.csv'; rows = read(lp, COLS)
    rel = out.relative_to(run).as_posix()
    status = a.status
    if n == MAX_CALLS and status == 'rejected': concerns.append('last allowed call')
    row = {'asset_id': a.asset, 'file': rel, 'native_width': nw, 'native_height': nh, 'final_width': fw, 'final_height': fh,
           'method': method, 'attempts': n, 'status': status, 'native_file': native.relative_to(run).as_posix(),
           'upscaler': upscaler, 'concerns': '; '.join(concerns + ([f'steps: {"+".join(methods)}'] if len(methods) > 1 else []))}
    rows = [r for r in rows if r.get('file') != rel] + [row]
    # earlier attempts of the same asset stay in the log; their attempts count is updated
    for r in rows:
        if r.get('asset_id') == a.asset: r['attempts'] = n
    write(lp, COLS, rows)
    if SKILL == 'skill2' and a.asset.lower() == 'master':
        rp = run / 'run.json'; cfg = json.loads(rp.read_text()) if rp.is_file() else {}
        cfg['source_size'] = f'{nw}x{nh}'
        if upscaler: cfg['upscaler'] = upscaler
        if 'crop' in methods: cfg['fit_method'] = 'centre-crop'
        rp.write_text(json.dumps(cfg, indent=2)); print(f'run.json: source_size {nw}x{nh}' + (f', upscaler {upscaler}' if upscaler else ''))
    print(f'Logged {rel}: native {nw}x{nh} -> final {fw}x{fh}, method {method}, attempt {n}, status {status}. Native kept: {native.relative_to(run)}')
    return 0

def cmd_failed(run, a):
    return 0 if record_call(run, a.asset, 'failed', '', a.note or 'no file returned') else 1

def cmd_can(run, a):
    c = calls(run, a.asset)
    if len(c) >= MAX_CALLS: print(f'NO: {a.asset} has used {len(c)} of {MAX_CALLS} calls.'); return 1
    print(f'YES: {a.asset} has used {len(c)} of {MAX_CALLS} calls; this will be call {len(c) + 1}.'
          + (' Last 2 calls failed: make this turn only the image call.' if len(c) >= 2 and c[-1]['result'] == c[-2]['result'] == 'failed' else ''))
    return 0

def cmd_status(run, a):
    cs = read(log_dir(run) / 'image-calls.csv', CALL_COLS); gl = read(log_dir(run) / 'generation-log.csv', COLS)
    assets = list(dict.fromkeys([r['asset_id'] for r in cs] + [r['asset_id'] for r in gl]))
    print(f'{"asset":28} calls failed  files  last status')
    for x in assets:
        c = [r for r in cs if r['asset_id'] == x]; g = [r for r in gl if r['asset_id'] == x]
        print(f'{x:28} {len(c):>3}/{MAX_CALLS} {sum(r["result"] == "failed" for r in c):>5} {len(g):>6}  {g[-1]["status"] if g else "-"}' + ('  HARD STOP' if len(c) >= MAX_CALLS else ''))
    return 0

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['add', 'failed', 'can-call', 'status']); ap.add_argument('run', type=Path)
    ap.add_argument('--asset'); ap.add_argument('--file'); ap.add_argument('--out')
    ap.add_argument('--fit', choices=['crop']); ap.add_argument('--outpainted', action='store_true', help='the file was already outpainted to the ratio with the image tool')
    ap.add_argument('--ratio', default='3:4', help="required ratio (default 3:4); 'any' for character sheets"); ap.add_argument('--size', help='final pixel size, e.g. 3000x4000 (Skill 2 master)')
    ap.add_argument('--status', default='accepted', choices=STATUSES); ap.add_argument('--concerns'); ap.add_argument('--note')
    a = ap.parse_args()
    if a.cmd != 'status' and not a.asset: ap.error('--asset is required')
    if not a.run.is_dir(): sys.exit(f'{a.run} is not a folder')
    return {'add': cmd_add, 'failed': cmd_failed, 'can-call': cmd_can, 'status': cmd_status}[a.cmd](a.run, a)

if __name__ == '__main__': raise SystemExit(main())
