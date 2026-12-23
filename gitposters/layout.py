# SPDX-License-Identifier: CC0-1.0
"""Content files -> blocks -> balanced columns.

Content language (content/*.txt), one poster per file:
  @key value          metadata: num title subtitle group badge hero hero_h cols;
                      "@order strict" keeps panels in sequence
  == Title            start a panel
  ### Text            sub-heading
  left :: right       reference row (left is code); consecutive rows form a table
  |a|b|c|             grid table; first row is the header; cells use inline markup
  - text              bullet
  > text / ! text     tip / warning
  ```                 code block ("$ " prompts, "#" comments)
  %% name             inline diagram from diagrams.py
  plain text          paragraph (joined until a blank line)
Inline: `code`  **bold**  *italic*
The type size is solved so that the content exactly fills the sheet.
"""
import math
import random
import re

from . import diagrams
from .canvas import H, W, Canvas, runs_width, width

INK, MID, MUTE, RULE = "#16191D", "#4A525C", "#6B7480", "#C9CFD6"
CODEBG, COMMENT = "#EEF1F4", "#4F6B52"
MX, TOP, BOT, GAP = 112, 330, 92, 74
BASE = 24.0
VERSION = "2.56.1"
GROUPS = {"work": "#B83A14", "share": "#1D5B9E", "deep": "#1C6650", "past": "#6B2C6F"}
TINTS = {"work": "#FBEFEA", "share": "#EAF1F9", "deep": "#E8F3EF", "past": "#F5ECF5"}


class Style:
    def __init__(self, group, scale=1.0):
        self.group, self.accent, self.tint = group, GROUPS[group], TINTS[group]
        self.s = scale

    @property
    def body(self):
        return BASE * self.s

    @property
    def mono(self):
        return BASE * self.s * 0.9


def parse(path):
    meta, panels, block = {}, [], None
    code = None

    def add(kind, val, merge=False):
        blocks = panels[-1]["blocks"]
        if merge and blocks and blocks[-1][0] == kind and not add.broken:
            blocks[-1][1].append(val)
        else:
            blocks.append((kind, [val]))
        add.broken = False
    add.broken = True
    for n, raw in enumerate(path.read_text().split("\n"), 1):
        line = raw.rstrip()
        if code is not None:
            if line == "```":
                panels[-1]["blocks"].append(("code", code))
                code = None
                add.broken = True
            else:
                code.append(line)
        elif line == "```":
            code = []
        elif not panels and line.startswith("@"):
            k, _, v = line[1:].partition(" ")
            meta[k] = v.strip()
        elif line.startswith("== "):
            panels.append({"title": line[3:], "blocks": []})
            add.broken = True
        elif not line:
            add.broken = True
        elif line.startswith("### "):
            add("sub", line[4:])
        elif line.startswith("%% "):
            add("dia", line[3:])
        elif line.startswith("- "):
            add("ul", line[2:], True)
        elif line.startswith("> "):
            add("tip", line[2:])
        elif line.startswith("! "):
            add("warn", line[2:])
        elif line.startswith("|") and line.endswith("|"):
            add("grid", [c.strip() for c in re.split(r"(?<!\\)\|", line[1:-1])], True)
        elif " :: " in line:
            l, r = line.split(" :: ", 1)
            add("kv", (l.strip(), r.strip()), True)
        else:
            add("p", line, True)
    assert code is None, f"{path}: unterminated code block"
    return meta, panels


TOKEN = re.compile(r"(`[^`]+`|\*\*[^*]+\*\*|(?<![\w*])\*[^*\s][^*]*\*(?![\w*]))")


def inline(text, st, size=None, color=INK, key="r"):
    size = size or st.body
    text = text.replace("\\|", "|")
    out = []
    for part in TOKEN.split(text):
        if not part:
            continue
        if part[0] == "`" and len(part) > 2:
            out.append((part[1:-1], "m" if key != "b" else "mb", size * 0.9, color if color != MID else INK))
        elif part.startswith("**") and len(part) > 4:
            for k, sub in enumerate(part[2:-2].split("`")):  # code inside bold
                if sub:
                    out.append((sub, "mb" if k % 2 else "b", size * (0.9 if k % 2 else 1), color))
        elif part[0] == "*" and part[-1] == "*" and len(part) > 2:
            out.append((part[1:-1], "i", size, color))
        else:
            out.append((part, key, size, color))
    return out


