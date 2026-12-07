#!/usr/bin/env python3
"""psdlite: write and read layered PSD / PSB files with only Python 3 + Pillow.

Use it when psd-tools cannot be installed (for example in the ChatGPT sandbox, which has
no package index). It supports what the puzzle pipeline needs:
  - 8-bit RGB canvas, RGBA pixel layers placed at an offset (left, top)
  - layer names (Unicode), visibility, opacity, pixel/position locks
  - nested groups (folders)
  - .psd (version 1) and .psb (version 2, large document format)
  - reading back: tree of layers/groups and a simple normal-blend composite
    (user layer masks are applied to alpha on read; blend modes other than normal are not rendered)

Write:
    from psdlite import Layer, Group, write
    tree = [Layer('Layer 0', bg_rgba, locked=True),
            Group('OBJ', [Layer('OBJ_001', img, left=120, top=300)]),
            Layer('MASTER_REFERENCE', master_rgba, visible=False)]   # list is bottom -> top
    write('out.psd', (3000, 4000), tree)          # or 'out.psb' (format follows the extension)

Read / verify:
    from psdlite import read, composite
    doc = read('out.psd'); doc.size, doc.layers (bottom -> top), composite(doc) -> PIL RGB

Self-test:  python psdlite.py --selftest
Pixel data is stored uncompressed when writing (largest but most compatible). The reader also
decodes RLE (PackBits) and ZIP layers written by Photoshop or psd-tools.
"""
import struct, sys, zlib
from PIL import Image, ImageChops


class Layer:
    def __init__(self, name, image, left=0, top=0, visible=True, opacity=255, locked=False):
        self.name, self.left, self.top = name, int(left), int(top)
        self.image = image.convert('RGBA') if image is not None else None
        self.visible, self.opacity, self.locked = visible, opacity, locked
    def is_group(self): return False
    def __repr__(self): return f'Layer({self.name!r}, {self.bbox}, visible={self.visible})'
    def topil(self): return self.image
    @property
    def bbox(self):
        if self.image is None: return (self.left, self.top, self.left, self.top)
        w, h = self.image.size; return (self.left, self.top, self.left + w, self.top + h)


class Group:
    def __init__(self, name, children, visible=True, opacity=255, locked=False, open=True):
        self.name, self.children, self.visible = name, list(children), visible
        self.opacity, self.locked, self.open = opacity, locked, open
    def is_group(self): return True
    def __repr__(self): return f'Group({self.name!r}, {len(self.children)} children, visible={self.visible})'
    def __iter__(self): return iter(self.children)
    def __len__(self): return len(self.children)
    def __getitem__(self, i): return self.children[i]


class Document:
    def __init__(self, size, layers, version): self.size, self.layers, self.version = size, layers, version
    def __iter__(self): return iter(self.layers)
    def __len__(self): return len(self.layers)
    def __getitem__(self, i): return self.layers[i]
    def composite(self, force=True): return composite(self)
    def descendants(self):
        def walk(items):
            for it in items:
                yield it
                if it.is_group(): yield from walk(it.children)
        return list(walk(self.layers))


# ---------------------------------------------------------------- writing
def _pad(b, n):
    return b + b'\0' * ((-len(b)) % n)

def _pascal(name):
    raw = name.encode('latin-1', 'replace')[:255]
    return _pad(bytes([len(raw)]) + raw, 4)

def _block(key, data):
    data = _pad(data, 4)
    return b'8BIM' + key + struct.pack('>I', len(data)) + data

def _flat(items):
    """Flatten the tree into PSD record order (bottom -> top) with group dividers."""
    out = []
    for it in items:
        if it.is_group():
            out.append(('end', it))
            out.extend(_flat(it.children))
            out.append(('group', it))
        else:
            out.append(('pixel', it))
    return out

