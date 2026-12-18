#!/usr/bin/env python3
"""
handwrite.py - produce pages in Barry's handwriting.

  profile  : a "WWC" interview mind map (the format of the sample pages)
  map      : any mind map from a node spec (labels, boxed values, connectors)
  note     : plain handwritten text on a blank page
  notes    : study-notes pages (grid paper, blue/red inks, formulas) from markup

Examples
  python3 handwrite.py profile examples/profile.json -o out.png
  python3 handwrite.py map examples/map.json -o out.svg
  python3 handwrite.py note "Hari ini belajar anatomi" -o note.pdf
  python3 handwrite.py notes examples/notes.txt -o fluida.png
Output format follows the extension: .png, .svg or .pdf (A5 landscape).
"""
import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hand  # noqa: E402

W, H = 900, 634          # canvas = A5 landscape aspect
SIZES = {'big': 22, 'name': 7.6, 'label': 6.6, 'value': 6.2, 'small': 5.4}


# ---------------------------------------------------------------- generic map
def render_map(spec, seed=None, messiness=1.0):
    """spec = {"canvas":[w,h], "nodes":[{id,text,x,y,size,box,parent,wrap,fixed}]}"""
    h = hand.Hand(seed, messiness)
    cw, ch = spec.get('canvas', [W, H])
    nodes = list(spec['nodes'])
    for k, im in enumerate(spec.get('images', [])):   # photos: fixed obstacles, connectable by id
        from PIL import Image
        with Image.open(im['src']) as I:
            _, _, w, hh = hand.fit_image(I, (im['x'], im['y'], im['w'], im['h']))
        nodes.append({'id': im.get('id', f'_img{k}'), 'text': '', 'x': im['x'], 'y': im['y'],
                      'fixed': True, 'parent': im.get('parent'), '_img': (-w / 2 - 2, -hh / 2 - 2, w / 2 + 2, hh / 2 + 2)})
    byid = {n['id']: n for n in nodes}
    for n in nodes:
        if n.get('_img'):
            n['_s'], n['_r'], n['_x'], n['_y'] = [], n['_img'], n['x'], n['y']
            continue
        xh = SIZES.get(n.get('size', 'value'), n.get('size')) if not isinstance(n.get('size'), (int, float)) else n['size']
        xh = xh or SIZES['value']
        strokes, bb = h.block(n['text'], xh, wrap=n.get('wrap'), align=n.get('align', 'left'))
        n['_s'] = strokes
        box = n.get('box', False)
        if box:
            px = xh * (0.9 + abs(h.g(0.4)))
            py = xh * (0.7 + abs(h.g(0.3)))
            n['_r'] = (bb[0] - px, bb[1] - py, bb[2] + px, bb[3] + py)
        else:
            n['_r'] = (bb[0] - 3, bb[1] - 3, bb[2] + 3, bb[3] + 3)
        n['_x'], n['_y'] = n['x'], n['y']

    relax(nodes, byid, cw, ch)

    out = []
    for n in nodes:
        dx, dy = n['_x'], n['_y']
        out += hand.translate(n['_s'], dx, dy)
        if n.get('box'):
            r = n['_r']
            out += hand.translate(h.box(r, n['box'] if isinstance(n['box'], str) else None), dx, dy)
    for ln in spec.get('lines', []):          # free strokes, e.g. blank answer lines
        out.append(h.connector((ln[0], ln[1]), (ln[2], ln[3])))
    # spine parents: one vertical stroke down the parent's left/right side, a tick to each child
    for pn in nodes:
        side = pn.get('spine')
        if not side:
            continue
        kids = [n for n in nodes if n.get('parent') == pn['id']]
        if not kids:
            continue
        pr = abs_rect(pn)
        krs = [abs_rect(k) for k in kids]
        if side == 'left':   # rule runs outside everything, with a stub from the parent
            sx = min([pr[0]] + [r[0] for r in krs]) - 8
            ex = pr[0] - 2
        else:
            sx = max([pr[2]] + [r[2] for r in krs]) + 8
            ex = pr[2] + 2
        ys = [center(r)[1] for r in krs]
        py = center(pr)[1]
        if abs(ex - sx) > 4:
            out.append(h.connector((ex, py), (sx, py)))
        out.append(h.connector((sx, py), (sx + h.g(1), max(ys))))
        for k in kids:
            kr = abs_rect(k)
            ky = center(kr)[1]
            kx = kr[0] - 2 if center(kr)[0] > sx else kr[2] + 2
            out.append(h.connector((sx, ky), (kx, ky)))
    for n in nodes:
        p = n.get('parent')
        if p and p in byid and byid[p].get('spine'):
            continue
        if p and p in byid and n.get('link') == 'elbow':
            a, b = abs_rect(byid[p]), abs_rect(n)
            right = center(b)[0] > center(a)[0]
            ax, ay = (a[2] + 2 if right else a[0] - 2), center(a)[1]
            bx, by = (b[0] - 2 if right else b[2] + 2), center(b)[1]
            mx = n.get('elbow_x', (ax + bx) / 2)
            out += [h.connector((ax, ay), (mx, ay)), h.connector((mx, ay), (mx, by)),
                    h.connector((mx, by), (bx, by))]
            continue
        if p and p in byid:
            a, b = abs_rect(byid[p]), abs_rect(n)
            pa = clip(a, center(b), gap=1.5)
            pb = clip(b, center(a), gap=1.5)
            if math.hypot(pb[0] - pa[0], pb[1] - pa[1]) > 4:
                out.append(h.connector(pa, pb))
    return out, (cw, ch)


