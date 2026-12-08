#!/usr/bin/env python3
"""Repair-from-donor tool: join an image-tool edit (the donor) to the original master pixels, in code.

Image edits redraw the whole picture, so an edit is never used as it is. This script takes only the
area you name from the donor, lines the donor up with the master, matches its colour at the join,
blends a thin band, and proves that nothing else changed.

  # Stage 0: fill the removed object areas from an edit that shows the empty room
  python scripts/donor_patch.py stage0 --master MASTER_ARTWORK_APPROVED.png --donor edit.png \\
         --mask STAGE_0_MASK.png --out STAGE_0_APPROVED.png
  # An object with hidden parts: keep its visible master pixels, draw the hidden parts from the donor
  python scripts/donor_patch.py object --master MASTER_ARTWORK_APPROVED.png --donor edit_stool.png \\
         --visible stool_visible.png --add stool_hidden_parts.png --out work/OBJ-03_full.png

Masks are full-canvas PNGs, white = the area (an RGBA image counts by its alpha).
  stage0: --mask = every removed area (object cut-outs plus removed shadows). Use the same file as STAGE_0_MASK.png.
  object: --visible = the object's visible pixels in the master; --add = the hidden parts to draw.
          The output is a full-canvas RGBA layer; scripts/assemble.py objects crops it and fills the manifest.

Exit 0 = joined and verified, 1 = failed a check (the output is still written so the person can look,
with the reason in the report), 2 = bad input. A report is printed and saved next to the output (.json).
Needs Pillow and numpy (both are in ChatGPT's Python and in a normal Codex setup)."""
import sys, json, argparse
from pathlib import Path
try:
    import numpy as np
    from PIL import Image, ImageFilter
except ImportError as e:
    sys.exit(f'donor_patch.py needs Pillow and numpy: {e}')

def load_mask(p, size):
    im = Image.open(p)
    if im.size != size: raise SystemExit(f'{p}: size {im.size} does not match the master {size}')
    if im.mode in ('RGBA', 'LA', 'PA') or (im.mode == 'P' and 'transparency' in im.info):
        m = im.convert('RGBA').getchannel('A')
    else:
        m = im.convert('L')
    return (np.asarray(m) > 127)

def _box_mean(a, r):
    """Mean over a (2r+1) x (2r+1) square around each pixel (edges use the pixels that exist). O(pixels)."""
    a = a.astype(np.float64)
    def run(x, axis):
        n = x.shape[axis]
        c = np.cumsum(x, axis=axis); c = np.concatenate([np.zeros_like(np.take(c, [0], axis=axis)), c], axis=axis)
        idx = np.arange(n); hi = np.minimum(idx + r + 1, n); lo = np.maximum(idx - r, 0)
        num = np.take(c, hi, axis=axis) - np.take(c, lo, axis=axis)
        shape = [1] * x.ndim; shape[axis] = n
        return num / (hi - lo).reshape(shape)
    return run(run(a, 0), 1)

def dilate(mask, r):
    """Square dilation by r pixels."""
    if r <= 0: return mask.copy()
    return _box_mean(mask, r) > 1e-9

def blur(arr, r):
    """Box blur of a float array."""
    if r <= 0: return arr.astype(np.float32)
    return _box_mean(arr, r).astype(np.float32)

def fit_donor(donor, size, notes):
    W, H = size; w, h = donor.size
    if abs(w / h - W / H) > 0.01:
        if w / h > W / H: nw = round(h * W / H); l = (w - nw) // 2; donor = donor.crop((l, 0, l + nw, h))
        else: nh = round(w * H / W); t = (h - nh) // 2; donor = donor.crop((0, t, w, t + nh))
        notes.append(f'donor {w}x{h} was not {W}:{H}; centre-cropped to the canvas ratio before scaling')
    if donor.size != size:
        notes.append(f'donor scaled {donor.size[0]}x{donor.size[1]} -> {W}x{H} (Lanczos)')
        donor = donor.resize(size, Image.LANCZOS)
    return donor

def phase_shift(a, b):
    """Shift d such that a(x) ~ b(x - d). a, b: same-size float arrays."""
    wy = np.hanning(a.shape[0])[:, None]; wx = np.hanning(a.shape[1])[None, :]
    A = np.fft.fft2((a - a.mean()) * wy * wx); B = np.fft.fft2((b - b.mean()) * wy * wx)
    R = A * np.conj(B); R /= np.abs(R) + 1e-9
    r = np.fft.ifft2(R).real
    py, px = np.unravel_index(np.argmax(r), r.shape)
    def sub(m, c, p):  # parabolic sub-pixel peak
        d = m - 2 * c + p
        return 0.0 if abs(d) < 1e-12 else 0.5 * (m - p) / d
    hy, hx = r.shape
    fy = sub(r[(py - 1) % hy, px], r[py, px], r[(py + 1) % hy, px]); fx = sub(r[py, (px - 1) % hx], r[py, px], r[py, (px + 1) % hx])
    dy, dx = py + fy, px + fx
    if dy > hy / 2: dy -= hy
    if dx > hx / 2: dx -= hx
    return float(dx), float(dy)