def _record(kind, it, psb):
    L = 'Q' if psb else 'I'
    if kind == 'pixel' and it.image is not None and it.image.size[0] > 0 and it.image.size[1] > 0:
        t, l, b, r = it.top, it.left, it.top + it.image.size[1], it.left + it.image.size[0]
        bands = it.image.split()  # R G B A
        chans = [(-1, bands[3].tobytes()), (0, bands[0].tobytes()), (1, bands[1].tobytes()), (2, bands[2].tobytes())]
    else:
        t = l = b = r = 0
        chans = [(-1, b''), (0, b''), (1, b''), (2, b'')]
    rec = struct.pack('>iiiiH', t, l, b, r, len(chans))
    for cid, data in chans:
        rec += struct.pack('>h' + L, cid, len(data) + 2)
    name = '</Layer group>' if kind == 'end' else it.name
    blend = b'pass' if kind == 'group' else b'norm'
    flags = 0x08  # bit 3: Photoshop 5+ (bit 4 meaningful)
    if not it.visible: flags |= 0x02
    rec += b'8BIM' + blend + struct.pack('>BBBB', it.opacity, 0, flags, 0)
    extra = struct.pack('>I', 0) + struct.pack('>I', 0) + _pascal(name)
    u = name.encode('utf-16-be')
    extra += _block(b'luni', struct.pack('>I', len(name)) + u)
    if kind != 'pixel':
        sect = 3 if kind == 'end' else (1 if it.open else 2)
        extra += _block(b'lsct', struct.pack('>I', sect))
    lock = 0x80000000 if getattr(it, 'locked', False) else 0
    extra += _block(b'lspf', struct.pack('>I', lock))
    rec += struct.pack('>I', len(extra)) + extra
    data = b''.join(struct.pack('>H', 0) + d for _, d in chans)
    return rec, data

