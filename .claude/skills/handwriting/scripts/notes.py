"""
notes.py - Barry's study-notes pages (learned from the "IPA 2" Goodnotes notebook).

Cream grid paper, portrait, three inks (black body, iOS-blue definitions,
red formulas/numbering), big titles, underlined headings, clouds and boxes
around key formulas, fractions, sub/superscripts and two-column pages.

Markup (one block per line):
  # TITLE             huge black title            #! TITLE   + red underline
  ## I Massa Jenis    red section heading         ##! ...    + red underline
  ### 1. Teori ...    blue sub-heading, red underline
  * text              red asterisk bullet
  - text              dash item
  > text              hooked arrow  (consequence / explanation)
  [[ P = {m|V} ]]     key formula, red, in a blue box     [[! ...]] red box
  (( P = {m|V} ))     key formula, red, in a red scribbled cloud
  ---                 red rule across the column
  |||                 start the next column (page gets a vertical divider)
  ===                 new page
  plain text          black body text; leading spaces indent
Inline:
  {b:text} {r:text} {k:text}   blue / red / black ink
  {num|den}                    stacked fraction
  H_2O  m^3  P_{tot}           subscript / superscript
  ->                           drawn as an arrow
"""
import math
import re

import hand

W, H = 700, 905          # Goodnotes portrait page (455 x 588 pt) in canvas units
MARGIN = 30
SIZES = {'title': 30, 'h2': 11.5, 'h3': 10, 'body': 8.2, 'formula': 9.5}
WEIGHT = {'title': 2.0, 'h2': 1.15, 'h3': 1.1, 'body': 1.0, 'formula': 1.15}


# ------------------------------------------------------------------ inline parsing
def tokens(text, color):
    """Split text into (kind, value, color) with kind in word/space/frac."""
    out = []
    i = 0
    text = text.replace('→', '->').replace('↳', '')
    while i < len(text):
        m = re.match(r'\{([bkr]):([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}', text[i:])
        if m:
            c = {'b': 'blue', 'r': 'red', 'k': 'black'}[m.group(1)]
            out += tokens(m.group(2), c)
            i += m.end()
            continue
        m = re.match(r'\{([^{}|]*)\|([^{}]*)\}', text[i:])
        if m:
            out.append(('frac', (m.group(1), m.group(2)), color))
            i += m.end()
            continue
        if text[i] == ' ':
            out.append(('space', ' ', color))
            i += 1
            continue
        m = re.match(r'(?:[_^]\{[^}]*\}|[^ {])+', text[i:])
        w = m.group(0) if m else text[i]          # stray '{' falls back to a plain character
        out.append(('word', w, color))
        i += len(w)
    return out


def script_parts(word):
    """'P_{tot}^2' -> [('P',0), ('tot',-1), ('2',1)]  (0 normal, -1 sub, 1 sup)."""
    parts, i, cur = [], 0, ''
    while i < len(word):
        ch = word[i]
        if ch in '_^' and i + 1 < len(word):
            if cur:
                parts.append((cur, 0))
                cur = ''
            lvl = -1 if ch == '_' else 1
            if word[i + 1] == '{':
                j = word.find('}', i + 2)
                j = len(word) if j < 0 else j
                parts.append((word[i + 2:j], lvl))
                i = j + 1
            else:
                parts.append((word[i + 1], lvl))
                i += 2
            continue
        cur += ch
        i += 1
    if cur:
        parts.append((cur, 0))
    return parts


