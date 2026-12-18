"""
hand.py - stroke-based renderer that imitates Barry's Goodnotes handwriting.

Everything is drawn as single monoline pen strokes (lists of points), so the
output looks like a stylus trace rather than a typed font.  Coordinates are in
"canvas units" (default canvas 900 x 634, the aspect of an A5-landscape page).

Glyph space: baseline y=0, x-height y=1, caps/ascenders ~1.55-1.65,
descenders ~-0.65.  y points UP in glyph space, DOWN on the canvas.
"""
import math
import random

# ---------------------------------------------------------------------------
# Glyphs: char -> (advance_width, [stroke, stroke, ...]); stroke = [(x, y), ...]
# Shapes encode the writer's quirks (see reference/style-guide.md):
#   k = "l" + detached "<"  (reads like "lc"), open single-storey a,
#   g/y share an open descender, d = bowl + separate tall stem ("cl"),
#   s is small and 3-like, i/j dots are short dashes.
# ---------------------------------------------------------------------------
G = {
    # lowercase -------------------------------------------------------------
    'a': (0.85, [[(0.72, 0.82), (0.42, 1.0), (0.06, 0.62), (0.1, 0.12), (0.42, 0.0), (0.72, 0.32)],
                 [(0.74, 1.0), (0.76, 0.0)]]),
    'b': (0.8, [[(0.06, 1.62), (0.05, 0.0)],
                [(0.06, 0.6), (0.4, 0.97), (0.74, 0.55), (0.46, 0.02), (0.06, 0.1)]]),
    'c': (0.72, [[(0.68, 0.84), (0.36, 1.0), (0.05, 0.55), (0.3, 0.0), (0.68, 0.14)]]),
    'd': (0.78, [[(0.52, 0.8), (0.3, 1.0), (0.02, 0.52), (0.24, 0.0), (0.52, 0.28)],
                 [(0.64, 1.66), (0.62, 0.0)]]),
    'e': (0.74, [[(0.1, 0.5), (0.64, 0.62), (0.44, 1.0), (0.06, 0.62), (0.24, 0.0), (0.7, 0.14)]]),
    'f': (0.6, [[(0.66, 1.52), (0.44, 1.66), (0.26, 1.32), (0.22, 0.0)],
                [(0.0, 0.95), (0.52, 1.0)]]),
    'g': (0.8, [[(0.64, 0.84), (0.36, 1.0), (0.05, 0.62), (0.26, 0.16), (0.64, 0.4)],
                [(0.68, 1.0), (0.66, -0.4), (0.4, -0.66), (0.04, -0.44)]]),
    'h': (0.76, [[(0.06, 1.62), (0.05, 0.0)],
                 [(0.06, 0.6), (0.36, 1.0), (0.66, 0.74), (0.66, 0.0)]]),
    'i': (0.34, [[(0.15, 0.96), (0.13, 0.0)], 'DOT']),
    'j': (0.44, [[(0.34, 0.96), (0.32, -0.42), (0.14, -0.66), (-0.1, -0.5)], 'DOT']),
    'k': (0.74, [[(0.06, 1.62), (0.05, 0.0)],
                 [(0.62, 0.96), (0.3, 0.5), (0.66, 0.0)]]),
    'l': (0.3, [[(0.12, 1.66), (0.1, 0.0)]]),
    'm': (1.05, [[(0.05, 1.0), (0.05, 0.0)],
                 [(0.05, 0.68), (0.3, 1.0), (0.5, 0.7), (0.5, 0.0)],
                 [(0.5, 0.7), (0.75, 1.0), (0.96, 0.7), (0.96, 0.0)]]),
    'n': (0.76, [[(0.05, 1.0), (0.05, 0.0)],
                 [(0.05, 0.64), (0.36, 1.0), (0.66, 0.7), (0.66, 0.0)]]),
    'o': (0.76, [[(0.42, 1.0), (0.05, 0.55), (0.34, 0.0), (0.7, 0.45), (0.46, 1.0), (0.28, 0.94)]]),
    'p': (0.76, [[(0.05, 1.0), (0.05, -0.66)],
                 [(0.05, 0.74), (0.4, 1.0), (0.7, 0.55), (0.4, 0.04), (0.05, 0.2)]]),
    'q': (0.82, [[(0.64, 0.84), (0.36, 1.0), (0.05, 0.6), (0.26, 0.04), (0.64, 0.3)],
                 [(0.66, 1.0), (0.66, -0.66), (0.82, -0.5)]]),
    'r': (0.56, [[(0.05, 1.0), (0.05, 0.0)],
                 [(0.05, 0.6), (0.3, 0.96), (0.56, 0.9)]]),
    's': (0.62, [[(0.58, 0.9), (0.3, 1.0), (0.08, 0.76), (0.34, 0.5), (0.58, 0.26), (0.34, 0.0), (0.0, 0.1)]]),
    't': (0.56, [[(0.26, 1.46), (0.25, 0.12), (0.46, 0.0)],
                 [(0.0, 0.94), (0.56, 1.0)]]),
    'u': (0.76, [[(0.05, 1.0), (0.05, 0.3), (0.3, 0.0), (0.62, 0.3)],
                 [(0.66, 1.0), (0.66, 0.0)]]),
    'v': (0.68, [[(0.0, 1.0), (0.08, 0.25), (0.34, 0.0), (0.6, 0.25), (0.68, 1.0)]]),
    'w': (0.96, [[(0.0, 1.0), (0.06, 0.2), (0.22, 0.0), (0.4, 0.3), (0.48, 0.8), (0.56, 0.3), (0.74, 0.0), (0.9, 0.2), (0.96, 1.0)]]),
    'x': (0.62, [[(0.0, 1.0), (0.62, 0.0)], [(0.62, 1.0), (0.0, 0.0)]]),
    'y': (0.72, [[(0.0, 1.0), (0.1, 0.34), (0.36, 0.1), (0.6, 0.36)],
                 [(0.62, 1.0), (0.6, -0.4), (0.34, -0.66), (0.04, -0.44)]]),
    'z': (0.66, [[(0.0, 1.0), (0.62, 1.0), (0.0, 0.0), (0.66, 0.0)]]),
    # uppercase -------------------------------------------------------------
    'A': (0.86, [[(0.0, 0.0), (0.42, 1.56), (0.84, 0.0)], [(0.18, 0.6), (0.66, 0.62)]]),
    'B': (0.76, [[(0.05, 1.56), (0.05, 0.0)],
                 [(0.05, 1.56), (0.5, 1.5), (0.6, 1.16), (0.05, 0.8)],
                 [(0.05, 0.8), (0.66, 0.6), (0.6, 0.1), (0.05, 0.0)]]),
    'C': (0.9, [[(0.8, 1.3), (0.46, 1.56), (0.05, 0.8), (0.4, 0.0), (0.86, 0.26)]]),
    'D': (0.86, [[(0.05, 1.56), (0.05, 0.0)],
                 [(0.05, 1.56), (0.6, 1.3), (0.8, 0.75), (0.55, 0.15), (0.05, 0.0)]]),
    'E': (0.76, [[(0.66, 1.56), (0.05, 1.56), (0.05, 0.0), (0.72, 0.0)], [(0.05, 0.8), (0.56, 0.8)]]),
    'F': (0.7, [[(0.66, 1.56), (0.05, 1.56), (0.05, 0.0)], [(0.05, 0.8), (0.5, 0.8)]]),
    'G': (0.9, [[(0.8, 1.3), (0.46, 1.56), (0.05, 0.8), (0.4, 0.0), (0.8, 0.3), (0.8, 0.7), (0.5, 0.7)]]),
    'H': (0.86, [[(0.05, 1.56), (0.05, 0.0)], [(0.76, 1.56), (0.76, 0.0)], [(0.05, 0.8), (0.76, 0.8)]]),
    'I': (0.34, [[(0.16, 1.56), (0.15, 0.0)]]),
    'J': (0.7, [[(0.6, 1.56), (0.6, 0.3), (0.35, 0.0), (0.05, 0.2)]]),
    'K': (0.8, [[(0.05, 1.56), (0.05, 0.0)], [(0.7, 1.5), (0.22, 0.76), (0.76, 0.0)]]),
    'L': (0.66, [[(0.05, 1.56), (0.05, 0.0), (0.62, 0.0)]]),
    'M': (1.0, [[(0.05, 0.0), (0.08, 1.56), (0.46, 0.5), (0.86, 1.56), (0.9, 0.0)]]),
    'N': (0.86, [[(0.05, 0.0), (0.05, 1.56), (0.76, 0.0), (0.76, 1.56)]]),
    'O': (0.9, [[(0.46, 1.56), (0.05, 0.8), (0.4, 0.0), (0.86, 0.76), (0.52, 1.56), (0.34, 1.5)]]),
    'P': (0.72, [[(0.05, 0.0), (0.05, 1.56), (0.56, 1.46), (0.66, 1.06), (0.05, 0.76)]]),
    'Q': (0.96, [[(0.46, 1.56), (0.05, 0.8), (0.4, 0.0), (0.86, 0.76), (0.52, 1.56), (0.34, 1.5)],
                 [(0.52, 0.36), (0.94, -0.06)]]),
    'R': (0.78, [[(0.05, 0.0), (0.05, 1.56), (0.56, 1.46), (0.66, 1.06), (0.05, 0.76)],
                 [(0.3, 0.76), (0.72, 0.0)]]),
    'S': (0.76, [[(0.7, 1.36), (0.4, 1.56), (0.08, 1.2), (0.4, 0.8), (0.7, 0.4), (0.4, 0.0), (0.0, 0.2)]]),
    'T': (0.82, [[(0.0, 1.56), (0.82, 1.56)], [(0.41, 1.56), (0.4, 0.0)]]),
    'U': (0.86, [[(0.05, 1.56), (0.05, 0.36), (0.4, 0.0), (0.76, 0.36), (0.76, 1.56)]]),
    'V': (0.8, [[(0.0, 1.56), (0.4, 0.0), (0.8, 1.56)]]),
    'W': (1.2, [[(0.0, 1.56), (0.1, 0.25), (0.28, 0.0), (0.45, 0.35), (0.6, 1.1),
                 (0.72, 0.3), (0.9, 0.0), (1.06, 0.3), (1.2, 1.56)]]),
    'X': (0.8, [[(0.0, 1.56), (0.8, 0.0)], [(0.8, 1.56), (0.0, 0.0)]]),
    'Y': (0.8, [[(0.0, 1.56), (0.4, 0.8)], [(0.8, 1.56), (0.4, 0.8), (0.4, 0.0)]]),
    'Z': (0.8, [[(0.02, 1.56), (0.76, 1.56), (0.0, 0.0), (0.8, 0.0)]]),
    # digits ----------------------------------------------------------------
    '0': (0.74, [[(0.38, 1.56), (0.04, 0.8), (0.34, 0.0), (0.7, 0.76), (0.42, 1.56), (0.3, 1.5)]]),
    '1': (0.46, [[(0.08, 1.22), (0.3, 1.56), (0.3, 0.0)]]),
    '2': (0.72, [[(0.05, 1.22), (0.36, 1.56), (0.66, 1.2), (0.0, 0.0), (0.72, 0.02)]]),
    '3': (0.7, [[(0.05, 1.4), (0.4, 1.56), (0.62, 1.2), (0.26, 0.85), (0.66, 0.45), (0.36, 0.0), (0.0, 0.15)]]),
    '4': (0.8, [[(0.46, 1.56), (0.0, 0.5), (0.78, 0.52)], [(0.58, 1.12), (0.56, 0.0)]]),
    '5': (0.72, [[(0.66, 1.56), (0.12, 1.56), (0.06, 0.92), (0.46, 1.0), (0.66, 0.5), (0.36, 0.0), (0.0, 0.15)]]),
    '6': (0.72, [[(0.6, 1.56), (0.1, 0.7), (0.3, 0.0), (0.62, 0.35), (0.36, 0.76), (0.08, 0.46)]]),
    '7': (0.72, [[(0.0, 1.56), (0.72, 1.56), (0.24, 0.0)]]),
    '8': (0.72, [[(0.6, 1.36), (0.36, 1.56), (0.1, 1.24), (0.62, 0.42), (0.36, 0.0), (0.08, 0.4), (0.62, 1.2), (0.5, 1.5)]]),
    '9': (0.72, [[(0.62, 1.22), (0.32, 1.56), (0.05, 1.16), (0.34, 0.84), (0.64, 1.26), (0.6, 0.0)]]),
    # punctuation -----------------------------------------------------------
    '.': (0.28, [[(0.1, 0.02), (0.16, 0.06)]]),
    ',': (0.3, [[(0.16, 0.1), (0.08, -0.3)]]),
    '-': (0.5, [[(0.04, 0.55), (0.46, 0.6)]]),
    '_': (0.7, [[(0.0, -0.1), (0.7, -0.08)]]),
    ':': (0.3, [[(0.12, 0.92), (0.16, 0.96)], [(0.1, 0.04), (0.14, 0.08)]]),
    ';': (0.3, [[(0.14, 0.92), (0.18, 0.96)], [(0.16, 0.1), (0.08, -0.3)]]),
    '/': (0.6, [[(0.0, -0.1), (0.6, 1.6)]]),
    '(': (0.4, [[(0.36, 1.66), (0.06, 0.6), (0.34, -0.5)]]),
    ')': (0.4, [[(0.04, 1.66), (0.34, 0.6), (0.06, -0.5)]]),
    '[': (0.4, [[(0.36, 1.66), (0.06, 1.66), (0.06, -0.5), (0.36, -0.5)]]),
    ']': (0.4, [[(0.04, 1.66), (0.34, 1.66), (0.34, -0.5), (0.04, -0.5)]]),
    '!': (0.3, [[(0.14, 1.56), (0.12, 0.4)], [(0.12, 0.02), (0.16, 0.06)]]),
    '?': (0.66, [[(0.05, 1.26), (0.32, 1.56), (0.6, 1.2), (0.3, 0.8), (0.3, 0.4)], [(0.3, 0.02), (0.34, 0.06)]]),
    "'": (0.24, [[(0.12, 1.6), (0.1, 1.2)]]),
    '"': (0.4, [[(0.1, 1.6), (0.08, 1.2)], [(0.3, 1.6), (0.28, 1.2)]]),
    '&': (0.86, [[(0.84, 0.0), (0.2, 1.1), (0.36, 1.56), (0.56, 1.2), (0.06, 0.4), (0.3, 0.0), (0.76, 0.6)]]),
    '+': (0.7, [[(0.05, 0.6), (0.65, 0.62)], [(0.35, 0.95), (0.34, 0.25)]]),
    '=': (0.7, [[(0.05, 0.8), (0.65, 0.82)], [(0.05, 0.4), (0.65, 0.42)]]),
    '%': (0.9, [[(0.0, 0.0), (0.9, 1.56)], [(0.2, 1.56), (0.02, 1.2), (0.3, 1.1), (0.2, 1.56)],
                [(0.7, 0.46), (0.56, 0.1), (0.88, 0.04), (0.7, 0.46)]]),
    '#': (0.86, [[(0.3, 1.4), (0.2, 0.0)], [(0.66, 1.4), (0.56, 0.0)], [(0.0, 0.95), (0.86, 0.98)], [(0.0, 0.45), (0.86, 0.48)]]),
    '*': (0.6, [[(0.3, 1.5), (0.3, 0.8)], [(0.0, 1.3), (0.6, 1.0)], [(0.6, 1.3), (0.0, 1.0)]]),
    '<': (0.6, [[(0.56, 1.0), (0.04, 0.5), (0.56, 0.0)]]),
    '>': (0.6, [[(0.04, 1.0), (0.56, 0.5), (0.04, 0.0)]]),
    '~': (0.8, [[(0.0, 0.5), (0.2, 0.68), (0.4, 0.55), (0.6, 0.45), (0.8, 0.62)]]),
    '•': (0.36, [[(0.1, 0.5), (0.2, 0.62), (0.26, 0.48), (0.12, 0.44), (0.16, 0.56)]]),
    '@': (1.0, [[(0.66, 0.4), (0.6, 0.9), (0.3, 0.8), (0.34, 0.3), (0.66, 0.4), (0.9, 0.6), (0.6, 1.3), (0.1, 1.0), (0.2, 0.0), (0.8, 0.0)]]),
}
# accented / fallback mappings
ALIASES = {'×': 'x', '·': '.', '−': '-', '’': "'", '‘': "'", '“': '"', '”': '"', '–': '-', '—': '-', 'é': 'e', 'è': 'e', 'á': 'a', 'à': 'a',
           'ó': 'o', 'ú': 'u', 'í': 'i', 'ñ': 'n', 'ç': 'c'}