def _render(items, canvas):
    for it in items:
        if not it.visible: continue
        if it.is_group():
            sub = Image.new('RGBA', canvas.size, (0, 0, 0, 0)); _render(it.children, sub)
            if it.opacity < 255: sub.putalpha(sub.getchannel('A').point(lambda a, o=it.opacity: a * o // 255))
            canvas.alpha_composite(sub)
        elif it.image is not None:
            im = it.image
            if it.opacity < 255: im = im.copy(); im.putalpha(im.getchannel('A').point(lambda a, o=it.opacity: a * o // 255))
            layer = Image.new('RGBA', canvas.size, (0, 0, 0, 0)); layer.paste(im, (it.left, it.top))
            canvas.alpha_composite(layer)

def write(path, size, layers, composite_image=None, version=None):
    """layers: list bottom -> top of Layer / Group. size: (width, height).
    composite_image: optional flattened RGB preview; computed from visible layers if omitted.
    version: 1 = PSD, 2 = PSB; default follows the file extension."""
    w, h = size
    psb = (version == 2) or (version is None and str(path).lower().endswith('.psb'))
    if not psb and (w > 30000 or h > 30000): raise ValueError('PSD max is 30000 px; use .psb')
    L = 'Q' if psb else 'I'
    recs, datas = [], []
    for kind, it in _flat(layers):
        r, d = _record(kind, it, psb); recs.append(r); datas.append(d)
    info = struct.pack('>h', len(recs)) + b''.join(recs) + b''.join(datas)
    info = _pad(info, 4)
    lm = struct.pack('>' + L, len(info)) + info + struct.pack('>I', 0)
    if composite_image is None:
        canvas = Image.new('RGBA', size, (255, 255, 255, 255)); _render(layers, canvas)
        composite_image = canvas
    comp = composite_image.convert('RGB')
    if comp.size != (w, h): raise ValueError('composite size differs from canvas')
    with open(path, 'wb') as f:
        f.write(b'8BPS' + struct.pack('>H', 2 if psb else 1) + b'\0' * 6)
        f.write(struct.pack('>HIIHH', 3, h, w, 8, 3))
        f.write(struct.pack('>I', 0))            # colour mode data
        f.write(struct.pack('>I', 0))            # image resources
        f.write(struct.pack('>' + L, len(lm)) + lm)
        f.write(struct.pack('>H', 0))
        for band in comp.split(): f.write(band.tobytes())


# ---------------------------------------------------------------- reading
def _unpackbits(src, n):
    out, i = bytearray(), 0
    while len(out) < n and i < len(src):
        c = src[i]; i += 1
        if c < 128: out += src[i:i + c + 1]; i += c + 1
        elif c > 128: out += bytes([src[i]]) * (257 - c); i += 1
    return bytes(out[:n])

def _decode(comp, data, w, h, psb):
    if comp == 0: return data[:w * h]
    if comp == 1:
        cw = 4 if psb else 2
        counts = struct.unpack('>' + ('I' if psb else 'H') * h, data[:cw * h])
        pos, rows = cw * h, []
        for c in counts: rows.append(_unpackbits(data[pos:pos + c], w)); pos += c
        return b''.join(rows)
    if comp == 2: return zlib.decompress(data)[:w * h]
    if comp == 3:
        raw = bytearray(zlib.decompress(data)[:w * h])
        for y in range(h):
            for x in range(1, w): raw[y * w + x] = (raw[y * w + x] + raw[y * w + x - 1]) & 255
        return bytes(raw)
    raise ValueError(f'unknown compression {comp}')

def read(path):
    with open(path, 'rb') as f: buf = f.read()
    if buf[:4] != b'8BPS': raise ValueError('not a PSD/PSB file')
    ver = struct.unpack('>H', buf[4:6])[0]; psb = ver == 2
    nch, h, w, depth, mode = struct.unpack('>HIIHH', buf[12:26])
    if depth != 8: raise ValueError(f'only 8-bit supported (got {depth})')
    p = 26
    p += 4 + struct.unpack('>I', buf[p:p + 4])[0]
    p += 4 + struct.unpack('>I', buf[p:p + 4])[0]
    L, lw = ('>Q', 8) if psb else ('>I', 4)
    lmlen = struct.unpack(L, buf[p:p + lw])[0]; p += lw
    layers = []
    if lmlen:
        ilen = struct.unpack(L, buf[p:p + lw])[0]; p += lw
        if ilen:
            cnt = abs(struct.unpack('>h', buf[p:p + 2])[0]); p += 2
            recs = []
            for _ in range(cnt):
                t, l, b, r, nc = struct.unpack('>iiiiH', buf[p:p + 18]); p += 18
                chans = []
                for _ in range(nc):
                    cid = struct.unpack('>h', buf[p:p + 2])[0]; p += 2
                    clen = struct.unpack(L, buf[p:p + lw])[0]; p += lw
                    chans.append((cid, clen))
                blend = buf[p + 4:p + 8]; op, clip, flags = buf[p + 8], buf[p + 9], buf[p + 10]; p += 12
                elen = struct.unpack('>I', buf[p:p + 4])[0]; e = p + 4; p = e + elen
                q = e; ml = struct.unpack('>I', buf[q:q + 4])[0]; mask = None
                if ml >= 20:
                    mt, mlf, mb, mr = struct.unpack('>iiii', buf[q + 4:q + 20]); mdef, mflags = buf[q + 20], buf[q + 21]
                    mask = dict(t=mt, l=mlf, b=mb, r=mr, default=mdef, disabled=bool(mflags & 0x02))
                q += 4 + ml
                bl = struct.unpack('>I', buf[q:q + 4])[0]; q += 4 + bl
                nl = buf[q]; name = buf[q + 1:q + 1 + nl].decode('latin-1'); q += (1 + nl + 3) // 4 * 4
                sect, lock = 0, 0
                big = {b'LMsk', b'Lr16', b'Lr32', b'Layr', b'Mt16', b'Mt32', b'Mtrn', b'Alph', b'FMsk', b'lnk2', b'FEid', b'FXid', b'PxSD'}
                while q + 12 <= p:
                    if buf[q:q + 4] not in (b'8BIM', b'8B64'): break
                    key = buf[q + 4:q + 8]
                    if psb and key in big: dl = struct.unpack('>Q', buf[q + 8:q + 16])[0]; d = q + 16
                    else: dl = struct.unpack('>I', buf[q + 8:q + 12])[0]; d = q + 12
                    data = buf[d:d + dl]
                    if key == b'luni':
                        n = struct.unpack('>I', data[:4])[0]; name = data[4:4 + 2 * n].decode('utf-16-be').rstrip('\0')
                    elif key in (b'lsct', b'lsdk'): sect = struct.unpack('>I', data[:4])[0]
                    elif key == b'lspf': lock = struct.unpack('>I', data[:4])[0]
                    q = d + dl
                recs.append(dict(t=t, l=l, b=b, r=r, chans=chans, op=op, flags=flags, name=name, sect=sect, lock=lock, mask=mask))
            for rec in recs:
                w2, h2 = rec['r'] - rec['l'], rec['b'] - rec['t']; planes = {}
                for cid, clen in rec['chans']:
                    comp = struct.unpack('>H', buf[p:p + 2])[0]; data = buf[p + 2:p + clen]; p += clen
                    if cid in (-1, 0, 1, 2) and w2 > 0 and h2 > 0: planes[cid] = _decode(comp, data, w2, h2, psb)
                    elif cid == -2 and rec['mask']:
                        m = rec['mask']; mw, mh = m['r'] - m['l'], m['b'] - m['t']
                        if mw > 0 and mh > 0: m['plane'] = Image.frombytes('L', (mw, mh), _decode(comp, data, mw, mh, psb))
                rec['image'] = None
                if w2 > 0 and h2 > 0 and all(c in planes for c in (0, 1, 2)):
                    rgb = [Image.frombytes('L', (w2, h2), planes[c]) for c in (0, 1, 2)]
                    a = Image.frombytes('L', (w2, h2), planes[-1]) if -1 in planes else Image.new('L', (w2, h2), 255)
                    m = rec['mask']
                    if m and not m['disabled'] and 'plane' in m:   # apply the user layer mask to alpha
                        full = Image.new('L', (w2, h2), m['default'])
                        full.paste(m['plane'], (m['l'] - rec['l'], m['t'] - rec['t']))
                        a = ImageChops.multiply(a, full)
                    rec['image'] = Image.merge('RGBA', rgb + [a])
            # rebuild tree (records are bottom -> top)
            stack = [[]]
            for rec in recs:
                vis = not (rec['flags'] & 0x02); locked = bool(rec['lock'])
                if rec['sect'] == 3: stack.append([])
                elif rec['sect'] in (1, 2):
                    kids = stack.pop() if len(stack) > 1 else []
                    stack[-1].append(Group(rec['name'], kids, vis, rec['op'], locked, rec['sect'] == 1))
                else:
                    lay = Layer(rec['name'], None, rec['l'], rec['t'], vis, rec['op'], locked); lay.image = rec['image']
                    stack[-1].append(lay)
            while len(stack) > 1: kids = stack.pop(); stack[-1].extend(kids)
            layers = stack[0]
    return Document((w, h), layers, ver)

def composite(doc, background=(255, 255, 255)):
    canvas = Image.new('RGBA', doc.size, background + (255,)); _render(doc.layers, canvas)
    return canvas.convert('RGB')


def open_any(path):
    """Open with psd-tools when installed, else with psdlite (same calls used by the validators:
    size, len/index/iteration, name, visible, is_group, bbox, left, top, topil, composite)."""
    try:
        from psd_tools import PSDImage
        return PSDImage.open(path), 'psd-tools'
    except ImportError:
        return read(path), 'psdlite'


# ---------------------------------------------------------------- self-test
def _selftest():
    import os, tempfile
    W, H = 300, 400
    bg = Image.new('RGBA', (W, H), (40, 80, 120, 255))
    obj = Image.new('RGBA', (50, 60), (200, 30, 30, 255))
    obj2 = Image.new('RGBA', (30, 30), (0, 0, 0, 0)); obj2.paste((20, 200, 40, 128), (5, 5, 25, 25))
    master = Image.new('RGBA', (W, H), (9, 9, 9, 255))
    tree = [Layer('Layer 0', bg, locked=True),
            Group('GL_01', [Layer('OBJ_001 ✓', obj, 10, 20), Group('OBJ_002', [Layer('OBJ_002_a', obj2, 100, 150)])]),
            Layer('MASTER_REFERENCE', master, visible=False)]
    ok = True
    for ext in ('.psd', '.psb'):
        fd, path = tempfile.mkstemp(suffix=ext); os.close(fd)
        write(path, (W, H), tree)
        d = read(path)
        names = [x.name for x in d.descendants()]
        c = composite(d); exp = Image.new('RGBA', (W, H), (255, 255, 255, 255)); _render(tree, exp)
        same = c.tobytes() == exp.convert('RGB').tobytes()
        res = (d.size == (W, H) and names == ['Layer 0', 'GL_01', 'OBJ_001 ✓', 'OBJ_002', 'OBJ_002_a', 'MASTER_REFERENCE']
               and d.layers[0].locked and not d.layers[-1].visible and d.layers[1].children[0].left == 10 and same)
        try:
            from psd_tools import PSDImage
            p2 = PSDImage.open(path)
            pt = [l.name for l in p2.descendants()] == names and not p2[-1].visible and p2.size == (W, H)
            res = res and pt; extra = f'psd-tools reads it: {pt}'
        except ImportError:
            extra = 'psd-tools not installed (cross-check skipped)'
        print(f'{ext}: {"OK" if res else "FAIL"}  layers={names}  composite_match={same}  {extra}')
        ok = ok and res; os.remove(path)
    return ok

if __name__ == '__main__':
    if '--selftest' in sys.argv: sys.exit(0 if _selftest() else 1)
    if len(sys.argv) > 1:
        d = read(sys.argv[1]); print(f'{sys.argv[1]}: {"PSB" if d.version == 2 else "PSD"} {d.size[0]}x{d.size[1]}')
        def show(items, ind=0):
            for it in reversed(items):
                print('  ' * ind + ('[G] ' if it.is_group() else '    ') + it.name + ('' if it.visible else '  (hidden)') + ('  (locked)' if it.locked else ''))
                if it.is_group(): show(it.children, ind + 1)
        show(d.layers)
    else: print(__doc__)