class Pen:
    def __init__(self, h):
        self.h = h

    def word(self, w, xh, color, weight):
        """Strokes of one word (with scripts and ->), left baseline at (0,0)."""
        strokes, x = [], 0.0
        for seg, lvl in script_parts(w):
            if lvl == 0:
                # draw '->' as an arrow
                pieces = re.split(r'(->)', seg)
                for pc in pieces:
                    if not pc:
                        continue
                    if pc == '->':
                        a = xh * 1.6
                        y = -xh * 0.5
                        strokes += [hand.catmull([(x + xh * .1, y), (x + a, y + self.h.g(.4))])]
                        strokes += [hand.catmull([(x + a - xh * .45, y - xh * .4), (x + a, y),
                                                  (x + a - xh * .45, y + xh * .4)], 4)]
                        x += a + xh * 0.35
                        continue
                    s, wd = self.h.word(pc, xh)
                    strokes += hand.translate(s, x, 0)
                    x += wd
            else:
                sx = xh * 0.62
                s, wd = self.h.word(seg, sx)
                dy = xh * 0.45 if lvl < 0 else -xh * 0.95
                strokes += hand.translate(s, x - xh * 0.05, dy)
                x += wd
        return hand.ink(strokes, color, weight), x

    def frac(self, num, den, xh, color, weight):
        n, nw = self.word(num, xh * 0.88, color, weight)
        d, dw = self.word(den, xh * 0.88, color, weight)
        w = max(nw, dw) + xh * 0.5
        bar_y = -xh * 0.45
        out = hand.translate(n, (w - nw) / 2, bar_y - xh * 0.55)
        out += hand.translate(d, (w - dw) / 2, bar_y + xh * 1.55)
        out += hand.ink([hand.catmull([(0, bar_y + self.h.g(.5)), (w, bar_y + self.h.g(.8))])], color, weight)
        return out, w

    def rich_lines(self, text, xh, color, maxw, weight=1.0, first_indent=0.0):
        """Lay out inline tokens into wrapped lines. Returns [(strokes, width, top, bottom)]."""
        lines, cur, x = [], [], first_indent
        top, bot = -xh * 1.7, xh * 0.7
        space = xh * (0.85 + self.h.g(0.08))
        for kind, val, c in tokens(text, color):
            if kind == 'space':
                if cur:
                    x += space
                continue
            if kind == 'frac':
                s, w = self.frac(val[0], val[1], xh, c, weight)
                tb = (-xh * 2.9, xh * 1.9)
            else:
                s, w = self.word(val, xh, c, weight)
                tb = (-xh * 1.7, xh * 0.7)
            if cur and x + w > maxw:
                lines.append((cur, x, top, bot))
                cur, x, top, bot = [], 0.0, -xh * 1.7, xh * 0.7
            ang = self.h.g(0.02)
            ca, sa = math.cos(ang), math.sin(ang)
            s = [hand.Ink([(x + px * ca - py * sa, px * sa + py * ca) for px, py in st],
                          st.color, st.weight) for st in s]
            cur += s
            x += w
            top, bot = min(top, tb[0]), max(bot, tb[1])
        if cur:
            lines.append((cur, x, top, bot))
        return lines


# ------------------------------------------------------------------ decorations
def underline(h, x0, x1, y, color='red'):
    return hand.ink([hand.catmull([(x0 - 2, y + h.g(.6)), ((x0 + x1) / 2, y + h.g(1.2)), (x1 + 3, y + h.g(1))], 10)], color)


def cloud(h, rect, color='red'):
    """Scribbly bumpy cloud around a key formula."""
    x0, y0, x1, y1 = rect
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    rx, ry = (x1 - x0) / 2 + 9, (y1 - y0) / 2 + 9
    n = max(8, int((rx + ry) / 11))
    pts = []
    for k in range(n * 3 + 2):
        t = 2 * math.pi * k / (n * 3)
        bump = 1 + 0.12 * abs(math.sin(t * n / 2)) + h.g(0.03)
        # squarish ellipse so the cloud hugs wide formulas
        ex = math.copysign(abs(math.cos(t)) ** 0.7, math.cos(t))
        ey = math.copysign(abs(math.sin(t)) ** 0.7, math.sin(t))
        pts.append((cx + rx * ex * bump, cy + ry * ey * bump))
    return hand.ink([hand.catmull(pts, 3)], color)


def hook_arrow(h, x, y, xh, color='black'):
    """'↳' drawn before an explanation line; (x, y) = baseline start."""
    a = [(x + xh * .2, y - xh * 1.5), (x + xh * .25 + h.g(.3), y - xh * .45), (x + xh * 1.5, y - xh * .45)]
    b = [(x + xh * 1.1, y - xh * .85), (x + xh * 1.5, y - xh * .45), (x + xh * 1.1, y - xh * .05)]
    return hand.ink([hand.catmull(a, 6), hand.catmull(b, 4)], color), xh * 2.0


