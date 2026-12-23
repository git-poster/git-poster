# SPDX-License-Identifier: CC0-1.0
"""Display list -> SVG and PDF.

Every poster is drawn once into a Canvas. The same list of primitives is then
serialised to SVG (<text>/<tspan>) and to PDF (one text object per paragraph,
complete fonts embedded) so both stay editable and identical.
Units are points: 72 in x 48 in = 5184 x 3456.
"""
import base64
import functools
import pathlib
from xml.sax.saxutils import escape

import pymupdf

W, H = 5184, 3456
ROOT = pathlib.Path(__file__).resolve().parent.parent
FONT_DIR = ROOT / "fonts"
SANS, MONO = "IBM Plex Sans Condensed", "IBM Plex Mono"
# key: (file, css family, weight, style)
FONTS = {
    "r": ("IBMPlexSansCondensed-Regular.ttf", SANS, 400, "normal"),
    "i": ("IBMPlexSansCondensed-Italic.ttf", SANS, 400, "italic"),
    "b": ("IBMPlexSansCondensed-SemiBold.ttf", SANS, 600, "normal"),
    "h": ("IBMPlexSansCondensed-Bold.ttf", SANS, 700, "normal"),
    "m": ("IBMPlexMono-Regular.ttf", MONO, 400, "normal"),
    "mb": ("IBMPlexMono-SemiBold.ttf", MONO, 600, "normal"),
    "mi": ("IBMPlexMono-Italic.ttf", MONO, 400, "italic"),
}


@functools.lru_cache(None)
def font(key):
    return pymupdf.Font(fontfile=str(FONT_DIR / FONTS[key][0]))


@functools.lru_cache(None)
def glyph(key, ch):
    """(glyph id, advance in em). Fails loudly on characters the font lacks."""
    gid = font(key).has_glyph(ord(ch))
    if not gid:
        raise ValueError(f"{FONTS[key][0]} has no glyph for {ch!r} (U+{ord(ch):04X})")
    return gid, font(key).glyph_advance(ord(ch))


def width(text, key, size):
    return sum(glyph(key, c)[1] for c in text) * size


def runs_width(runs):
    return sum(width(t, f, s) for t, f, s, _ in runs)


def f(v):
    return f"{v:.2f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


K = 0.5522847498


def ellipse_path(cx, cy, r):
    k = K * r
    return [("M", cx + r, cy), ("C", cx + r, cy + k, cx + k, cy + r, cx, cy + r),
            ("C", cx - k, cy + r, cx - r, cy + k, cx - r, cy),
            ("C", cx - r, cy - k, cx - k, cy - r, cx, cy - r),
            ("C", cx + k, cy - r, cx + r, cy - k, cx + r, cy), ("Z",)]