SPACE = 0.85


def catmull(points, steps=7):
    """Centripetal-ish Catmull-Rom through points; returns dense polyline."""
    if len(points) < 2:
        return list(points)
    if len(points) == 2:
        (x0, y0), (x1, y1) = points
        return [(x0 + (x1 - x0) * t / 6, y0 + (y1 - y0) * t / 6) for t in range(7)]
    pts = [points[0]] + list(points) + [points[-1]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for s in range(steps):
            t = s / steps
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                       (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                       (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    out.append(points[-1])
    return out


def bbox_of(strokes):
    xs = [p[0] for s in strokes for p in s]
    ys = [p[1] for s in strokes for p in s]
    if not xs:
        return (0, 0, 0, 0)
    return (min(xs), min(ys), max(xs), max(ys))


def translate(strokes, dx, dy):
    out = []
    for s in strokes:
        t = [(x + dx, y + dy) for x, y in s]
        out.append(Ink(t, s.color, s.weight) if isinstance(s, Ink) else t)
    return out


class Hand:
    """Holds the random state and the style parameters of the writer."""

    def __init__(self, seed=None, messiness=1.0):
        self.r = random.Random(seed)
        self.m = messiness  # 0 = neat, 1 = like the samples, 1.5 = rushed
        self.wide = 1.15    # letters are broad and round
        self.gap = 0.24     # loose letter spacing: letters rarely touch

    def g(self, sigma):
        return self.r.gauss(0, sigma * self.m)

    # ---------------------------------------------------------------- words
    def word(self, text, xh):
        """Strokes for one word with its left baseline at (0,0), canvas coords (y down)."""
        strokes = []
        x = 0.0
        shear = 0.04 + self.g(0.05)          # mostly upright, tiny right lean
        n = len(text)
        for i, ch in enumerate(text):
            ch = ALIASES.get(ch, ch)
            if ch not in G:
                ch = ch.lower() if ch.lower() in G else '?'
            adv, gstrokes = G[ch]
            # long words get squeezed toward the end (runs out of room)
            squeeze = 1.0
            if n > 8 and i > n * 0.55:
                squeeze = 1.0 - 0.18 * (i - n * 0.55) / (n * 0.45) * self.m
            sc = (1.0 + self.g(0.09)) * squeeze
            base = self.g(0.08)
            gshear = shear + self.g(0.04)
            for st in gstrokes:
                if st == 'DOT':
                    dx = 0.1 + abs(self.g(0.1))
                    y0 = 1.32 + self.g(0.08)
                    pts = [(0.12 + dx, y0), (0.24 + dx + self.g(0.04), y0 + 0.06 + self.g(0.04))]
                else:
                    pts = [(px * self.wide + self.g(0.06), py + self.g(0.06)) for px, py in st]
                dense = catmull(pts)
                strokes.append([(x + (px + py * gshear) * sc * xh, -(py * sc + base) * xh) for px, py in dense])
            x += (adv * self.wide * sc + self.gap + self.g(0.06)) * xh
        return strokes, x

    def line(self, text, xh, uphill=None):
        """One line of words, baseline starting at (0,0). Returns strokes, width."""
        if uphill is None:
            uphill = 0.035 + self.g(0.03)    # writer drifts uphill to the right
        strokes, x = [], 0.0
        for w in text.split(' '):
            if not w:
                x += SPACE * xh
                continue
            ws, wwidth = self.word(w, xh)
            ang = -(uphill + self.g(0.025))
            ca, sa = math.cos(ang), math.sin(ang)
            ox, oy = x, -math.sin(uphill) * x
            strokes += [[(ox + px * ca - py * sa, oy + px * sa + py * ca) for px, py in s] for s in ws]
            x += wwidth + (SPACE + self.g(0.08)) * xh
        return strokes, x

    def block(self, text, xh, wrap=None, align='left'):
        """Multi-line text centred on (0,0). '\\n' forces breaks; wrap = max chars per line."""
        lines = []
        for para in text.split('\n'):
            if wrap and len(para) > wrap:
                cur = ''
                for w in para.split():
                    if cur and len(cur) + 1 + len(w) > wrap:
                        lines.append(cur)
                        cur = w
                    else:
                        cur = (cur + ' ' + w).strip()
                lines.append(cur)
            else:
                lines.append(para)
        strokes = []
        lh = xh * (2.85 + self.g(0.08))
        rendered = []
        up = 0.014 + self.g(0.006) if len(lines) > 1 else None   # lines of one block share a gentle slope
        for i, ln in enumerate(lines):
            s, w = self.line(ln, xh, uphill=None if up is None else up + self.g(0.003))
            rendered.append((s, w))
        maxw = max((w for _, w in rendered), default=0)
        for i, (s, w) in enumerate(rendered):
            if align == 'center':
                dx = (maxw - w) / 2
            else:
                dx = abs(self.g(0.4)) * xh * (1 if i else 0)
            strokes += translate(s, dx, i * lh)
        if not strokes:
            return [], (0, 0, 0, 0)
        x0, y0, x1, y1 = bbox_of(strokes)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        strokes = translate(strokes, -cx, -cy)
        return strokes, bbox_of(strokes)

    # ---------------------------------------------------------------- boxes
    def box(self, rect, style=None):
        """Hand-drawn box around rect=(x0,y0,x1,y1). Corners overshoot, rarely closes cleanly."""
        x0, y0, x1, y1 = rect
        w, h = x1 - x0, y1 - y0
        if style in (None, True, 'auto'):
            style = self.r.choices(['sides', 'two', 'loop', 'blob'], [0.3, 0.3, 0.2, 0.2])[0]
        j = lambda s=1.0: self.g(0.12 * min(h, 30) * s)
        # slightly skewed quadrilateral (top edge tends to rise to the right)
        tilt = self.g(0.04) * w
        TL = (x0 + j(), y0 + j() + tilt * 0.5)
        TR = (x1 + j(), y0 + j() - tilt * 0.5)
        BR = (x1 + j(), y1 + j() - tilt * 0.3)
        BL = (x0 + j(), y1 + j() + tilt * 0.3)

        def edge(a, b, over_a=0.0, over_b=0.0, bow=0.0):
            ax, ay = a
            bx, by = b
            L = math.hypot(bx - ax, by - ay) or 1
            ux, uy = (bx - ax) / L, (by - ay) / L
            a2 = (ax - ux * over_a, ay - uy * over_a)
            b2 = (bx + ux * over_b, by + uy * over_b)
            mid = ((ax + bx) / 2 - uy * bow, (ay + by) / 2 + ux * bow)
            return [a2, mid, b2]

        ov = lambda: abs(self.g(0.25 * min(h, 28))) if self.r.random() < 0.6 else 0.0
        bow = lambda: self.g(0.06 * min(h, 30))
        if style == 'sides':
            return [catmull(edge(TL, TR, ov(), ov(), bow())), catmull(edge(TR, BR, ov(), ov(), bow())),
                    catmull(edge(BR, BL, ov(), ov(), bow())), catmull(edge(BL, TL, ov(), ov(), bow()))]
        if style == 'two':
            s1 = edge(TL, TR, ov(), 0, bow())[:-1] + edge(TR, BR, 0, ov(), bow())
            s2 = edge(TL, BL, ov(), 0, bow())[:-1] + edge(BL, BR, 0, ov(), bow())
            return [catmull(s1, 5), catmull(s2, 5)]
        if style == 'loop':
            pts = [TL, ((TL[0] + TR[0]) / 2, (TL[1] + TR[1]) / 2 + bow()), TR,
                   ((TR[0] + BR[0]) / 2 + bow(), (TR[1] + BR[1]) / 2), BR,
                   ((BR[0] + BL[0]) / 2, (BR[1] + BL[1]) / 2 + bow()), BL,
                   ((BL[0] + TL[0]) / 2 + bow(), (BL[1] + TL[1]) / 2)]
            end = (TL[0] + (TR[0] - TL[0]) * 0.12 + j(), TL[1] + j())
            return [catmull(pts + [end], 4)]
        # blob: rounded, puffy outline
        r = min(h * 0.45, w * 0.3)
        pts = []
        for k, (cx, cy, a0) in enumerate([(x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                                          (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)]):
            for d in (0, 45, 90):
                a = math.radians(a0 + d)
                pts.append((cx + math.cos(a) * r + j(0.8), cy + math.sin(a) * r + j(0.8)))
        pts.append((pts[0][0] + w * 0.08, pts[0][1] + j()))
        return [catmull(pts, 4)]

    # ---------------------------------------------------------------- lines
    def connector(self, a, b):
        """Single quick pen stroke from a to b with a slight bend."""
        (ax, ay), (bx, by) = a, b
        L = math.hypot(bx - ax, by - ay) or 1
        nx, ny = -(by - ay) / L, (bx - ax) / L
        bend = self.g(0.045) * L
        t = 0.5 + self.g(0.1)
        mid = (ax + (bx - ax) * t + nx * bend, ay + (by - ay) * t + ny * bend)
        pts = [(ax + self.g(1), ay + self.g(1)), mid, (bx + self.g(1), by + self.g(1))]
        return catmull(pts, 10)


# ---------------------------------------------------------------- output

# Goodnotes inks seen in the notes, and the cream grid paper
INKS = {'black': (17, 17, 17), 'blue': (0, 122, 255), 'red': (210, 0, 0)}
PAPER = {'white': {'bg': (255, 255, 255)},
         'grid': {'bg': (248, 247, 234), 'line': (209, 211, 212), 'step': 24.4}}


class Ink(list):
    """A stroke (list of points) that remembers its ink colour and pen width factor."""
    def __init__(self, pts, color='black', weight=1.0):
        super().__init__(pts)
        self.color, self.weight = color, weight


def ink(strokes, color='black', weight=1.0):
    return [Ink(s, color, weight) for s in strokes]


def _rgb(c):
    return INKS.get(c, c) if isinstance(c, str) else c


def to_svg(strokes, width, height, pen=1.6, color='#111', paper='white'):
    pp = PAPER.get(paper, PAPER['white'])
    bg = 'rgb(%d,%d,%d)' % pp['bg']
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
             f'viewBox="0 0 {width} {height}"><rect width="100%" height="100%" fill="{bg}"/>']
    if 'line' in pp:
        lc = 'rgb(%d,%d,%d)' % pp['line']
        st = pp['step']
        g = [f'<path d="M{x:.1f},0 V{height}"/>' for x in _steps(st, width)]
        g += [f'<path d="M0,{y:.1f} H{width}"/>' for y in _steps(st, height)]
        parts.append(f'<g stroke="{lc}" stroke-width="0.6">' + ''.join(g) + '</g>')
    parts.append(f'<g fill="none" stroke-width="{pen}" stroke-linecap="round" stroke-linejoin="round">')
    for s in strokes:
        if len(s) < 2:
            continue
        c = 'rgb(%d,%d,%d)' % _rgb(getattr(s, 'color', color if color != '#111' else 'black'))
        w = pen * getattr(s, 'weight', 1.0)
        d = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in s)
        parts.append(f'<path stroke="{c}" stroke-width="{w:.2f}" d="{d}"/>')
    parts.append('</g></svg>')
    return '\n'.join(parts)


def _steps(step, upto):
    v, out = step, []
    while v < upto:
        out.append(v)
        v += step
    return out


def to_image(strokes, width, height, pen=1.6, scale=3, color=(17, 17, 17), paper='white'):
    from PIL import Image, ImageDraw
    ss = scale * 2
    pp = PAPER.get(paper, PAPER['white'])
    img = Image.new('RGB', (int(width * ss), int(height * ss)), pp['bg'])
    d = ImageDraw.Draw(img)
    if 'line' in pp:
        lw = max(1, int(0.6 * ss))
        for x in _steps(pp['step'], width):
            d.line([(x * ss, 0), (x * ss, height * ss)], fill=pp['line'], width=lw)
        for y in _steps(pp['step'], height):
            d.line([(0, y * ss), (width * ss, y * ss)], fill=pp['line'], width=lw)
    for s in strokes:
        if len(s) < 2:
            continue
        c = _rgb(getattr(s, 'color', color))
        pw = max(1, int(round(pen * getattr(s, 'weight', 1.0) * ss)))
        pts = [(x * ss, y * ss) for x, y in s]
        d.line(pts, fill=c, width=pw, joint='curve')
        r = pw / 2
        for (x, y) in (pts[0], pts[-1]):
            d.ellipse((x - r, y - r, x + r, y + r), fill=c)
    return img.resize((int(width * scale), int(height * scale)), Image.LANCZOS)


def fit_image(img, box):
    """Scale img to fit inside box=(cx, cy, w, h) keeping aspect; returns (img, x0, y0, w, h)."""
    cx, cy, bw, bh = box
    r = min(bw / img.width, bh / img.height)
    w, h = img.width * r, img.height * r
    return x0_y0(cx, cy, w, h)


def x0_y0(cx, cy, w, h):
    return cx - w / 2, cy - h / 2, w, h


def save(strokes, path, width, height, pen=1.6, images=(), paper='white'):
    """Save as .svg, .png or .pdf (A5 landscape page for pdf).
    images: [{"src": path, "x": cx, "y": cy, "w": max_w, "h": max_h}] pasted under the ink."""
    if path.endswith('.svg'):
        svg = to_svg(strokes, width, height, pen, paper=paper)
        if images:
            import base64
            from PIL import Image
            tags = []
            for im in images:
                with Image.open(im['src']) as I:
                    x, y, w, h = fit_image(I, (im['x'], im['y'], im['w'], im['h']))
                ext = 'png' if im['src'].lower().endswith('png') else 'jpeg'
                b64 = base64.b64encode(open(im['src'], 'rb').read()).decode()
                tags.append(f'<image x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
                            f'href="data:image/{ext};base64,{b64}"/>')
            svg = svg.replace('<g fill="none"', '\n'.join(tags) + '<g fill="none"', 1)
        with open(path, 'w') as f:
            f.write(svg)
        return
    scale = 3.5 * 900 / width if path.endswith('.pdf') else 3 * 900 / width
    img = to_image(strokes, width, height, pen, scale=scale, paper=paper)
    if images:
        from PIL import Image
        for im in images:
            with Image.open(im['src']) as I:
                x, y, w, h = fit_image(I, (im['x'], im['y'], im['w'], im['h']))
                ph = I.convert('RGB').resize((int(w * scale), int(h * scale)), Image.LANCZOS)
            img.paste(ph, (int(x * scale), int(y * scale)))
    if path.endswith('.pdf'):
        dpi = img.size[0] / (595.28 / 72) if width >= height else img.size[0] / (419.53 / 72)
        img.save(path, 'PDF', resolution=dpi)
    else:
        img.save(path)