def abs_rect(n):
    r = n['_r']
    return (r[0] + n['_x'], r[1] + n['_y'], r[2] + n['_x'], r[3] + n['_y'])


def center(r):
    return ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)


def clip(r, toward, gap=0.0):
    """Point where the ray from rect centre toward `toward` leaves the rect."""
    cx, cy = center(r)
    dx, dy = toward[0] - cx, toward[1] - cy
    if dx == 0 and dy == 0:
        return cx, cy
    hw, hh = (r[2] - r[0]) / 2 + gap, (r[3] - r[1]) / 2 + gap
    t = min(hw / abs(dx) if dx else 1e9, hh / abs(dy) if dy else 1e9)
    return cx + dx * t, cy + dy * t


def depth(n, byid):
    d, p = 0, n.get('parent')
    while p and p in byid and d < 20:
        d += 1
        p = byid[p].get('parent')
    return d


def relax(nodes, byid, cw, ch, iters=60, margin=5):
    """Push overlapping nodes apart; leaves move more than trunk nodes."""
    for n in nodes:
        n['_d'] = depth(n, byid)
    for _ in range(iters):
        moved = False
        for i, a in enumerate(nodes):
            for b in nodes[i + 1:]:
                ra, rb = abs_rect(a), abs_rect(b)
                ox = min(ra[2], rb[2]) - max(ra[0], rb[0]) + margin
                oy = min(ra[3], rb[3]) - max(ra[1], rb[1]) + margin
                if ox <= 0 or oy <= 0:
                    continue
                fa = 0 if a.get('fixed') else (1 + a['_d'])
                fb = 0 if b.get('fixed') else (1 + b['_d'])
                if fa + fb == 0:
                    continue
                wa, wb = fa / (fa + fb), fb / (fa + fb)
                ca, cb = center(ra), center(rb)
                if ox < oy:
                    s = 1 if ca[0] >= cb[0] else -1
                    a['_x'] += s * ox * wa * 0.6
                    b['_x'] -= s * ox * wb * 0.6
                else:
                    s = 1 if ca[1] >= cb[1] else -1
                    a['_y'] += s * oy * wa * 0.6
                    b['_y'] -= s * oy * wb * 0.6
                moved = True
        for n in nodes:  # keep on page
            r = abs_rect(n)
            if r[0] < 8: n['_x'] += 8 - r[0]
            if r[2] > cw - 8: n['_x'] -= r[2] - (cw - 8)
            if r[1] < 8: n['_y'] += 8 - r[1]
            if r[3] > ch - 8: n['_y'] -= r[3] - (ch - 8)
        if not moved:
            break


# ---------------------------------------------------------------- WWC profile
def as_list(v):
    if v is None or v == '':
        return []
    return v if isinstance(v, list) else [v]