def warp(img, s, dx, dy, size, resample=Image.BICUBIC, fill=0):
    """Scale img by s about the canvas centre, then move by (dx, dy). Pixels that come from outside the
    donor repeat its edge pixels (a small shift must not leave an empty strip at the canvas edge)."""
    W, H = size; cx, cy = W / 2, H / 2; p = max(8, round(0.04 * max(W, H)))
    arr = np.asarray(img)
    pad = ((p, p), (p, p)) + ((0, 0),) * (arr.ndim - 2)
    big = Image.fromarray(np.pad(arr, pad, mode='edge'), img.mode)
    coeffs = (1 / s, 0, cx - (cx + dx) / s + p, 0, 1 / s, cy - (cy + dy) / s + p)
    return big.transform(size, Image.AFFINE, coeffs, resample=resample, fillcolor=fill)

def ncc(a, b, m):
    if m.sum() < 100: return -1.0
    x = a[m] - a[m].mean(); y = b[m] - b[m].mean()
    return float((x * y).sum() / (np.sqrt((x * x).sum() * (y * y).sum()) + 1e-9))

def register(master, donor, valid, notes):
    """Find scale and shift that line the donor up with the master on the valid (unchanged) area.
    Coarse search at 600 px wide, then a finer one at 1200 px wide."""
    W, H = master.size
    def search(width, scales):
        k = width / W; sw, sh = width, max(8, round(H * k))
        g = lambda im: np.asarray(im.convert('L').resize((sw, sh), Image.BILINEAR), dtype=np.float32)
        gm = g(master)
        vs = np.asarray(Image.fromarray((valid * 255).astype(np.uint8)).resize((sw, sh), Image.NEAREST)) > 0
        fillm = gm.copy(); fillm[~vs] = gm[vs].mean() if vs.any() else gm.mean()
        best = None
        for s in scales:
            d = g(warp(donor, s, 0, 0, (W, H), Image.BILINEAR))
            fd = d.copy(); fd[~vs] = d[vs].mean() if vs.any() else d.mean()
            dx, dy = phase_shift(fillm, fd)
            moved = g(warp(donor, s, dx / k, dy / k, (W, H), Image.BILINEAR))
            score = ncc(gm, moved, vs)
            if best is None or score > best[0] + 1e-5: best = (score, s, dx / k, dy / k)
        return best
    c = search(600, (1.0, 0.995, 1.005, 0.99, 1.01, 0.985, 1.015, 0.98, 1.02, 0.97, 1.03))
    f = search(min(1200, W), [round(c[1] + i * 0.001, 4) for i in range(-5, 6)])
    score, s, dx, dy = f if f[0] >= c[0] else c
    notes.append(f'registration: scale {s:.3f}, shift ({dx:+.1f}, {dy:+.1f}) px, match {score:.3f} (1 = identical)')
    return s, dx, dy, score

def colour_match(m, d, band):
    """Per-channel mean/std transfer of the donor to the master, measured on the band."""
    out = d.copy()
    stats = []
    for c in range(3):
        mm, dd = m[..., c][band], d[..., c][band]
        if mm.size < 50: stats.append((0.0, 1.0)); continue
        g = float(np.clip(mm.std() / (dd.std() + 1e-6), 0.5, 2.0)); o = float(mm.mean() - dd.mean() * g)
        out[..., c] = d[..., c] * g + o; stats.append((round(o, 2), round(g, 3)))
    return out, stats

def offset_field(m, d, band, target, R):
    """Smooth correction that makes the donor meet the master along the join, fading inward."""
    bw = band.astype(np.float32); den = blur(bw, R)
    corr = np.zeros_like(d)
    for c in range(3):
        num = blur((m[..., c] - d[..., c]) * bw, R)
        corr[..., c] = np.where(den > 1e-3, num / np.maximum(den, 1e-3), 0)
    fade = np.clip(den / (den[band].mean() + 1e-6 if band.any() else 1), 0, 1)
    return corr * fade[..., None] * target[..., None]