def rrect_path(x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    k = r * (1 - K)
    X, Y = x + w, y + h
    return [("M", x + r, y), ("L", X - r, y), ("C", X - k, y, X, y + k, X, y + r),
            ("L", X, Y - r), ("C", X, Y - k, X - k, Y, X - r, Y),
            ("L", x + r, Y), ("C", x + k, Y, x, Y - k, x, Y - r),
            ("L", x, y + r), ("C", x, y + k, x + k, y, x + r, y), ("Z",)]


class Canvas:
    def __init__(self):
        self.items = []

    # -- primitives -------------------------------------------------------
    def group(self, label):
        self.items.append(("g", label))

    def end(self):
        self.items.append(("/g",))

    def rect(self, x, y, w, h, fill=None, stroke=None, sw=2, r=0, dash=None):
        self.items.append(("rect", x, y, w, h, r, fill, stroke, sw, dash))

    def circle(self, cx, cy, r, fill=None, stroke=None, sw=2, dash=None):
        self.items.append(("circle", cx, cy, r, fill, stroke, sw, dash))

    def path(self, cmds, fill=None, stroke=None, sw=2, dash=None):
        self.items.append(("path", cmds, fill, stroke, sw, dash))

    def line(self, x1, y1, x2, y2, color, sw=2, dash=None):
        self.path([("M", x1, y1), ("L", x2, y2)], None, color, sw, dash)

    def text(self, x, y, s, size, key="r", color="#000000", anchor="start"):
        """Single line; s may be a string or a list of runs."""
        runs = [(s, key, size, color)] if isinstance(s, str) else s
        self.items.append(("text", anchor, [(x, y, runs)]))

    def para(self, lines):
        """lines: [(x, baseline y, runs)], kept as one editable text object."""
        if lines:
            self.items.append(("text", "start", lines))

    # -- SVG --------------------------------------------------------------
    def svg(self, title, embed_fonts=True):
        css = []
        if embed_fonts:
            used = {r[1] for it in self.items if it[0] == "text" for l in it[2] for r in l[2]}
            for k in FONTS:
                if k in used:
                    fn, fam, wt, st = FONTS[k]
                    data = base64.b64encode((FONT_DIR / fn).read_bytes()).decode()
                    css.append(f"@font-face{{font-family:'{fam}';font-weight:{wt};font-style:{st};"
                               f"src:url(data:font/ttf;base64,{data}) format('truetype')}}")
        for k, (_, fam, wt, st) in FONTS.items():
            fb = "monospace" if fam == MONO else "sans-serif"
            css.append(f".{k}{{font-family:'{fam}',{fb};font-weight:{wt};font-style:{st}}}")
        css.append("text{white-space:pre;font-kerning:none;font-variant-ligatures:none;"
                   "font-feature-settings:'liga' 0,'kern' 0}")
        o = ['<?xml version="1.0" encoding="UTF-8"?>',
             f'<svg xmlns="http://www.w3.org/2000/svg" '
             'xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
             'xmlns:sodipodi="http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd" '
             f'width="72in" height="48in" viewBox="0 0 {W} {H}">',
             f"<title>{escape(title)}</title>", "<style>" + "\n".join(css) + "</style>"]

        def paint(fill, stroke, sw, dash):
            a = f' fill="{fill or "none"}"'
            if stroke:
                a += f' stroke="{stroke}" stroke-width="{f(sw)}"'
                if dash:
                    a += f' stroke-dasharray="{" ".join(map(f, dash))}"'
            return a

        for it in self.items:
            t = it[0]
            if t == "g":
                o.append(f'<g inkscape:groupmode="layer" inkscape:label="{escape(it[1], {chr(34): "&quot;"})}">')
            elif t == "/g":
                o.append("</g>")
            elif t == "rect":
                _, x, y, w, h, r, *p = it
                rx = f' rx="{f(r)}"' if r else ""
                o.append(f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}"{rx}{paint(*p)}/>')
            elif t == "circle":
                _, cx, cy, r, *p = it
                o.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}"{paint(*p)}/>')
            elif t == "path":
                d = " ".join(c[0] + " ".join(f(v) for v in c[1:]) for c in it[1])
                o.append(f'<path d="{d}"{paint(*it[2:])} stroke-linejoin="round" stroke-linecap="round"/>')
            elif t == "text":
                _, anchor, lines = it
                x0, y0, r0 = lines[0]
                anc = f' text-anchor="{anchor}"' if anchor != "start" else ""
                base = r0[0]
                # sodipodi:role="line" makes Inkscape treat the lines as one editable block. It then
                # sets them itself, at one left edge and one spacing, so use it only when that is true.
                steps = {round(b[1] - a[1], 2) for a, b in zip(lines, lines[1:])}
                block = len({round(l[0], 2) for l in lines}) == 1 and len(steps) <= 1
                role = 'sodipodi:role="line" ' if block else ""
                lead = f' style="line-height:{steps.pop() / base[2]:.4f}"' if block and steps else ""
                o.append(f'<text xml:space="preserve" x="{f(x0)}" y="{f(y0)}"{anc} class="{base[1]}" '
                         f'font-size="{f(base[2])}" fill="{base[3]}"{lead}>' + "".join(
                             f'<tspan {role}x="{f(x)}" y="{f(y)}">' +
                             "".join(self._tspan(r, base) for r in runs) + "</tspan>"
                             for x, y, runs in lines) + "</text>")
        o.append("</svg>")
        return "\n".join(o)

    @staticmethod
    def _tspan(run, base):
        t, k, s, c = run
        a = ""
        if k != base[1]:
            a += f' class="{k}"'
        if s != base[2]:
            a += f' font-size="{f(s)}"'
        if c != base[3]:
            a += f' fill="{c}"'
        return f"<tspan{a}>{escape(t)}</tspan>" if a else escape(t)

    # -- PDF --------------------------------------------------------------
    def pdf(self, path, title):
        doc = pymupdf.open()
        page = doc.new_page(width=W, height=H)
        used = sorted({r[1] for it in self.items if it[0] == "text" for l in it[2] for r in l[2]})
        for k in used:
            page.insert_font(fontname="F" + k, fontfile=str(FONT_DIR / FONTS[k][0]))
        o = [f"1 0 0 -1 0 {H} cm 1 j 1 J"]

        def rgb(c):
            return " ".join(f(int(c[i:i + 2], 16) / 255) for i in (1, 3, 5))

        def paint(d, fill, stroke, sw, dash):
            s = ""
            if fill:
                s += rgb(fill) + " rg "
            if stroke:
                s += f"{rgb(stroke)} RG {f(float(sw))} w [{' '.join(map(f, dash or []))}] 0 d "
            op = "B" if fill and stroke else "f" if fill else "S"
            o.append(s + d + " " + op)

        def pstr(cmds):
            m = {"M": "m", "L": "l", "C": "c", "Z": "h"}
            return " ".join(" ".join(f(float(v)) for v in c[1:]) + " " + m[c[0]] for c in cmds)

        for it in self.items:
            t = it[0]
            if t == "rect":
                _, x, y, w, h, r, *p = it
                d = pstr(rrect_path(x, y, w, h, r)) if r else f"{f(float(x))} {f(float(y))} {f(float(w))} {f(float(h))} re"
                paint(d, *p)
            elif t == "circle":
                _, cx, cy, r, *p = it
                paint(pstr(ellipse_path(cx, cy, r)), *p)
            elif t == "path":
                paint(pstr(it[1]), *it[2:])
            elif t == "text":
                _, anchor, lines = it
                s, cur_f, cur_c = ["BT"], None, None
                for x, y, runs in lines:
                    if anchor != "start":
                        x = x - runs_width(runs) / (2 if anchor == "middle" else 1)
                    s.append(f"1 0 0 -1 {f(float(x))} {f(float(y))} Tm")
                    for txt, k, sz, c in runs:
                        if not txt:
                            continue
                        if cur_f != (k, sz):
                            s.append(f"/F{k} {f(float(sz))} Tf")
                            cur_f = (k, sz)
                        if cur_c != c:
                            s.append(rgb(c) + " rg")
                            cur_c = c
                        s.append("<" + "".join(f"{glyph(k, ch)[0]:04x}" for ch in txt) + "> Tj")
                s.append("ET")
                o.append(" ".join(s))
        xref = doc.get_new_xref()
        doc.update_object(xref, "<<>>")
        doc.update_stream(xref, "\n".join(o).encode("latin-1"))
        page.set_contents(xref)
        doc.set_metadata({"title": title, "creator": "git-poster", "subject": "Git reference poster, 72 x 48 in"})
        doc.save(path, garbage=3, deflate=True, deflate_fonts=True)
        doc.close()


def png(pdf_path, png_path, dpi):
    with pymupdf.open(pdf_path) as doc:
        pm = doc[0].get_pixmap(dpi=dpi, alpha=False)
        pm.set_dpi(dpi, dpi)
        pm.save(png_path)