# ------------------------------------------------------------------ page layout
class Page:
    def __init__(self, h, two_col=False):
        self.h, self.pen = h, Pen(h)
        self.strokes = []
        self.done = []            # finished sheets when content overflows
        self.two_col = two_col    # page source contains '|||'
        self.cols = 1
        self.col = 0
        self.y = MARGIN + 6
        self.col_top = None
        self.col_bottom = 0

    def start_columns(self):
        """Columns begin under the title, at the first ordinary block."""
        if self.two_col and self.cols == 1:
            self.cols, self.col, self.col_top = 2, 0, self.y
            self.col_bottom = self.y

    def ensure(self, need):
        """Overflow: left column -> right column -> fresh sheet (same layout, no title)."""
        if self.y + need <= H - MARGIN:
            return
        if self.cols == 2 and self.col == 0:
            self.col_bottom = max(self.col_bottom, self.y)
            self.col, self.y = 1, self.col_top
            return
        self.done.append(self.finish())
        self.strokes, self.col = [], 0
        self.y = MARGIN + 6
        if self.cols == 2:
            self.col_top = self.col_bottom = self.y

    def col_x(self):
        if self.cols == 1:
            return MARGIN, W - 2 * MARGIN
        cw = (W - 2 * MARGIN - 24) / 2
        return MARGIN + self.col * (cw + 24), cw

    def add(self, strokes):
        self.strokes += strokes

    def text_block(self, text, kind, color, indent=0.0, prefix=None, under=False):
        xh = SIZES[kind]
        x0, cw = self.col_x()
        x0 += indent
        lead = 0.0
        pre = []
        if prefix == '*':
            s, w = self.pen.word('*', xh * 1.25, 'red', 1.1)
            pre, lead = hand.translate(s, 0, 0), w + xh * 0.5
        elif prefix == '-':
            pre = hand.ink([hand.catmull([(xh * .1, -xh * .55), (xh * .8, -xh * .5)])], 'black')
            lead = xh * 1.5
        elif prefix == '>':
            pre, lead = hook_arrow(self.h, 0, 0, xh, color if color != 'black' else 'black')
        lines = self.pen.rich_lines(text, xh, color, cw - indent - lead, WEIGHT[kind])
        for i, (s, w, top, bot) in enumerate(lines):
            self.ensure(-top + bot + 4)
            self.y += -top + (2 if i else 0)
            dx = x0 + lead + (abs(self.h.g(1.5)) if i else 0)
            if i == 0 and pre:
                self.add(hand.translate(pre, x0, self.y))
            self.add(hand.translate(s, dx, self.y))
            if under:
                self.add(underline(self.h, dx, dx + w, self.y + xh * 0.55))
            self.y += bot + xh * (0.9 if kind == 'body' else 0.7)
        self.col_bottom = max(self.col_bottom, self.y)

    def formula(self, text, style):
        xh = SIZES['formula']
        x0, cw = self.col_x()
        lines = self.pen.rich_lines(text, xh, 'red', cw - 40, WEIGHT['formula'])
        self.ensure(sum(b - t + 4 for _, _, t, b in lines) + 30)
        x0, cw = self.col_x()
        self.y += 10
        x = x0 + 16 + abs(self.h.g(4))
        group, ymin, maxw = [], None, 0
        for s, w, top, bot in lines:
            self.y += -top
            group += hand.translate(s, x, self.y)
            ymin = self.y + top if ymin is None else ymin
            self.y += bot + 4
            maxw = max(maxw, w)
        rect = (x - 8, ymin - 4, x + maxw + 8, self.y)
        self.add(group)
        if style == 'cloud':
            self.add(cloud(self.h, rect))
            self.y += 14
        else:
            col = 'red' if style == 'redbox' else 'blue'
            self.add(hand.ink(self.h.box(rect, self.h.r.choice(['loop', 'two'])), col))
            self.y += 10
        self.col_bottom = max(self.col_bottom, self.y)

    def rule(self):
        self.ensure(24)
        x0, cw = self.col_x()
        self.y += 6
        self.add(hand.ink([hand.catmull([(x0 - 6, self.y), (x0 + cw / 2, self.y + self.h.g(1)),
                                         (x0 + cw + 6, self.y + self.h.g(1.5))], 12)], 'red'))
        self.y += 14

    def next_column(self):
        self.start_columns()
        self.col_bottom = max(self.col_bottom, self.y)
        if self.col == 0:
            self.col, self.y = 1, self.col_top

    def finish(self):
        if self.cols == 2:
            mx = W / 2
            bottom = min(max(self.col_bottom, self.y) + 4, H - MARGIN / 2)
            self.add(hand.ink([hand.catmull([(mx, self.col_top - 6), (mx + self.h.g(1.5), bottom)], 14)], 'black'))
        return self.strokes