def cmd_runs(text, size, accent, key="mb"):
    """Code in a reference row: <placeholders> in italic accent."""
    out = []
    for part in re.split(r"(<[^<>\s][^<>]*>)", text.replace("\\|", "|")):
        if part:
            ph = re.fullmatch(r"<[^<>]+>", part)
            out.append((part, "mi" if ph else key, size, accent if ph else INK))
    return out


def wrap(runs, maxw, hang=0.0):
    """Greedy wrap; breaks at spaces, and inside over-long code after / = , . -"""
    words = []  # each word: list of runs; with trailing-space flag
    cur = []
    for t, k, s, c in runs:
        for piece in re.split(r"( +)", t):
            if not piece:
                continue
            if piece[0] == " ":
                words.append((cur, (piece, k, s, c)))
                cur = []
            else:
                cur.append((piece, k, s, c))
    words.append((cur, None))
    # split words wider than the line
    fixed = []
    for w, sp in words:
        if runs_width(w) > maxw - hang and w:
            chunk = []
            for t, k, s, c in w:
                for piece in re.findall(r"[^/=,.\-|]*[/=,.\-|]?", t):
                    if not piece:
                        continue
                    if chunk and runs_width(chunk) + width(piece, k, s) > maxw - hang:
                        fixed.append((chunk, None))
                        chunk = []
                    chunk.append((piece, k, s, c))
            fixed.append((chunk, sp))
        else:
            fixed.append((w, sp))
    lines, line, lw, pend = [], [], 0.0, None
    for w, sp in fixed:
        ww = runs_width(w)
        pw = width(pend[0], pend[1], pend[2]) if pend else 0
        lim = maxw - (hang if lines else 0)
        if line and lw + pw + ww > lim + 0.01:
            lines.append(line)
            line, lw, pend, pw = [], 0.0, None, 0
        if pend and line:
            line.append(pend)
            lw += pw
        line += w
        lw += ww
        pend = sp
    if line:
        lines.append(line)
    # merge neighbouring identical runs so each stays one editable string
    merged = []
    for ln in lines:
        m = []
        for r in ln:
            if m and m[-1][1:] == r[1:]:
                m[-1] = (m[-1][0] + r[0],) + r[1:]
            else:
                m.append(r)
        merged.append(m)
    return merged or [[]]


class Block:
    """h: height; draw(c, x, y)"""
    def __init__(self, h, draw, gap=0.55):
        self.h, self.draw, self.gap = h, draw, gap


def text_block(runs, w, st, lead=1.3, x0=0, pre=None, post=0, gap=0.55):
    lines = wrap(runs, w - x0)
    lh = st.body * lead

    def draw(c, x, y):
        if pre:
            pre(c, x, y, len(lines) * lh)
        c.para([(x + x0, y + lh * i + st.body * 0.98, r) for i, r in enumerate(lines)])
    return Block(len(lines) * lh + post, draw, gap)


def kv_block(rows, w, st):
    ms, gut, lh = st.mono, st.body * 0.75, st.body * 1.26
    lefts = [cmd_runs(l, ms, st.accent) for l, _ in rows]
    lw = sorted(runs_width(l) for l in lefts)
    # widest left column that still leaves the description room
    cap = w * 0.46
    fit = [v for v in lw if v <= cap]
    col = fit[-1] if fit and len(fit) >= len(lw) * 0.4 else w * 0.34
    out, y = [], 0.0
    pad = st.body * 0.2
    for (l, r), lr in zip(rows, lefts):
        right = inline(r, st)
        n_y = y + pad
        if runs_width(lr) <= col + 0.01:
            rl = wrap(right, w - col - gut)
            out.append((n_y, [(0, 0, lr)], [(col + gut, i, t) for i, t in enumerate(rl)]))
            y = n_y + len(rl) * lh + pad
        else:
            ll = wrap(lr, w, hang=st.body)
            ind = st.body * 1.4
            rl = wrap(right, w - ind)
            out.append((n_y, [(st.body if i else 0, i, t) for i, t in enumerate(ll)],
                        [(ind, len(ll) + i, t) for i, t in enumerate(rl)]))
            y = n_y + (len(ll) + len(rl)) * lh + pad
        out[-1] += (y,)

    def draw(c, x, y0):
        for i, (ry, left, right, ey) in enumerate(out):
            b = y0 + ry + st.body * 0.95
            c.para([(x + dx, b + k * lh, t) for dx, k, t in left])
            c.para([(x + dx, b + k * lh, t) for dx, k, t in right])
            if i < len(out) - 1:
                c.line(x, y0 + ey, x + w, y0 + ey, "#DFE3E8", 1.2)
    return Block(y, draw)