def profile_spec(p):
    """Turn profile data into a node spec using the layout of the sample pages."""
    N = []

    def add(id, text, x, y, size='value', box=False, parent=None, wrap=None, fixed=False):
        N.append(dict(id=id, text=str(text), x=x, y=y, size=size, box=box, parent=parent,
                      wrap=wrap, fixed=fixed))

    def fan(prefix, items, parent, x, y, dx, dy, wrap=14):
        for i, t in enumerate(as_list(items)):
            add(f'{prefix}{i}', t, x + dx * i, y + dy * i, box=True, parent=parent, wrap=wrap)

    add('c', f"WWC {p.get('number', '')}".strip(), 462, 286, 'big', box='sides', fixed=True)
    # top: name
    add('nama', 'Nama', 440, 222, 'label', parent='c')
    if p.get('nama'):
        add('nama_v', p['nama'], 455, 180, 'name', box=True, parent='nama', wrap=26)
    add('pgl', 'Nama panggilan', 450, 133, 'label', parent='nama_v' if p.get('nama') else 'nama')
    fan('pgl_v', p.get('panggilan'), 'pgl', 425, 95, 0, 0)
    # right-top: birth place & date
    add('tmp', 'tempat', 585, 208, 'label', parent='c')
    fan('tmp_v', p.get('tempat'), 'tmp', 618, 168, 0, 0)
    add('tgl', 'tanggal', 650, 118, 'label', parent='tmp_v0' if p.get('tempat') else 'tmp')
    fan('tgl_v', p.get('tanggal'), 'tgl', 655, 76, 0, 0)
    add('thn', 'tahun', 718, 120, 'label', parent='tmp_v0' if p.get('tempat') else 'tmp')
    fan('thn_v', p.get('tahun'), 'thn', 735, 76, 0, 0)
    # right: school
    add('sek', 'Asal Sekolah', 612, 248, 'label', parent='c')
    fan('sek_v', p.get('asal_sekolah'), 'sek', 712, 210, 0, 0, wrap=13)
    add('lok', 'lokasi', 762, 158, 'label', parent='sek_v0' if p.get('asal_sekolah') else 'sek')
    fan('lok_v', p.get('lokasi'), 'lok', 830, 122, 0, 0)
    # right: strengths / weaknesses
    add('leb', 'Kelebihan', 600, 282, 'label', parent='c')
    fan('leb_v', p.get('kelebihan'), 'leb', 740, 262, 6, 24, wrap=18)
    add('kek', 'Kekurangan', 612, 326, 'label', parent='c')
    fan('kek_v', p.get('kekurangan'), 'kek', 728, 345, -4, 24, wrap=18)
    # bottom: likes / dislikes
    add('suka', 'disukai', 586, 362, 'label', parent='c')
    fan('suka_v', p.get('disukai'), 'suka', 648, 400, -20, 32)
    add('tsuka', 'tidak\ndisukai', 512, 366, 'label', parent='c')
    fan('tsuka_v', p.get('tidak_disukai'), 'tsuka', 470, 432, 42, 18)
    # bottom: reason -> motivation
    add('als', 'Alasan', 432, 370, 'label', parent='c')
    fan('als_v', p.get('alasan'), 'als', 408, 426, 0, 40)
    add('mot', 'Motivasi', 392, 488, 'label', parent='als_v0' if p.get('alasan') else 'als')
    fan('mot_v', p.get('motivasi'), 'mot', 400, 552, 0, 40, wrap=16)
    # bottom-left: admission -> feelings
    add('jlr', 'Jalur\nmasuk', 318, 362, 'label', parent='c')
    fan('jlr_v', p.get('jalur_masuk'), 'jlr', 255, 418, 0, 30)
    add('per', 'Perasaan', 200, 472, 'label', parent='jlr_v0' if p.get('jalur_masuk') else 'jlr')
    fan('per_v', p.get('perasaan'), 'per', 160, 525, 42, 30, wrap=16)
    # left: expectation, experience -> solution
    add('eks', 'ekspektasi', 288, 318, 'label', parent='c')
    fan('eks_v', p.get('ekspektasi'), 'eks', 170, 335, 0, 30, wrap=16)
    add('pgm', 'Pengalaman', 300, 270, 'label', parent='c')
    fan('pgm_v', p.get('pengalaman'), 'pgm', 215, 222, 0, 34, wrap=14)
    add('sol', 'Solusi', 105, 200, 'label', parent='pgm_v0' if p.get('pengalaman') else 'pgm')
    fan('sol_v', p.get('solusi'), 'sol', 60, 255, 0, 34, wrap=12)
    # top-left: hopes for self / for the cohort
    add('hrp', 'Harapan', 272, 190, 'label', parent='c')
    add('diri', 'Diri', 215, 152, 'label', parent='hrp')
    fan('diri_v', p.get('harapan_diri'), 'diri', 120, 120, 55, -12, wrap=12)
    add('akt', 'Angkatan', 312, 140, 'label', parent='hrp')
    fan('akt_v', p.get('harapan_angkatan'), 'akt', 290, 92, 52, -6, wrap=12)
    # any extra branches: {"label": [values]}
    extra = p.get('extra', {})
    slots = [(150, 410), (90, 170), (790, 420), (800, 560)]
    for k, (lab, vals) in enumerate(extra.items()):
        x, y = slots[k % len(slots)]
        add(f'x{k}', lab, x, y, 'label', parent='c')
        fan(f'x{k}_v', vals, f'x{k}', x, y + 40, 20, 30)
    return {'canvas': [W, H], 'nodes': N}