def seam_ratio(out, ref, region):
    """Colour step across the region's edge in the output, compared with ordinary pixel-to-pixel steps in the master."""
    edge = dilate(region, 1) & ~region
    inner = region & dilate(edge, 2)
    if edge.sum() < 20 or inner.sum() < 20: return 0.0
    gy, gx = np.gradient(out.mean(axis=2)); step = np.hypot(gx, gy)
    ry, rx = np.gradient(ref.mean(axis=2)); base = np.hypot(rx, ry)
    ring = dilate(region, 12) & ~dilate(region, 3)
    b = float(np.median(base[ring])) if ring.any() else 1.0
    return float(np.median(step[edge | inner]) / max(b, 1.0))

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('mode', choices=['stage0', 'object'])
    ap.add_argument('--master', required=True, type=Path); ap.add_argument('--donor', required=True, type=Path)
    ap.add_argument('--out', required=True, type=Path)
    ap.add_argument('--mask', type=Path, help='stage0: removed areas'); ap.add_argument('--visible', type=Path); ap.add_argument('--add', type=Path)
    ap.add_argument('--min-match', type=float, default=0.6, help='lowest accepted registration match (default 0.6)')
    ap.add_argument('--max-residual', type=float, default=28.0, help='highest accepted mean colour difference at the join after matching, 0-255 (default 28)')
    ap.add_argument('--max-seam', type=float, default=4.0, help='highest accepted seam ratio (default 4)')
    a = ap.parse_args()
    notes, fails = [], []
    master = Image.open(a.master).convert('RGB'); size = master.size; W, H = size
    feather = max(4, W // 375)          # same band the Stage 0 validator allows
    if a.mode == 'stage0':
        if not a.mask: ap.error('stage0 needs --mask')
        target = load_mask(a.mask, size); keep = None
    else:
        if not (a.visible and a.add): ap.error('object needs --visible and --add')
        keep = load_mask(a.visible, size); target = load_mask(a.add, size) & ~keep
    if not target.any(): print('nothing to fill: the mask is empty'); return 2
    donor = fit_donor(Image.open(a.donor).convert('RGB'), size, notes)
    # Register on pixels well away from the edited area (the donor redraws them too, but they should still line up).
    valid = ~dilate(target, 6 * feather)
    s, dx, dy, match = register(master, donor, valid, notes)
    if match < a.min_match: fails.append(f'the donor does not line up with the master (match {match:.2f} < {a.min_match}); the edit moved or redrew the scene. Ask for a closer edit (same camera, only the named area changed)')
    reg = warp(donor, s, dx, dy, size)
    cover = np.asarray(warp(Image.new('L', size, 255), s, dx, dy, size, Image.NEAREST)) > 0
    m = np.asarray(master, dtype=np.float32); d = np.asarray(reg, dtype=np.float32)
    if a.mode == 'stage0':
        reach = dilate(target, feather // 2)
        band = dilate(target, 4 * feather) & ~reach & cover
        dm, stats = colour_match(m, d, band)
        resid = float(np.abs(dm[band] - m[band]).mean()) if band.any() else 0.0
        dm = dm + offset_field(m, dm, band, dilate(target, feather), 3 * feather)
        alpha = blur(reach.astype(np.float32), feather // 2); alpha[target] = 1.0
        allowed = dilate(target, feather)
        alpha[~allowed] = 0.0
        if not cover[alpha > 0].all(): fails.append('the scaled donor does not cover all of the removed area (it was shifted off the canvas edge)')
        out = m * (1 - alpha[..., None]) + dm * alpha[..., None]
        out8 = np.clip(np.rint(out), 0, 255).astype(np.uint8)
        changed_outside = int((np.abs(out8.astype(int) - np.asarray(master, dtype=int)).max(axis=2) > 0)[~allowed].sum())
        region = target
        Image.fromarray(out8, 'RGB').save(a.out)
    else:
        band = dilate(target, 3 * feather) & keep & cover   # visible object pixels next to the hidden parts
        dm, stats = colour_match(m, d, band)
        resid = float(np.abs(dm[band] - m[band]).mean()) if band.any() else 0.0
        dm = dm + offset_field(m, dm, band, target, 3 * feather)
        if not cover[target].all(): fails.append('the scaled donor does not cover all of the hidden parts')
        out = np.where(target[..., None], dm, m)
        out8 = np.clip(np.rint(out), 0, 255).astype(np.uint8)
        alpha8 = ((keep | target) * 255).astype(np.uint8)
        changed_outside = int((np.abs(out8.astype(int) - np.asarray(master, dtype=int)).max(axis=2) > 0)[keep].sum())
        region = target
        Image.fromarray(np.dstack([out8, alpha8]), 'RGBA').save(a.out)
        if not band.any(): notes.append('the hidden parts do not touch the visible object pixels; colour matched on nothing (check the masks)')
    if changed_outside: fails.append(f'{changed_outside} pixels changed outside the allowed area (this is a bug: report it)')
    if resid > a.max_residual: fails.append(f'colour at the join still differs by {resid:.1f} on average after matching (> {a.max_residual}); the donor lighting or style is too different')
    seam = seam_ratio(out8.astype(np.float32), m, region)
    if seam > a.max_seam: fails.append(f'visible seam: colour step at the join is {seam:.1f}x the normal step (> {a.max_seam})')
    rep = {'mode': a.mode, 'master': str(a.master), 'donor': str(a.donor), 'out': str(a.out), 'canvas': [W, H],
           'filled_pixels': int(target.sum()), 'registration': {'scale': s, 'dx': round(dx, 1), 'dy': round(dy, 1), 'match': round(match, 3)},
           'colour_offset_gain': stats, 'join_residual': round(resid, 2), 'seam_ratio': round(seam, 2), 'feather_px': feather,
           'pixels_changed_outside_allowed': changed_outside, 'notes': notes, 'failed': fails, 'passed': not fails}
    Path(str(a.out) + '.json').write_text(json.dumps(rep, indent=2))
    print(json.dumps(rep, indent=2))
    print('PASSED: joined and verified. A person still checks the join at 100%.' if not fails else 'FAILED: ' + ' | '.join(fails))
    return 0 if not fails else 1

if __name__ == '__main__': raise SystemExit(main())