def grid_block(rows, w, st):
    n = len(rows[0])
    assert all(len(r) == n for r in rows), f"ragged grid: {rows}"
    size, gut, lh = st.body * 0.95, st.body * 0.7, st.body * 1.22
    cells = [[inline(c, st, size, key="b" if i == 0 else "r") for c in r] for i, r in enumerate(rows)]
    nat = [max(runs_width(r[j]) for r in cells) + 1 for j in range(n)]
    mins = [max(max((runs_width([x]) for x in _words(r[j])), default=0) for r in cells) + 1 for j in range(n)]
    avail = w - gut * (n - 1) - st.body * 0.6
    if sum(nat) <= avail:
        ws = [v + (avail - sum(nat)) / n for v in nat]
    else:
        mins = [min(m, avail * 0.5) for m in mins]
        spare = avail - sum(mins)
        if spare < 0:
            ws = [m * avail / sum(mins) for m in mins]
        else:
            # water-fill: narrow columns get natural width, wide ones share the rest
            ws, want = mins[:], [a - b for a, b in zip(nat, mins)]
            live = {j for j in range(n) if want[j] > 0}
            while live and spare > 0.5:
                share = spare / len(live)
                for j in list(live):
                    g = min(share, want[j])
                    ws[j] += g
                    want[j] -= g
                    spare -= g
                    if want[j] <= 0.01:
                        live.discard(j)
    pad = st.body * 0.24
    laid, y = [], 0.0
    for r in cells:
        wr = [wrap(c, ws[j]) for j, c in enumerate(r)]
        h = max(len(x) for x in wr) * lh + 2 * pad
        laid.append((y, h, wr))
        y += h

    def draw(c, x, y0):
        for i, (ry, h, wr) in enumerate(laid):
            if i == 0:
                c.rect(x, y0 + ry, w, h, fill=st.tint)
            cx = x + st.body * 0.3
            for j, ls in enumerate(wr):
                c.para([(cx, y0 + ry + pad + st.body * 0.92 + k * lh, t) for k, t in enumerate(ls) if t])
                cx += ws[j] + gut
            c.line(x, y0 + ry + h, x + w, y0 + ry + h, st.accent if i == 0 else "#DFE3E8", 2 if i == 0 else 1.2)
    return Block(y, draw)


def _words(runs):
    out = []
    for t, k, s, c in runs:
        out += [(p, k, s, c) for p in t.split()]
    return out


def code_block(lines, w, st, warn):
    pad = st.body * 0.6
    ms = st.mono
    longest = max((width(l, "m", ms) for l in lines), default=1)
    if longest > w - 2 * pad:
        k = (w - 2 * pad) / longest
        if k < 0.8:
            warn(f"code shrunk to {k:.2f}: {max(lines, key=len)}")
        ms *= k
    lh = ms * 1.36
    out = []
    for l in lines:
        if l.startswith("$ ") or l.startswith("> "):
            body, cm = _comment(l[2:])
            r = [(l[:2], "m", ms, MUTE), (body, "mb", ms, INK)]
        else:
            body, cm = _comment(l)
            r = [(body, "m", ms, INK if body.strip() else COMMENT)]
        if cm:
            r.append((cm, "m", ms, COMMENT))
        out.append([x for x in r if x[0]])

    def draw(c, x, y):
        c.rect(x, y, w, len(lines) * lh + 2 * pad, fill=CODEBG)
        c.rect(x, y, st.body * 0.16, len(lines) * lh + 2 * pad, fill=st.accent)
        c.para([(x + pad * 1.15, y + pad + i * lh + ms * 1.02, r) for i, r in enumerate(out) if r])
    return Block(len(lines) * lh + 2 * pad, draw, 0.7)


def _comment(l):
    m = re.match(r"^(\s*)(#.*)$", l)
    if m:
        return m.group(1), m.group(2)
    m = re.search(r"\s{2,}# ", l)
    return (l[:m.start()], l[m.start():]) if m else (l, "")


def callout(text, w, st, warn):
    col = "#A32014" if warn else st.accent
    label = "Careful  " if warn else "Tip  "
    pad = st.body * 0.5
    runs = [(label, "b", st.body, col)] + inline(text, st)
    lines = wrap(runs, w - 2 * pad - st.body * 0.3)
    lh = st.body * 1.27
    h = len(lines) * lh + 2 * pad * 0.8

    def draw(c, x, y):
        c.rect(x, y, w, h, fill="#FBEAE8" if warn else st.tint)
        c.para([(x + pad * 1.2, y + pad * 0.8 + st.body * 0.96 + i * lh, r) for i, r in enumerate(lines)])
    return Block(h, draw, 0.6)