def render_notes(src, seed=None, messiness=1.0):
    """Markup text -> list of sheets (each a list of Ink strokes)."""
    h = hand.Hand(seed, messiness)
    sheets = []
    for chunk in re.split(r'^\s*===\s*$', src, flags=re.M):
        pg = Page(h, two_col=bool(re.search(r'^\s*\|\|\|\s*$', chunk, flags=re.M)))
        for raw in chunk.split('\n'):
            line = raw.rstrip()
            stripped = line.lstrip(' ')
            indent = (len(line) - len(stripped)) // 2 * 14
            if not stripped:
                pg.y += 8
                continue
            if stripped == '|||':
                pg.next_column()
                continue
            m = re.match(r'^(#{1,3})(!?)\s+(.*)$', stripped)
            if m and len(m.group(1)) == 1 and pg.cols == 1:      # full-width title
                pg.y += 4
                pg.text_block(m.group(3), 'title', 'black', under=m.group(2) == '!')
                pg.y += 6
                continue
            pg.start_columns()
            if stripped == '---':
                pg.rule()
                continue
            if m:
                lvl, bang, txt = len(m.group(1)), m.group(2) == '!', m.group(3)
                if lvl == 1:
                    pg.text_block(txt, 'h2', 'black', indent, under=bang)
                elif lvl == 2:
                    pg.y += 4
                    pg.text_block(txt, 'h2', 'red', indent, under=bang)
                else:
                    pg.y += 2
                    pg.text_block(txt, 'h3', 'blue', indent, under=True)
                continue
            m = re.match(r'^\[\[(!?)\s*(.*?)\s*\]\]$', stripped)
            if m:
                pg.formula(m.group(2), 'redbox' if m.group(1) else 'box')
                continue
            m = re.match(r'^\(\(\s*(.*?)\s*\)\)$', stripped)
            if m:
                pg.formula(m.group(1), 'cloud')
                continue
            m = re.match(r'^([*\->])\s+(.*)$', stripped)
            if m:
                pg.text_block(m.group(2), 'body', 'black', indent, prefix=m.group(1))
                continue
            pg.text_block(stripped, 'body', 'black', indent)
        sheets += pg.done + [pg.finish()]
    return sheets


def save_pages(pages, path, pen=1.7):
    """One page -> file as given; several -> multi-page PDF, or name-1.png, name-2.png ..."""
    if path.endswith('.pdf'):
        imgs = [hand.to_image(p, W, H, pen, scale=3.2, paper='grid') for p in pages]
        dpi = imgs[0].size[0] / (455.04 / 72)
        imgs[0].save(path, 'PDF', resolution=dpi, save_all=True, append_images=imgs[1:])
        return [path]
    if len(pages) == 1:
        hand.save(pages[0], path, W, H, pen, paper='grid')
        return [path]
    base, ext = path.rsplit('.', 1)
    out = []
    for i, p in enumerate(pages, 1):
        hand.save(p, f'{base}-{i}.{ext}', W, H, pen, paper='grid')
        out.append(f'{base}-{i}.{ext}')
    return out