# ---------------------------------------------------------------- note page
def render_note(text, seed=None, messiness=1.0, xh=8.0, ruled=False):
    h = hand.Hand(seed, messiness)
    left, top, right = 50, 60, W - 50
    lh = xh * 4.2
    out = []
    y = top
    for para in text.split('\n'):
        words = para.split(' ')
        line = ''
        for w in words + [None]:
            trial = (line + ' ' + w).strip() if w is not None else None
            if w is not None:
                s, wd = hand.Hand(0, messiness).line(trial, xh)
                if wd < right - left or not line:
                    line = trial
                    continue
            s, wd = h.line(line, xh, uphill=0.01 + h.g(0.008))
            out += hand.translate(s, left + abs(h.g(4)), y)
            y += lh
            line = w or ''
        if not para:
            y += lh * 0.5
    if ruled:
        out = [[(30, yy), (W - 30, yy)] for yy in range(top + 6, H - 20, int(lh))] + out
    return out, (W, max(H, int(y + 40)))


# ---------------------------------------------------------------- CLI
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('mode', choices=['profile', 'map', 'note', 'notes'])
    ap.add_argument('input', help='JSON file (profile/map) or text / text file (note)')
    ap.add_argument('-o', '--out', required=True, help='output .png / .svg / .pdf')
    ap.add_argument('--seed', type=int, default=None, help='same seed = same page')
    ap.add_argument('--messiness', type=float, default=1.0, help='0.5 neat .. 1 samples .. 1.5 rushed')
    ap.add_argument('--pen', type=float, default=1.6, help='stroke width in canvas units')
    ap.add_argument('--ruled', action='store_true', help='note mode: draw faint ruled lines')
    a = ap.parse_args()

    if a.mode == 'notes':
        import notes
        src = open(a.input).read() if os.path.isfile(a.input) else a.input
        for f in notes.save_pages(notes.render_notes(src, a.seed, a.messiness), a.out, a.pen if a.pen != 1.6 else 1.7):
            print(f'wrote {f}')
        return
    if a.mode == 'note':
        text = open(a.input).read() if os.path.isfile(a.input) else a.input
        strokes, (w, hgt) = render_note(text, a.seed, a.messiness, ruled=a.ruled)
    else:
        data = json.load(open(a.input))
        spec = profile_spec(data) if a.mode == 'profile' else data
        images = spec.get('images', [])
        base = os.path.dirname(os.path.abspath(a.input))
        for im in images:
            if not os.path.isabs(im['src']):
                im['src'] = os.path.join(base, im['src'])
        strokes, (w, hgt) = render_map(spec, a.seed, a.messiness)
        hand.save(strokes, a.out, w, hgt, a.pen, images)
        print(f'wrote {a.out}')
        return
    hand.save(strokes, a.out, w, hgt, a.pen)
    print(f'wrote {a.out}')


if __name__ == '__main__':
    main()