def panel_blocks(p, w, st, warn):
    tsize = st.body * 1.62
    size = min(tsize, tsize * w / max(width(p["title"], "h", tsize), 1))
    th = tsize * 1.42

    def title(c, x, y):
        c.rect(x, y, w, st.body * 0.14, fill=st.accent)
        c.text(x, y + tsize * 1.16, p["title"], size, "h", st.accent)
    out = [Block(th, title, 0.15)]
    for kind, v in p["blocks"]:
        if kind == "p":
            out.append(text_block(inline(" ".join(v), st), w, st))
        elif kind == "sub":
            out.append(text_block([(v[0], "b", st.body * 1.08, INK)], w, st, gap=0.2))
        elif kind == "ul":
            for i, item in enumerate(v):
                def dot(c, x, y, h):
                    c.rect(x + st.body * 0.15, y + st.body * 0.5, st.body * 0.28, st.body * 0.28, fill=st.accent)
                out.append(text_block(inline(item, st), w, st, x0=st.body * 0.85, pre=dot, lead=1.27,
                                      gap=0.22 if i < len(v) - 1 else 0.55))
        elif kind == "kv":
            out.append(kv_block(v, w, st))
        elif kind == "grid":
            out.append(grid_block(v, w, st))
        elif kind == "code":
            out.append(code_block(v, w, st, warn))
        elif kind in ("tip", "warn"):
            out.append(callout(v[0], w, st, kind == "warn"))
        elif kind == "dia":
            h, draw = diagrams.inline(v[0], w, st)
            out.append(Block(h, draw, 0.7))
    return out


PGAP = 1.25


def solve(panels, st, ncol, cw, avail, warn=lambda m: None, steps=2500, strict=False):
    """Assign panels to columns at the current scale; None if they do not fit.

    Simulated annealing (fixed seed, so builds are reproducible) on overflow,
    unevenness and, with a light weight, departure from the authored order.
    """
    blocks = [panel_blocks(p, cw, st, warn) for p in panels]
    g = PGAP * st.body
    hs = [sum(b.h + b.gap * st.body for b in bl) - bl[-1].gap * st.body + g for bl in blocks]
    n, room = len(hs), avail + g
    if max(hs) > room or sum(hs) > room * ncol:
        return None
    if strict:  # keep the authored order: optimal linear partition
        INF = float("inf")
        pre = [0.0]
        for h in hs:
            pre.append(pre[-1] + h)
        top = [[INF] * (n + 1) for _ in range(ncol + 1)]
        cut = [[0] * (n + 1) for _ in range(ncol + 1)]
        top[0][0] = 0
        for k in range(1, ncol + 1):
            for j in range(1, n + 1):
                for i in range(j):
                    h = pre[j] - pre[i]
                    v = top[k - 1][i] + (room - h) ** 2
                    if h <= room and v < top[k][j]:
                        top[k][j], cut[k][j] = v, i
        if top[ncol][n] == INF:
            return None
        cols, j = [], n
        for k in range(ncol, 0, -1):
            i = cut[k][j]
            cols.append([(panels[q], blocks[q]) for q in range(i, j)] + [pre[j] - pre[i] - g])
            j = i
        return cols[::-1]
    rng = random.Random(7)
    ideal, acc = [], 0.0
    for h in hs:  # column each panel would have in pure reading order
        ideal.append(min(ncol - 1, int((acc + h / 2) / sum(hs) * ncol)))
        acc += h

    def cost(asg):
        load = [0.0] * ncol
        for i, k in enumerate(asg):
            load[k] += hs[i]
        over = sum(max(0, l - room) for l in load) / room
        even = sum((l / room) ** 2 for l in load)
        order = sum(abs(a - b) for a, b in zip(asg, ideal)) / n
        return over * 100 + even * 4 + order * 0.25 + (asg[0] != 0) * 50, over
    best = None
    for restart in range(4):
        cur = ideal[:]
        cc, ov = cost(cur)
        for step in range(steps):
            t = 0.6 * (1 - step / steps) ** 2 + 1e-4
            nxt = cur[:]
            i = rng.randrange(n)
            if rng.random() < 0.5:
                nxt[i] = rng.randrange(ncol)
            else:
                j = rng.randrange(n)
                nxt[i], nxt[j] = nxt[j], nxt[i]
            nc, no = cost(nxt)
            if nc < cc or rng.random() < math.exp((cc - nc) / t):
                cur, cc, ov = nxt, nc, no
                if ov <= 0 and (best is None or cc < best[0]):
                    best = (cc, cur)
    if best is None:
        return None
    cols = []
    for k in range(ncol):
        idx = [i for i in range(n) if best[1][i] == k]
        if not idx:
            return None
        cols.append((sum(idx) / len(idx) if 0 not in idx else -1,
                     [(panels[i], blocks[i]) for i in idx] + [sum(hs[i] for i in idx) - g]))
    cols.sort(key=lambda c: c[0])
    return [c for _, c in cols]


def build(path, total=20):
    meta, panels = parse(path)
    st = Style(meta["group"])
    num, ncol = int(meta["num"]), int(meta.get("cols", 5))
    c = Canvas()
    c.group("Background")
    c.rect(0, 0, W, H, fill="#FFFFFF")
    c.end()
    header(c, meta, st, num, total)
    top = TOP
    if meta.get("hero"):
        hh = float(meta.get("hero_h", 620))
        c.group("Hero diagram")
        c.rect(0, TOP - 30, W, hh, fill=st.tint)
        getattr(diagrams, "hero_" + meta["hero"])(c, MX, TOP - 30, W - 2 * MX, hh, st)
        c.end()
        top = TOP - 30 + hh + 56
    avail = H - BOT - top
    cw = (W - 2 * MX - GAP * (ncol - 1)) / ncol
    strict = meta.get("order") == "strict"
    lo, hi = 0.5, 1.75
    for _ in range(11):
        st.s = (lo + hi) / 2
        if solve(panels, st, ncol, cw, avail, strict=strict):
            lo = st.s
        else:
            hi = st.s
    st.s = lo
    notes = []
    cols = solve(panels, st, ncol, cw, avail, notes.append, strict=strict)
    if not cols:
        raise SystemExit(f"{path.name}: content does not fit")
    slacks = []
    for i, col in enumerate(cols):
        *ps, used = col
        x, y, slack = MX + i * (cw + GAP), top, avail - used
        slacks.append(slack / avail)
        # justify: spread the remainder over panel gaps (weight 5) and block gaps (weight 1)
        ngap = 5 * (len(ps) - 1) + sum(len(b) - 1 for _, b in ps)
        unit = min(slack / ngap if ngap else 0, st.body * 0.75)
        for k, (p, bl) in enumerate(ps):
            c.group(p["title"])
            for q, b in enumerate(bl):
                b.draw(c, x, y)
                y += b.h
                if q < len(bl) - 1:
                    y += b.gap * st.body + unit
            c.end()
            y += PGAP * st.body + 5 * unit
        if i:
            lx = x - GAP / 2
            c.line(lx, top, lx, H - BOT, "#E6E9ED", 1.5)
    footer(c, st)
    return c, meta, dict(scale=st.s, body=st.body, slack=slacks, notes=notes)


def header(c, meta, st, num, total):
    c.group("Header")
    c.rect(0, 0, W, TOP - 30, fill=st.accent)
    c.text(MX, 226, meta["num"].zfill(2), 230, "h", st.tint)
    x = MX + width("00", "h", 230) + 56
    c.text(x, 150, meta["title"], 138, "h", "#FFFFFF")
    c.text(x + 3, 228, meta["subtitle"], 50, "r", "#FFFFFF")
    # series position as a commit graph
    step, x1, y = 52, W - MX - 12, 176
    x0 = x1 - step * (total - 1)
    c.text(x1 + 12, 106, meta.get("badge", f"Git {VERSION}"), 64, "b", "#FFFFFF", "end")
    c.line(x0, y, x1, y, st.tint, 5)
    for i in range(total):
        cx = x0 + i * step
        if i + 1 == num:
            c.circle(cx, y, 21, fill="#FFFFFF")
            c.circle(cx, y, 11, fill=st.accent)
        else:
            c.circle(cx, y, 11, fill=st.accent, stroke=st.tint, sw=5)
    c.text(x0 + (num - 1) * step, y + 60, f"HEAD", 32, "mb", "#FFFFFF", "middle")
    c.end()


def footer(c, st):
    c.group("Footer")
    c.text(MX, H - 34, "Checked against the Git 2.56.1 manual pages, source tree and release notes. "
           "<angle brackets> mark values you supply.", 23, "r", MUTE)
    c.text(W - MX, H - 34, "Type: IBM Plex Sans Condensed and IBM Plex Mono (SIL Open Font License). "
           "Unofficial; not affiliated with the Git project.", 23, "r", MUTE, "end")
    c.text(W / 2, H - 34, "CC0 1.0 Universal: dedicated to the public domain. "
           "Copy, change, print and share freely, without asking.", 23, "b", MUTE, "middle")
    c.end()
