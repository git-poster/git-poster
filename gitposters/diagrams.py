# SPDX-License-Identifier: CC0-1.0
"""Hero diagrams (full width) and inline diagrams (column width)."""
import datetime
import math

from .canvas import width

INK, MID, MUTE, WHITE = "#16191D", "#4A525C", "#6B7480", "#FFFFFF"
ORANGE, BLUE, GREEN, PURPLE, AMBER, GREY = "#D4481C", "#2467B2", "#23825F", "#7A4399", "#A66F00", "#98A1AB"
RED = "#B3261E"


# ---------------------------------------------------------------- helpers
def arrow(c, x1, y1, x2, y2, color=INK, sw=5, head=20, dash=None, both=False):
    a = math.atan2(y2 - y1, x2 - x1)

    def tip(x, y, a):
        c.path([("M", x, y), ("L", x - head * math.cos(a - .42), y - head * math.sin(a - .42)),
                ("L", x - head * math.cos(a + .42), y - head * math.sin(a + .42)), ("Z",)], fill=color)
    b = head * .8
    sx, sy = (x1 + b * math.cos(a), y1 + b * math.sin(a)) if both else (x1, y1)
    c.line(sx, sy, x2 - b * math.cos(a), y2 - b * math.sin(a), color, sw, dash)
    tip(x2, y2, a)
    if both:
        tip(x1, y1, a + math.pi)


def fit(s, key, size, maxw):
    return min(size, size * maxw / max(width(s, key, size), 1))


def tag(c, x, y, s, color, size=27, anchor="middle"):
    """Filled ref label centred on y."""
    w = width(s, "mb", size) + size * .8
    x0 = x - w / 2 if anchor == "middle" else x if anchor == "start" else x - w
    c.rect(x0, y - size * .75, w, size * 1.5, fill=color, r=6)
    c.text(x0 + size * .4, y + size * .34, s, size, "mb", WHITE)
    return w


def title(c, x, y, s, st, size=46):
    c.text(x, y, s, size, "h", st.accent)


def wraptext(c, x, y, s, size, maxw, key="r", color=INK, lead=1.25, anchor="start"):
    words, lines, cur = s.split(" "), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if cur and width(t, key, size) > maxw:
            lines.append(cur)
            cur = w
        else:
            cur = t
    lines.append(cur)
    for i, l in enumerate(lines):
        c.text(x, y + i * size * lead, l, size, key, color, anchor)
    return y + len(lines) * size * lead


def graph(c, x, y, dx, dy, nodes, edges, refs=(), r=24, size=25):
    """nodes {id:(col,row,color,label[,ghost])}; edges (child,parent); refs (node,label,color,'up'|'down'|'right')"""
    P = {k: (x + v[0] * dx, y + v[1] * dy) for k, v in nodes.items()}
    for e in edges:
        (x1, y1), (x2, y2) = P[e[1]], P[e[0]]
        ghost = len(nodes[e[0]]) > 4
        col = GREY if ghost else nodes[e[0]][2]
        d = [4, 14] if ghost else None
        if y1 == y2:
            c.line(x1, y1, x2, y2, col, 7, d)
        else:
            m = (x1 + x2) / 2
            c.path([("M", x1, y1), ("C", m, y1, m, y2, x2, y2)], None, col, 7, d)
    for k, v in nodes.items():
        px, py = P[k]
        if len(v) > 4:
            c.circle(px, py, r, fill=WHITE, stroke=GREY, sw=4, dash=[8, 8])
            c.text(px, py + size * .34, v[3], size, "mb", MUTE, "middle")
        else:
            c.circle(px, py, r, fill=v[2], stroke=WHITE, sw=4)
            c.text(px, py + size * .34, v[3], size, "mb", WHITE, "middle")
    cnt = {}
    for n, lab, col, pos in refs:
        px, py = P[n]
        i = cnt.get((n, pos), 0)
        cnt[(n, pos)] = i + 1
        if pos == "right":
            tag(c, px + r + 14, py, lab, col, size, "start")
        else:
            s = -1 if pos == "up" else 1
            tag(c, px, py + s * (r + 30 + i * 46), lab, col, size)
    return P


def lanes(c, x, y, w, h, heads, rows, st, size=29, subs=True):
    n = len(heads)
    bg = st.tint
    lw = w / n
    cx = [x + lw * (i + .5) for i in range(n)]
    for i, hd in enumerate(heads):
        name, sub, col = hd
        c.rect(cx[i] - lw * .42, y, lw * .84, 96, fill=col, r=8)
        c.text(cx[i], y + 44, name, fit(name, "h", 38, lw * .8), "h", WHITE, "middle")
        c.text(cx[i], y + 80, sub, fit(sub, "r", 27, lw * .8), "r", WHITE, "middle")
        c.line(cx[i], y + 96, cx[i], y + h, col, 4, [2, 12])
    rh = (h - 96) / (len(rows) + .25)
    for i, row in enumerate(rows):
        ry = y + 96 + rh * (i + .82)
        for a, b, lab, col, *kind in row:
            lo, hi = min(a, b), max(a, b)
            s = 1 if b > a else -1
            cmp_ = bool(kind)
            arrow(c, cx[a] + s * 10, ry, cx[b] - s * 10, ry, col, 6 if not cmp_ else 4, 22, [14, 10] if cmp_ else None, cmp_)
            sz = fit(lab, "mb", size, (hi - lo) * lw - 50)
            tw = width(lab, "mb", sz)
            c.rect((cx[a] + cx[b] - tw) / 2 - 8, ry - 15 - sz * .85, tw + 16, sz * 1.1, fill=bg)
            c.text((cx[a] + cx[b]) / 2, ry - 15, lab, sz, "mb", INK, "middle")
    return cx


# ------------------------------------------------------------------ heroes
def hero_areas(c, x, y, w, h, st):
    title(c, x, y + 58, "Where your work lives, and the commands that move it", st)
    c.text(x + w, y + 56, "Solid arrows copy content.  Dashed arrows compare two places without changing either.", 32, "r", MID, "end")
    O, B, G = ORANGE, BLUE, GREEN
    lanes(c, x, y + 88, w, h - 110, [
        ("Stash", "refs/stash, shelved changes", MUTE), ("Working tree", "the files you edit", ORANGE),
        ("Index (staging area)", ".git/index, the next commit", AMBER), ("Local repository", "HEAD, branches, objects", GREEN),
        ("Remote-tracking refs", "refs/remotes/origin/*", BLUE), ("Remote repository", "origin, on a server", PURPLE)], [
        [(1, 2, "git add <file>", O), (2, 3, "git commit", AMBER), (3, 5, "git push", G)],
        [(1, 3, "git commit -a   (tracked files only)", O), (5, 4, "git fetch", PURPLE)],
        [(5, 1, "git pull   =   git fetch, then merge or rebase onto what was fetched", PURPLE), (1, 0, "git stash", O)],
        [(0, 1, "git stash pop", MUTE), (2, 1, "git restore <file>", AMBER), (3, 2, "git restore --staged <file>", G), (4, 3, "git merge @{u}", B)],
        [(3, 1, "git switch <branch>   git restore -s HEAD -SW <file>", G)],
        [(1, 2, "git diff", MUTE, 1), (2, 3, "git diff --staged", MUTE, 1), (3, 4, "git log @{u}..", MUTE, 1)],
    ], st)


def hero_config(c, x, y, w, h, st):
    title(c, x, y + 58, "Six places a setting can come from. Read left to right: the last one wins", st)
    cells = [("System", "/etc/gitconfig", "git config set --system", "user.email = it@corp.example", GREY),
             ("Global (XDG)", "~/.config/git/config", "read before ~/.gitconfig", "core.editor = vim", BLUE),
             ("Global", "~/.gitconfig", "git config set --global", "user.email = me@home.example", BLUE),
             ("Local", ".git/config", "git config set --local  (default)", "user.email = me@work.example", GREEN),
             ("Worktree", ".git/config.worktree", "git config set --worktree", "core.sparseCheckout = true", AMBER),
             ("Command", "git -c key=value …", "also GIT_CONFIG_COUNT / KEY / VALUE", "git -c user.email=me@ci.example …", ORANGE)]
    g = 34
    cw = (w - g * 5) / 6
    for i, (n, p, how, ex, col) in enumerate(cells):
        cx, cy = x + i * (cw + g), y + 96 + (5 - i) * 18
        ch = h - 130 - (5 - i) * 18
        c.rect(cx, cy, cw, ch, fill=WHITE, stroke=col, sw=4, r=8)
        c.rect(cx, cy, cw, 74, fill=col, r=8)
        c.rect(cx, cy + 40, cw, 34, fill=col)
        c.text(cx + 26, cy + 52, f"{i + 1}  {n}", 42, "h", WHITE)
        by = y + h - 34
        c.text(cx + 26, by - 190, p, fit(p, "mb", 36, cw - 52), "mb", INK)
        c.text(cx + 26, by - 138, how, fit(how, "r", 31, cw - 52), "r", MID)
        c.line(cx + 26, by - 108, cx + cw - 26, by - 108, "#DFE3E8", 2)
        c.text(cx + 26, by - 68, "Example", 25, "b", col)
        c.text(cx + 26, by - 28, ex, fit(ex, "m", 29, cw - 52), "m", INK)
        if i < 5:
            arrow(c, cx + cw + 2, by - 240, cx + cw + g - 2, by - 240, col, 5, 18)


def hero_lifecycle(c, x, y, w, h, st):
    title(c, x, y + 58, "The life of a file, with the two-letter code each state shows in git status --short", st)
    lanes(c, x, y + 88, w, h - 110, [
        ("Ignored", "!!  matched by .gitignore", MUTE), ("Untracked", "??  Git does not know it", MID),
        ("Unmodified", "same as HEAD, not listed", GREEN), ("Modified", "␣M  changed, not staged".replace("␣", "_"), ORANGE),
        ("Staged", "M_  A_  D_  R_  in the index", AMBER), ("Conflicted", "UU  AA  DU  needs a decision", RED)], [
        [(1, 4, "git add <file>   starts tracking the file and stages it", MID), (5, 4, "edit, then git add", RED)],
        [(0, 1, "git add -f", GREY), (2, 3, "edit the file", GREEN), (3, 4, "git add", ORANGE)],
        [(1, 0, "add a .gitignore rule", MID), (4, 2, "git commit   records the index; the file is clean again", AMBER)],
        [(2, 1, "git rm --cached", GREEN), (3, 2, "git restore", ORANGE), (4, 3, "git restore --staged", AMBER)],
    ], st)


def cell(c, x, y, w, h, t, sub, st):
    c.rect(x, y, w, h, fill=WHITE, r=8)
    c.text(x + 28, y + 50, t, fit(t, "h", 38, w - 56), "h", st.accent)
    c.text(x + 28, y + 90, sub, fit(sub, "m", 28, w - 56), "m", INK)


def hero_merges(c, x, y, w, h, st):
    title(c, x, y + 58, "Five ways to bring a topic branch into main", st)
    g = 34
    cw, cy, ch = (w - 5 * g) / 6, y + 90, h - 120
    B, O, P = BLUE, ORANGE, PURPLE
    base = {"A": (0, 1, B, "A"), "B": (1, 1, B, "B")}
    specs = [
        ("Starting point", "main and topic diverged at B", {**base, "C": (2, 1, B, "C"), "D": (2, 0, O, "D"), "E": (3, 0, O, "E")},
         [("B", "A"), ("C", "B"), ("D", "B"), ("E", "D")], [("C", "main", B, "down"), ("E", "topic", O, "up")], "C exists only on main; D and E only on topic."),
        ("Merge commit", "git merge topic", {**base, "C": (2, 1, B, "C"), "D": (2, 0, O, "D"), "E": (3, 0, O, "E"), "M": (4, 1, P, "M")},
         [("B", "A"), ("C", "B"), ("D", "B"), ("E", "D"), ("M", "C"), ("M", "E")], [("M", "main", B, "down"), ("E", "topic", O, "up")], "M has two parents. Nothing is rewritten."),
        ("Fast-forward", "git merge --ff-only topic", {**base, "D": (2, 1, O, "D"), "E": (3, 1, O, "E")},
         [("B", "A"), ("D", "B"), ("E", "D")], [("E", "main", B, "down"), ("E", "topic", O, "up")], "Only if main has not moved (no C). No new commit."),
        ("No fast-forward", "git merge --no-ff topic", {**base, "D": (2, 0, O, "D"), "E": (3, 0, O, "E"), "M": (4, 1, P, "M")},
         [("B", "A"), ("D", "B"), ("E", "D"), ("M", "B"), ("M", "E")], [("M", "main", B, "down"), ("E", "topic", O, "up")], "Keeps the branch visible even without a C."),
        ("Squash", "git merge --squash topic && git commit", {**base, "C": (2, 1, B, "C"), "D": (2, 0, O, "D"), "E": (3, 0, O, "E"), "S": (3, 1, P, "S")},
         [("B", "A"), ("C", "B"), ("D", "B"), ("E", "D"), ("S", "C")], [("S", "main", B, "down"), ("E", "topic", O, "up")], "One ordinary commit S with the combined change."),
        ("Rebase, then fast-forward", "git rebase main topic", {**base, "C": (2, 1, B, "C"), "D": (2, 0, O, "D", 1), "E": (3, 0, O, "E", 1), "D'": (3, 1, P, "D'"), "E'": (4, 1, P, "E'")},
         [("B", "A"), ("C", "B"), ("D", "B"), ("E", "D"), ("D'", "C"), ("E'", "D'")], [("E'", "topic", O, "down")], "D and E are copied onto C with new hashes."),
    ]
    for i, (t, s, n, e, r, note) in enumerate(specs):
        cx = x + i * (cw + g)
        cell(c, cx, cy, cw, ch, t, s, st)
        dx = min(155, (cw - 170) / 4)
        graph(c, cx + 75, cy + 205, dx, 130, n, e, r, r=29, size=28)
        wraptext(c, cx + 28, cy + ch - 24 - (34 if width(note, "r", 28) > cw - 56 else 0), note, 28, cw - 56, color=MID)


def hero_rewrite(c, x, y, w, h, st):
    title(c, x, y + 58, "Before and after: rewriting makes new commits and moves the branch. Dashed commits remain in the reflog", st)
    g = 34
    cw, cy, ch = (w - 5 * g) / 6, y + 90, h - 120
    B, O, P = BLUE, ORANGE, PURPLE
    specs = [
        ("Amend", "git commit --amend",
         ({"A": (0, 0, B, "A"), "B": (1, 0, B, "B"), "C": (2, 0, B, "C")}, [("B", "A"), ("C", "B")], [("C", "main", B, "right")]),
         ({"A": (0, 0, B, "A"), "B": (1, 0, B, "B"), "C": (2, -.62, B, "C", 1), "C'": (2, .25, P, "C'")}, [("B", "A"), ("C", "B"), ("C'", "B")], [("C'", "main", B, "right")])),
        ("Rebase", "git rebase main topic",
         ({"A": (0, 0, B, "A"), "B": (1, 0, B, "B"), "D": (1, -.85, O, "D"), "E": (2, -.85, O, "E")}, [("B", "A"), ("D", "A"), ("E", "D")], [("B", "main", B, "right"), ("E", "topic", O, "right")]),
         ({"A": (0, 0, B, "A"), "B": (1, 0, B, "B"), "D'": (2, 0, P, "D'"), "E'": (3, 0, P, "E'")}, [("B", "A"), ("D'", "B"), ("E'", "D'")], [("B", "main", B, "up"), ("E'", "topic", O, "up")])),
        ("Transplant", "git rebase --onto main server client",
         ({"A": (0, 0, B, "A"), "B": (1, 0, B, "B"), "S": (1, -.85, GREEN, "S"), "C": (2, -.85, O, "C")}, [("B", "A"), ("S", "A"), ("C", "S")], [("B", "main", B, "right"), ("S", "server", GREEN, "up"), ("C", "client", O, "right")]),
         ({"A": (0, 0, B, "A"), "B": (1, 0, B, "B"), "S": (1, -.85, GREEN, "S"), "C'": (2, 0, P, "C'")}, [("B", "A"), ("S", "A"), ("C'", "B")], [("S", "server", GREEN, "right"), ("C'", "client", O, "right")])),
        ("Fixup with autosquash", "git rebase -i --autosquash A",
         ({"A": (0, 0, B, "A"), "B": (1, 0, B, "B"), "C": (2, 0, B, "C"), "f": (3, 0, AMBER, "f")}, [("B", "A"), ("C", "B"), ("f", "C")], [("f", "fixup! B", AMBER, "up")]),
         ({"A": (0, 0, B, "A"), "B'": (1, 0, P, "B'"), "C'": (2, 0, P, "C'")}, [("B'", "A"), ("C'", "B'")], [("C'", "main", B, "right")])),
        ("Cherry-pick", "git cherry-pick E",
         ({"A": (0, 0, B, "A"), "B": (1, 0, B, "B"), "D": (1, -.85, O, "D"), "E": (2, -.85, O, "E")}, [("B", "A"), ("D", "A"), ("E", "D")], [("B", "main", B, "right"), ("E", "topic", O, "right")]),
         ({"A": (0, 0, B, "A"), "B": (1, 0, B, "B"), "D": (1, -.85, O, "D"), "E": (2, -.85, O, "E"), "E'": (2, 0, P, "E'")}, [("B", "A"), ("D", "A"), ("E", "D"), ("E'", "B")], [("E'", "main", B, "right"), ("E", "topic", O, "right")])),
        ("Revert", "git revert B",
         ({"A": (0, 0, B, "A"), "B": (1, 0, RED, "B"), "C": (2, 0, B, "C")}, [("B", "A"), ("C", "B")], [("C", "main", B, "right")]),
         ({"A": (0, 0, B, "A"), "B": (1, 0, RED, "B"), "C": (2, 0, B, "C"), "R": (3, 0, P, "-B")}, [("B", "A"), ("C", "B"), ("R", "C")], [("R", "main", B, "up")])),
    ]
    for i, (t, s, a, b) in enumerate(specs):
        cx = x + i * (cw + g)
        cell(c, cx, cy, cw, ch, t, s, st)
        mid = cy + 110 + (ch - 110) / 2
        c.line(cx + 28, mid + 8, cx + cw - 28, mid + 8, "#DFE3E8", 2)
        c.text(cx + cw - 28, cy + 140, "before", 25, "i", MUTE, "end")
        c.text(cx + cw - 28, mid + 42, "after", 25, "i", MUTE, "end")
        for (n, e, r), by in ((a, mid - 52), (b, cy + ch - 66)):
            graph(c, cx + 66, by, 140, 125, n, e, r, r=27, size=26)


def hero_remotes(c, x, y, w, h, st):
    title(c, x, y + 58, "Triangular workflow: fetch from upstream, push to your fork", st)
    top, bh = y + 92, h - 124
    # three repos
    def repo(rx, rw, name, sub, col, refs, ry=top, rh=bh):
        c.rect(rx, ry, rw, rh, fill=WHITE, stroke=col, sw=4, r=8)
        c.text(rx + 26, ry + 48, name, 38, "h", col)
        c.text(rx + 26, ry + 84, sub, fit(sub, "m", 27, rw - 52), "m", MID)
        for i, (r, k) in enumerate(refs):
            c.rect(rx + 26, ry + 106 + i * 47, rw - 52, 40, fill="#EEF1F4", r=5)
            c.text(rx + 42, ry + 135 + i * 47, r, fit(r, "mb", 27, rw - 84), "mb", k)
    hh = (bh - 40) / 2
    repo(x, 760, "upstream", "https://example.com/project/app.git", PURPLE, [("refs/heads/main", PURPLE), ("refs/tags/v2.0", PURPLE)], top, hh)
    repo(x, 760, "origin (your fork)", "git@example.com:you/app.git", BLUE, [("refs/heads/main", BLUE), ("refs/heads/topic", ORANGE)], top + hh + 40, hh)
    lx = x + 1330
    repo(lx, 900, "Your clone", "~/src/app/.git", GREEN, [("refs/heads/main", GREEN), ("refs/heads/topic   (HEAD)", ORANGE), ("refs/remotes/upstream/main", PURPLE),
         ("refs/remotes/origin/main", BLUE), ("refs/remotes/origin/topic", BLUE), ("refs/tags/v2.0", PURPLE)])
    u, o = top + hh / 2, top + hh + 40 + hh / 2
    arrow(c, x + 772, u, lx - 12, u, PURPLE, 7, 26)
    c.text((x + 760 + lx) / 2, u - 18, "git fetch upstream", 32, "mb", INK, "middle")
    arrow(c, lx - 12, o - 40, x + 772, o - 40, ORANGE, 7, 26)
    c.text((x + 760 + lx) / 2, o - 58, "git push -u origin topic", 32, "mb", INK, "middle")
    arrow(c, x + 772, o + 62, lx - 12, o + 62, BLUE, 7, 26)
    c.text((x + 760 + lx) / 2, o + 44, "git fetch origin", 32, "mb", INK, "middle")
    arrow(c, x + 380, top + hh + 38, x + 380, top + hh + 2, MUTE, 6, 22)
    c.text(x + 405, top + hh + 31, "pull request", 28, "i", MID)
    # refspec anatomy
    rx, rw = lx + 990, x + w - lx - 990
    c.rect(rx, top, rw, bh, fill=WHITE, r=8)
    c.text(rx + 36, top + 54, "Anatomy of a refspec", 38, "h", st.accent)
    s, sz = "+refs/heads/*:refs/remotes/origin/*", 66
    sz = fit(s, "mb", 58, rw * .5 - 50)
    cwid, sx, sy = width("0", "mb", sz), rx + 50, top + 152
    parts = [("+", RED, "force", "update even when not a fast-forward"), ("refs/heads/*", GREEN, "source", "for fetch: refs on the remote. For push: your refs"),
             (":", MUTE, "", ""), ("refs/remotes/origin/*", BLUE, "destination", "for fetch: refs in your clone. For push: refs on the remote")]
    pos, k = sx, 0
    for p, col, n, d in parts:
        pw = len(p) * cwid
        c.text(pos, sy, p, sz, "mb", col)
        if n:
            c.line(pos + 3, sy + 22, pos + pw - 3, sy + 22, col, 6)
            yy = sy + 82 + k * 54
            c.text(rx + 50, yy, n, 32, "b", col)
            c.text(rx + 250, yy, d, fit(d, "r", 32, rw * .54 - 290), "r", INK)
            k += 1
        pos += pw
    yy = sy + 82 + 3 * 54 + 14
    for a, b in [("git push origin topic:review", "push local topic to remote branch review"), ("git push origin :old", "empty source deletes; same as --delete old"),
                 ("git fetch origin '^refs/heads/tmp/*'", "a leading ^ excludes matching refs")]:
        if yy < top + bh - 10:
            c.text(rx + 50, yy, a, 29, "mb", INK)
            c.text(rx + 50 + width("0" * 38, "mb", 29), yy, b, fit(b, "r", 30, rw * .54 - 80 - width("0" * 38, "mb", 29)), "r", MID)
        yy += 46
    refspec_examples(c, rx + rw * .54, top + 130, rw * .46 - 36, st)


def refspec_examples(c, x, y, w, st):
    c.text(x, y, "More patterns", 32, "b", st.accent)
    rows = [("main:main", "one branch, by name"), ("HEAD:refs/heads/new", "create a remote branch from HEAD"), ("+topic", "force this ref only"),
            ("refs/tags/*:refs/tags/*", "all tags"), ("refs/pull/*/head:refs/remotes/pr/*", "every GitHub pull request"), ("refs/notes/*:refs/notes/*", "share notes")]
    for i, (a, b) in enumerate(rows):
        c.text(x, y + 56 + i * 58, a, 28, "mb", INK)
        c.text(x + width("0" * 37, "mb", 28), y + 56 + i * 58, b, fit(b, "r", 30, w - width("0" * 37, "mb", 28)), "r", MID)


def callouts(c, x, y, lines, notes, size, notex, st, notew):
    """Monospace lines with numbered notes to the right. lines: (text,color[,note])"""
    lh = size * 1.42
    for i, (t, col, *n) in enumerate(lines):
        by = y + i * lh
        c.text(x, by, t, size, "mb" if n else "m", col)
        if n:
            x1 = x + width(t, "mb", size) + 18
            c.line(x1, by - size * .3, notex - 16, by - size * .3, st.accent, 2.5, [3, 9])
            c.text(notex, by, n[0], fit(n[0], "r", size * 1.05, notew), "r", INK)


def hero_log(c, x, y, w, h, st):
    half = w * .52
    title(c, x, y + 58, "Reading git log --graph --oneline --decorate", st)
    c.rect(x, y + 88, half - 40, h - 118, fill=WHITE, r=8)
    rows = [("e4f1c2a", "(HEAD -> main, origin/main) Merge branch 'search'", 0, "HEAD is on main, level with origin/main"),
            ("9b03d71", "(search) Rank exact matches first", 1, "tip of the search branch"),
            ("51c8e90", "Add search index", 1, ""),
            ("c77a410", "Fix date parsing in reports", 0, "made on main meanwhile"),
            ("08d2b6f", "(tag: v2.1) Release 2.1", 0, "a tag; both sides start here"),
            ("7aa91e3", "Cache rendered pages", 0, "")]
    lh, sz = (h - 160) / 6, 32
    gx, gy = x + 60, y + 88 + lh * .62
    p = [(gx + r[2] * 70, gy + i * lh) for i, r in enumerate(rows)]
    for a, b, col in ((0, 3, BLUE), (3, 4, BLUE), (4, 5, BLUE), (0, 1, ORANGE), (1, 2, ORANGE), (2, 4, ORANGE)):
        (x1, y1), (x2, y2) = p[a], p[b]
        if x1 == x2:
            c.line(x1, y1, x2, y2, col, 7)
        else:
            c.path([("M", x1, y1), ("C", x1, (y1 + y2) / 2, x2, (y1 + y2) / 2, x2, y2)], None, col, 7)
    for i, r in enumerate(rows):
        c.circle(*p[i], 15, fill=ORANGE if r[2] else BLUE, stroke=WHITE, sw=3)
        t = [(r[0] + " ", "mb", sz, AMBER)]
        rest = r[1]
        if rest[0] == "(":
            d, rest = rest[:rest.index(")") + 1], rest[rest.index(")") + 1:]
            t.append((d, "mb", sz, GREEN))
        else:
            rest = rest
        t.append((rest, "m", sz, INK))
        c.text(gx + 120, p[i][1] + 11, t, sz)
        if r[3]:
            end = gx + 120 + sum(width(a, b, s) for a, b, s, _ in t) + 22
            nx = x + half - 70 - 590
            c.line(end, p[i][1], max(nx - 14, end), p[i][1], st.accent, 2.5, [3, 9])
            c.text(max(nx, end + 10), p[i][1] + 11, r[3], 31, "i", st.accent)
    x2 = x + half
    title(c, x2, y + 58, "What one commit records: git log -1 --format=fuller", st)
    c.rect(x2, y + 88, w - half, h - 118, fill=WHITE, r=8)
    L = [("commit 9b03d7142c6f1e0b2a…", AMBER, "hash of everything below, plus tree and parents"),
         ("Author:     Ana Ruiz <ana@example.com>", INK, "who wrote the change   %an %ae"),
         ("AuthorDate: Tue Sep 1 10:12:44 2026 +0200", INK, "kept by rebase and cherry-pick   %ad"),
         ("Commit:     Li Wei <li@example.com>", INK, "who applied it   %cn %ce"),
         ("CommitDate: Wed Sep 2 08:30:01 2026 +0800", INK, "reset by every rewrite   %cd"),
         ("    Rank exact matches first", INK, "the subject: keep it near 50 characters   %s"),
         ("", INK),
         ("    Partial hits crowded out exact ones.", INK, "the body: explain why, wrap at 72   %b"),
         ("    Reviewed-by: Sam Oduya <sam@example.com>", INK, "a trailer   %(trailers)")]
    s2 = min(31, (h - 160) / 9 / 1.42)
    callouts(c, x2 + 36, y + 88 + (h - 118 - 9 * s2 * 1.42) / 2 + s2, L, None, s2, x2 + 36 + width("0" * 46, "mb", s2), st, w - half - 72 - width("0" * 46, "mb", s2))


def hero_revs(c, x, y, w, h, st):
    title(c, x, y + 58, "Naming ancestors: ^n picks the n-th parent, ~n follows first parents n times", st)
    cw = w * .49
    c.rect(x, y + 88, cw, h - 118, fill=WHITE, r=8)
    # oldest at left; A is the newest, at right. Parent order runs top to bottom.
    ys = y + 88 + (h - 118) / 2
    sx = cw / 4.7
    P = {"A": (3.75, 0), "B": (2.65, -.55), "C": (2.65, .95), "D": (1.55, -1.1), "E": (1.55, -.1), "F": (1.55, .8),
         "G": (.45, -1.35), "H": (.45, -.65), "I": (.45, .45), "J": (.45, 1.15)}
    sy = (h - 118) / 3.4
    pos = {k: (x + a * sx, ys + b * sy) for k, (a, b) in P.items()}
    for ch, pa in [("A", "B"), ("A", "C"), ("B", "D"), ("B", "E"), ("B", "F"), ("C", "F"), ("D", "G"), ("D", "H"), ("F", "I"), ("F", "J")]:
        (x1, y1), (x2, y2) = pos[pa], pos[ch]
        m = (x1 + x2) / 2
        first = (ch, pa) in [("A", "B"), ("B", "D"), ("D", "G")]
        c.path([("M", x1, y1), ("C", m, y1, m, y2, x2, y2)], None, st.accent if first else GREY, 9 if first else 5)
    names = {"A": "A  =  A^0  =  @", "B": "A^  =  A~1", "C": "A^2", "D": "A^^  =  A~2", "E": "A^^2  =  B^2", "F": "B^3  =  A^2^", "G": "A~3  =  D^",
             "H": "D^2  =  A~2^2", "I": "F^  =  B^3^", "J": "F^2"}
    for k, (px, py) in pos.items():
        c.circle(px, py, 30, fill=st.accent if k in "ABDG" else MID, stroke=WHITE, sw=4)
        c.text(px, py + 11, k, 31, "mb", WHITE, "middle")
        c.text(px, py + 62, names[k], 25, "mb", INK, "middle")
    c.text(x + cw - 26, y + h - 52, "Thick line: first parents, followed by ~ and by --first-parent. Older commits are to the left.", 27, "i", MID, "end")
    # ranges
    x2, g = x + cw + 34, 30
    rw = (w - cw - 34 - 2 * g) / 3
    for i, (t, d, sel) in enumerate([("main..topic", "On topic but not on main. Same as ^main topic", "DE"), ("topic..main", "On main but not on topic", "CF"),
                                     ("main...topic", "On either side but not both (symmetric)", "CDEF")]):
        cx = x2 + i * (rw + g)
        c.rect(cx, y + 88, rw, h - 118, fill=WHITE, r=8)
        c.text(cx + 28, y + 146, t, 44, "mb", st.accent)
        wraptext(c, cx + 28, y + 192, d, 31, rw - 56, color=MID)
        n = {k: v if k in sel else v[:4] + (1,) for k, v in {"A": (0, 1, BLUE, "A"), "B": (1, 1, BLUE, "B"), "C": (2, 1, BLUE, "C"), "F": (3, 1, BLUE, "F"), "D": (2, 0, ORANGE, "D"), "E": (3, 0, ORANGE, "E")}.items()}
        graph(c, cx + 75, y + h - 252, (rw - 170) / 3, 130, n, [("B", "A"), ("C", "B"), ("F", "C"), ("D", "B"), ("E", "D")],
              [("F", "main", BLUE, "down"), ("E", "topic", ORANGE, "up")], r=30, size=28)


def hero_diff(c, x, y, w, h, st):
    title(c, x, y + 58, "Anatomy of a diff", st)
    c.rect(x, y + 88, w, h - 118, fill=WHITE, r=8)
    L = [("diff --git a/src/report.py b/src/report.py", INK, "the two paths compared. a/ is the old side, b/ the new (diff.noPrefix, diff.mnemonicPrefix change this)"),
         ("index 3f1c9ab..c04e77d 100644", INK, "abbreviated blob hashes before and after, and the file mode. 100755 is executable, 120000 a symlink, 160000 a submodule"),
         ("--- a/src/report.py", RED, "old file; /dev/null when the file was created"),
         ("+++ b/src/report.py", GREEN, "new file; /dev/null when the file was deleted"),
         ("@@ -18,6 +18,7 @@ def summary(rows):", BLUE, "hunk header: old start,length and new start,length, then the enclosing function found by the userdiff driver"),
         ("     total = 0", INK, "context lines start with a space; -U<n> sets how many are shown (default 3)"),
         ("     for row in rows:", INK),
         ("-        total += row.amount", RED, "removed line"),
         ("+        if row.valid:", GREEN, "added lines: the hunk grows from 6 lines to 7"),
         ("+            total += row.amount", GREEN),
         ("     average = total / len(rows)", INK),
         ("     return total, average", INK, "unchanged again, and the hunk ends after the trailing context"),
         (" ", INK)]
    L = L[:-1]
    n = len(L)
    sz = min(36, (h - 150) / n / 1.42)
    nx = x + 44 + width("0" * 45, "mb", sz)
    split = x + w * .665
    callouts(c, x + 44, y + 88 + (h - 118 - n * sz * 1.42) / 2 + sz, L, None, sz, nx, st, split - nx - 50)
    c.line(split, y + 118, split, y + h - 60, "#DFE3E8", 3)
    c.text(split + 44, y + 146, "Other lines you may meet", 38, "h", st.accent)
    X = [("new file mode 100644", "the file was created"), ("deleted file mode 100644", "the file was removed"), ("old mode 100644 / new mode 100755", "became executable"),
         ("similarity index 93%", "rename or copy detected"), ("rename from old.py / rename to new.py", "its two names"), ("dissimilarity index 88%", "a near-total rewrite, with -B"),
         ("Binary files a/x.png and b/x.png differ", "use --binary for content"), ("-Subproject commit 51c8e90…", "a submodule moved"), ("\\ No newline at end of file", "applies to the line above")]
    rh = (h - 250) / len(X)
    for i, (a, b) in enumerate(X):
        yy = y + 210 + i * rh
        c.text(split + 44, yy, a, 28, "mb", INK)
        c.text(split + 44 + width("0" * 41, "mb", 28), yy, b, fit(b, "r", 30, x + w - split - 70 - width("0" * 41, "mb", 28)), "r", MID)


def hero_undo(c, x, y, w, h, st):
    title(c, x, y + 58, "What do you want to undo?", st)
    cols = [("Edits in a file", "not staged", "git restore <file>", "Overwrites the file from the index. The edits are gone for good.", RED),
            ("Staged changes", "not committed", "git restore --staged <file>", "Unstages. The file on disk keeps your edits.", GREEN),
            ("The last commit", "not pushed", "git commit --amend", "Replaces it. To reopen it instead: git reset --soft HEAD~1", AMBER),
            ("An older commit", "not pushed", "git rebase -i <commit>^", "Drop, edit, reword or squash it. Or: git history drop <commit>", AMBER),
            ("A pushed commit", "others have it", "git revert <commit>", "Adds an opposite commit. Shared history stays intact.", GREEN),
            ("A merge or rebase", "still in progress", "git merge --abort", "Also rebase, cherry-pick, revert, am. Returns to the start.", GREEN),
            ("A finished reset", "or rebase, or merge", "git reset --keep ORIG_HEAD", "Or pick an older position from the reflog: HEAD@{n}", AMBER),
            ("A deleted branch", "or lost commits", "git branch <name> <hash>", "Find the hash with git reflog, or git fsck --lost-found", GREEN)]
    g, n = 26, len(cols)
    cw, cy = (w - g * (n - 1)) / n, y + 150
    c.line(x + cw / 2, y + 100, x + w - cw / 2, y + 100, st.accent, 6)
    for i, (a, b, cmd, d, col) in enumerate(cols):
        cx = x + i * (cw + g)
        arrow(c, cx + cw / 2, y + 100, cx + cw / 2, cy - 2, st.accent, 6, 22)
        c.rect(cx, cy, cw, y + h - 34 - cy, fill=WHITE, r=8)
        c.rect(cx, y + h - 44, cw, 10, fill=col)
        c.text(cx + 24, cy + 52, a, fit(a, "h", 40, cw - 48), "h", INK)
        c.text(cx + 24, cy + 92, b, 31, "r", MID)
        c.rect(cx + 14, cy + 116, cw - 28, 62, fill="#EEF1F4")
        c.text(cx + 24, cy + 157, cmd, fit(cmd, "mb", 32, cw - 48), "mb", INK)
        wraptext(c, cx + 24, cy + 222, d, 31, cw - 48)
    lx = x + w
    for s, col in (("destroys work that was never committed", RED), ("rewrites history; recoverable", AMBER), ("safe", GREEN)):
        lx -= width(s, "r", 30)
        c.text(lx, y + 56, s, 30, "r", INK)
        lx -= 40
        c.rect(lx, y + 34, 26, 26, fill=col)
        lx -= 44


def hero_objects(c, x, y, w, h, st):
    title(c, x, y + 58, "Refs point to commits, commits to trees, trees to blobs. Every arrow is a hash", st)
    top, mid = y + 96, y + 96 + (h - 130) / 2
    xs = [x + w * f for f in (0, .155, .335, .535, .745)]
    bw = [w * .115, w * .135, w * .155, w * .165, w * .255]

    def box(bx, by, bwid, head, lines, col, bh=None):
        bh = bh or 64 + len(lines) * 40 + 12
        c.rect(bx, by, bwid, bh, fill=WHITE, stroke=col, sw=4, r=8)
        c.rect(bx, by, bwid, 52, fill=col, r=8)
        c.rect(bx, by + 26, bwid, 26, fill=col)
        c.text(bx + 20, by + 37, head, fit(head, "mb", 30, bwid - 40), "mb", WHITE)
        for i, l in enumerate(lines):
            c.text(bx + 20, by + 88 + i * 40, l, fit(l, "m", 28, bwid - 40), "m", INK)
        return by, bh
    low = y + h - 34
    box(xs[0], top, bw[0], "HEAD", ["ref: refs/heads/main"], MID)
    box(xs[0], low - 116, bw[0], "refs/tags/v1.0", ["e5d1…"], AMBER)
    box(xs[1], top, bw[1], "refs/heads/main", ["9b03…"], MID)
    box(xs[1], low - 236, bw[1], "tag  e5d1…", ["object 51c8…", "type commit", "tag v1.0", "tagger Ana Ruiz"], AMBER)
    box(xs[2], top, bw[2], "commit  9b03…", ["tree 7e2a…", "parent 51c8…", "author Ana Ruiz"], GREEN)
    box(xs[2], low - 196, bw[2], "commit  51c8…", ["tree c1f0…", "author Ana Ruiz", "committer Ana Ruiz"], GREEN)
    box(xs[3], top, bw[3], "tree  7e2a…", ["100644 blob a906… README", "040000 tree 18bd… src"], BLUE)
    box(xs[3], low - 156, bw[3], "tree  c1f0…", ["100644 blob a906… README", "040000 tree 5d0c… src"], BLUE)
    box(xs[4], top, bw[4], "blob  a906…", ["# Demo   (contents only; the name is in the tree)"], PURPLE)
    m1 = top + 148
    box(xs[4], m1, bw[4], "tree 18bd…  →  blob 63f1…", ["src/main.c, current version"], PURPLE)
    box(xs[4], low - 116, bw[4], "tree 5d0c…  →  blob 2a44…", ["src/main.c, previous version"], PURPLE)
    A = lambda x1, y1, x2, y2, col: arrow(c, x1 + 4, y1, x2 - 4, y2, col, 5, 20)
    A(xs[0] + bw[0], top + 78, xs[1], top + 78, MID)
    A(xs[1] + bw[1], top + 78, xs[2], top + 60, MID)
    A(xs[0] + bw[0], low - 50, xs[1], low - 50, AMBER)
    A(xs[1] + bw[1], low - 150, xs[2], low - 130, AMBER)
    A(xs[2] + bw[2], top + 80, xs[3], top + 60, GREEN)
    A(xs[2] + bw[2], low - 108, xs[3], low - 100, GREEN)
    arrow(c, xs[2] + bw[2] / 2, top + 200, xs[2] + bw[2] / 2, low - 200, GREEN, 5, 20)
    c.text(xs[2] + bw[2] / 2 + 18, (top + low) / 2 + 12, "parent", 27, "i", MID)
    A(xs[3] + bw[3], top + 78, xs[4], top + 60, BLUE)
    A(xs[3] + bw[3], top + 118, xs[4], m1 + 56, BLUE)
    A(xs[3] + bw[3], low - 42, xs[4], low - 42, BLUE)
    arrow(c, xs[3] + bw[3] + 4, low - 92, xs[4] - 4, top + 102, BLUE, 5, 20, [14, 10])
    s = "README did not change, so both trees share one blob"
    c.text(xs[3], (top + 164 + low - 156) / 2 + 10, s, fit(s, "i", 27, bw[3] + 30), "i", MID)


def hero_clones(c, x, y, w, h, st):
    title(c, x, y + 58, "What each kind of clone downloads", st)
    c.text(x + w, y + 56, "circle: commit    triangle: tree    square: blob    outline: fetched later, on demand    missing: not part of the clone", 30, "r", MID, "end")
    kinds = [("Full", "git clone <url>", "Everything. Works offline. Use it unless size is a problem.", "fff", 0),
             ("Blobless", "git clone --filter=blob:none <url>", "All commits and trees; older file contents arrive on demand. Best for developers.", "ffo", 0),
             ("Treeless", "git clone --filter=tree:0 <url>", "Commits only, rest on demand. Good for CI that needs history; slow for log on paths.", "foo", 0),
             ("Shallow", "git clone --depth=1 <url>", "History is cut off. Good for throw-away builds. Deepen with git fetch --unshallow", "fff", 1),
             ("Blobless and sparse", "git clone --filter=blob:none --sparse <url>", "Also checks out only chosen directories. Best for monorepos.", "ffo", 2)]
    g = 34
    cw, cy, ch = (w - 4 * g) / 5, y + 88, h - 118
    for i, (t, cmd, d, f3, mode) in enumerate(kinds):
        cx = x + i * (cw + g)
        cell(c, cx, cy, cw, ch, t, cmd, st)
        sx = (cw - 160) / 4
        y0, dy = cy + 150, (ch - 290) / 2
        for k in range(5):
            px, last = cx + 80 + k * sx, k == 4
            if mode == 1 and not last:
                continue
            if k < 4:
                c.line(px, y0, px + sx, y0, GREEN, 5)
            c.line(px, y0, px, y0 + 2 * dy, "#C9CFD6", 4)
            c.circle(px, y0, 21, fill=GREEN)
            on = f3[1] == "f" or last
            c.path([("M", px, y0 + dy - 24), ("L", px + 26, y0 + dy + 20), ("L", px - 26, y0 + dy + 20), ("Z",)], fill=BLUE if on else WHITE, stroke=BLUE, sw=4)
            on = f3[2] == "f" or last
            if mode == 2 and last:
                c.rect(px - 22, y0 + 2 * dy - 20, 20, 40, fill=PURPLE, stroke=PURPLE, sw=4)
                c.rect(px + 2, y0 + 2 * dy - 20, 20, 40, fill=WHITE, stroke=PURPLE, sw=4)
            else:
                c.rect(px - 21, y0 + 2 * dy - 20, 42, 42, fill=PURPLE if on else WHITE, stroke=PURPLE, sw=4)
        wraptext(c, cx + 28, cy + ch - 62, d, 28, cw - 56, color=MID, lead=1.22)


def hero_hooks(c, x, y, w, h, st):
    title(c, x, y + 58, "When hooks run. Filled stops can veto the operation; open stops are notifications", st)
    lines = [("git commit", ORANGE, [("pre-commit", 1), ("prepare-commit-msg", 1), ("commit-msg", 1), ("reference-transaction", 1), ("post-commit", 0)]),
             ("git merge", PURPLE, [("pre-merge-commit", 1), ("prepare-commit-msg", 1), ("commit-msg", 1), ("reference-transaction", 1), ("post-merge", 0)]),
             ("git rebase", AMBER, [("pre-rebase", 1), ("post-checkout", 0), ("reference-transaction", 1), ("post-rewrite", 0)]),
             ("git am", GREY, [("applypatch-msg", 1), ("pre-applypatch", 1), ("reference-transaction", 1), ("post-applypatch", 0)]),
             ("git push", BLUE, [("pre-push", 1), ("pre-receive", 1), ("update", 1), ("reference-transaction", 1), ("post-receive", 0), ("post-update", 0)])]
    cy0, rh = y + 150, (h - 200) / 4.4
    x0 = x + 330
    step = (w - 330 - 260) / 5
    # server zone for push
    py = cy0 + 4 * rh
    c.rect(x0 + step * .62, py - 66, step * 4.9, 112, fill=WHITE, r=8)
    c.text(x0 + step * .62 + 20, py + 34, "on the server", 27, "i", BLUE)
    for i, (cmd, col, stops) in enumerate(lines):
        ly = cy0 + i * rh
        c.text(x, ly + 12, cmd, 38, "mb", INK)
        c.line(x0 - 70, ly, x0 + step * (len(stops) - 1), ly, col, 12)
        for k, (n, veto) in enumerate(stops):
            px = x0 + k * step
            c.circle(px, ly, 20, fill=col if veto else WHITE, stroke=col if not veto else WHITE, sw=8 if not veto else 4)
            c.text(px, ly - 34, n, 32, "mb", INK, "middle")


def hero_protocol(c, x, y, w, h, st):
    half = (w - 60) / 2
    def seq(sx, name, client, server, msgs, col):
        title(c, sx, y + 58, name, st)
        ty, by = y + 150, y + h - 74
        c.rect(sx, ty - 34, half, 46, fill=col, r=6)
        c.text(sx + 20, ty, client, 32, "b", WHITE)
        c.rect(sx, by - 12, half, 46, fill=MID, r=6)
        c.text(sx + 20, by + 22, server, 32, "b", WHITE)
        n = len(msgs)
        mw = (half - 40) / n
        for i, (d, t, s) in enumerate(msgs):
            ax = sx + 34 + i * mw
            y1, y2 = ty + 18, by - 18
            (arrow)(c, ax, y1 if d else y2, ax + 50, y2 if d else y1, col if d else MID, 6, 22)
            m = (y1 + y2) / 2
            tw = mw - 78
            sz = fit(t, "mb", 30, tw)
            c.text(ax + 66, m - 52, t, sz, "mb", INK)
            wraptext(c, ax + 66, m - 14, s, 28, tw, color=MID, lead=1.2)
    seq(x, "git fetch, protocol version 2", "Client   git fetch", "Server   git upload-pack", [
        (1, "version=2", "asks for protocol v2"), (0, "capabilities", "ls-refs, fetch, object-format"), (1, "ls-refs", "with ref prefixes from the refspec"),
        (0, "ref list", "only refs that match"), (1, "want / have", "wanted tips, commits it already has"), (0, "packfile", "a thin pack of missing objects")], BLUE)
    seq(x + half + 60, "git push", "Client   git push", "Server   git receive-pack", [
        (0, "ref list", "current refs and capabilities"), (1, "commands", "old hash, new hash, ref; maybe a signed push certificate"), (1, "packfile", "objects the server lacks"),
        (0, "checks", "fsck, quarantine, pre-receive and update hooks"), (0, "report-status", "ok or rejected, per ref")], ORANGE)


# ------------------------------------------------------------- timelines
def timeline(c, x, y, w, h, st, heading, items, t0, t1, eras=()):
    """items: (version, 'YYYY-MM-DD', label or '')"""
    D = datetime.date.fromisoformat
    a, b = D(t0).toordinal(), D(t1).toordinal()
    X = lambda d: x + 40 + (w - 80) * (D(d).toordinal() - a) / (b - a)
    title(c, x, y + 58, heading, st)
    ax = y + 88 + (h - 118) * .52
    for s, e, n, col in eras:
        c.rect(X(s), ax - 15, X(e) - X(s), 30, fill=col)
        c.text((X(s) + X(e)) / 2, ax + 10, n, 25, "b", WHITE, "middle")
    if not eras:
        c.line(x, ax, x + w, ax, st.accent, 10)
    for yr in range(D(t0).year, D(t1).year + 2):
        d = f"{yr}-01-01"
        if D(t0) <= D(d) <= D(t1):
            c.line(X(d), y + h - 72, X(d), y + h - 48, MUTE, 3)
            c.text(X(d) + 10, y + h - 46, str(yr), 30, "b", MID)
    c.line(x, y + h - 72, x + w, y + h - 72, MUTE, 2)
    # place labels on alternating levels, each at the nearest level with free space
    lv = {}
    vs, ls = (33, 29) if len(items) > 16 else (40, 35)
    levels = [ax - 78, ax + 98, ax - 178, ax + 198] if h > 600 else [ax - 78, ax + 98]
    for i, (v, d, lab) in enumerate(items):
        px = X(d)
        wd = max(width(v, "h", vs), width(lab, "r", ls)) + 30
        lx = min(max(px - 14, x), x + w - wd)
        order = levels[i % 2:] + levels[:i % 2]
        for ly in order:
            if lv.get(ly, -1e9) <= lx:
                break
        else:
            ly = min(levels, key=lambda q: lv.get(q, -1e9))
            lx = lv[ly]
            if lx + wd > x + w + 60:
                raise ValueError(f"timeline overflow at {v}")
        lv[ly] = lx + wd
        up = ly < ax
        c.line(px, ax, px, ly + (50 if up else -36), st.accent, 2.5)
        if lx > px:
            c.line(px, ly + (50 if up else -36), lx + 8, ly + (50 if up else -36), st.accent, 2.5)
        c.circle(px, ax, 14, fill=WHITE, stroke=st.accent, sw=6)
        c.text(lx, ly, v, vs, "h", st.accent)
        c.text(lx, ly + ls * 1.12, lab, ls, "r", INK)


def hero_t16(c, x, y, w, h, st):
    timeline(c, x, y, w, h, st, "From first commit to Git 1.9", [
        ("First commit", "2005-04-07", "by Linus Torvalds"), ("0.99", "2005-07-10", "first tagged release"), ("1.0", "2005-12-21", "Junio Hamano maintains"), ("1.4", "2006-06-10", "reflogs"),
        ("1.5.0", "2007-02-14", "detached HEAD, reflog on"), ("1.5.3", "2007-09-02", "submodules"), ("1.6.0", "2008-08-17", "dashed commands leave PATH"),
        ("1.6.6", "2009-12-23", "smart HTTP"), ("1.7.0", "2010-02-12", "sparse checkout"), ("1.7.2", "2010-07-21", "checkout --orphan"), ("1.7.10", "2012-04-06", "merge opens editor"), ("1.8.2", "2013-03-13", "pre-push, check-ignore"), ("1.8.5", "2013-11-27", "force-with-lease"), ("1.9", "2014-02-14", "shallow clones improve")],
        "2005-02-01", "2014-08-01")


def hero_t17(c, x, y, w, h, st):
    timeline(c, x, y, w, h, st, "Git 2.0 to 2.19, plotted by release date", [
        ("2.0", "2014-05-28", "push.default=simple"), ("2.1", "2014-08-15", "replace --graft"), ("2.2", "2014-11-26", "signed push"), ("2.3", "2015-02-05", "push to checkout"),
        ("2.4", "2015-04-30", "atomic push"), ("2.5", "2015-07-27", "worktrees"), ("2.6", "2015-09-28", "fsck severities"), ("2.7", "2016-01-04", "ref filtering"),
        ("2.8", "2016-03-28", "parallel submodules"), ("2.9", "2016-06-13", "hooksPath"), ("2.10", "2016-09-02", "push progress"), ("2.11", "2016-11-29", "smarter abbreviations"),
        ("2.12", "2017-02-24", "rebase --quit"), ("2.13", "2017-05-09", "includeIf, SHA-1DC"), ("2.14", "2017-08-04", "PCRE v2"), ("2.15", "2017-10-30", "moved-line colours"),
        ("2.16", "2018-01-17", "describe blobs"), ("2.17", "2018-04-02", "partial clone"), ("2.18", "2018-06-21", "protocol v2"), ("2.19", "2018-09-10", "range-diff")],
        "2014-04-01", "2018-12-31")


def hero_t18(c, x, y, w, h, st):
    timeline(c, x, y, w, h, st, "Git 2.20 to 2.34, plotted by release date", [
        ("2.20", "2018-12-09", "rebase in C"), ("2.21", "2019-02-24", "date=human"), ("2.22", "2019-06-07", "branch --show-current"), ("2.23", "2019-08-16", "switch and restore"),
        ("2.24", "2019-11-04", "commit-graph on"), ("2.25", "2020-01-13", "sparse-checkout"), ("2.26", "2020-03-22", "protocol v2 default"), ("2.27", "2020-05-31", "pull asks for a strategy"),
        ("2.28", "2020-07-26", "init.defaultBranch"), ("2.29", "2020-10-19", "SHA-256 repositories"), ("2.30", "2020-12-27", "force-if-includes"), ("2.31", "2021-03-15", "background maintenance"),
        ("2.32", "2021-06-06", "commit --trailer"), ("2.33", "2021-08-16", "ort, opt-in"), ("2.34", "2021-11-14", "ort default, SSH signing")],
        "2018-10-15", "2022-02-01")


def hero_t19(c, x, y, w, h, st):
    timeline(c, x, y, w, h, st, "Git 2.35 to 2.47, plotted by release date", [
        ("2.35", "2022-01-24", "zdiff3, stash --staged"), ("2.36", "2022-04-17", "remerge-diff"), ("2.37", "2022-06-27", "cruft packs, fsmonitor"),
        ("2.38", "2022-10-02", "scalar, update-refs"), ("2.39", "2022-12-12", "shortlog by group"), ("2.40", "2023-03-12", "check-attr --source"), ("2.41", "2023-06-01", "fetch --porcelain"),
        ("2.42", "2023-08-21", "for-each-ref --exclude"), ("2.43", "2023-11-20", "repack --filter"), ("2.44", "2024-02-22", "replay"), ("2.45", "2024-04-29", "reftable"),
        ("2.46", "2024-07-29", "git config get/set"), ("2.47", "2024-10-06", "incremental MIDX")], "2021-12-15", "2025-01-01")


def hero_t20(c, x, y, w, h, st):
    timeline(c, x, y, w, h, st, "Git 2.48 to today, and the road to 3.0", [
        ("2.48", "2025-01-10", "remote HEAD tracking"), ("2.49", "2025-03-14", "backfill, first Rust"), ("2.50", "2025-06-15", "merge-tree --quiet"), ("2.51", "2025-08-17", "stash export/import"),
        ("2.52", "2025-11-17", "last-modified, repo"), ("2.53", "2026-02-01", "data model manual"), ("2.54", "2026-04-19", "git history, config hooks"), ("2.55", "2026-06-29", "Rust on by default"),
        ("2.56", "2026-09-27", "add --resolved"), ("2.98-rc2", "2026-12-13", "pre-release for 3.0")], "2024-12-15", "2027-03-01")


# --------------------------------------------------------- inline diagrams
def inline(name, w, st):
    return globals()["in_" + name.replace("-", "_")](w, st)


def in_message(w, st):
    """Commit message shape: each part of the message under its explanation."""
    s = st.mono
    parts = [("Subject: imperative, about 50 characters, no full stop", ["Fix overflow in invoice totals"]),
             ("Blank line: required, tools rely on it", [""]),
             ("Body: what was wrong and why this fix, wrapped at 72", ["Totals above 2^31 wrapped round because", "the sum used a 32-bit integer."]),
             ("Trailers: key, colon, value; git commit -s or --trailer", ["", "Fixes: #482", "Signed-off-by: Ana Ruiz <ana@example.com>"])]
    bar, gap = s * .35, s * .55
    s = min(s, fit("0" * 42, "m", s, w - bar - s))
    s2 = min(st.body * .9, *(fit(n, "i", st.body, w) for n, _ in parts))
    lh, nh = s * 1.5, s2 * 1.45
    total = sum(nh + len(t) * lh + s * .6 + gap for _, t in parts) - gap

    def draw(c, x, y):
        for i, (note, text) in enumerate(parts):
            c.text(x, y + s2, note, s2, "i", st.accent)
            y += nh
            h = len(text) * lh + s * .6
            c.rect(x, y, w, h, fill="#EEF1F4")
            c.rect(x, y, bar, h, fill=st.accent)
            for j, t in enumerate(text):
                if t:
                    c.text(x + bar + s * .6, y + s * 1.3 + j * lh, t, s, "mb" if i == 0 else "m", INK)
            y += h + gap
    return total, draw


def in_conflict(w, st):
    s = st.mono
    rows = [("<<<<<<< HEAD", RED, "start of your side (current branch)"), ("timeout = 30", INK, "what you have"), ("||||||| 3c1f9ab", MUTE, "common ancestor (diff3 and zdiff3 only)"),
            ("timeout = 10", MUTE, "what both sides started from"), ("=======", RED, "divider"), ("timeout = 60", INK, "what they have"), (">>>>>>> topic", RED, "end of their side (being merged)")]
    lh = s * 1.6
    col = width("0" * 18, "m", s) + s * 1.4

    def draw(c, x, y):
        c.rect(x, y, col - s * .4, lh * len(rows) + s * .8, fill="#EEF1F4")
        for i, (a, k, b) in enumerate(rows):
            by = y + s * 1.4 + i * lh
            c.text(x + s * .6, by, a, s, "mb", k)
            c.text(x + col, by, b, st.body, "r", INK)
    return lh * len(rows) + s * .8, draw


def in_bisect(w, st):
    n, h = 16, st.body * 7.6

    def draw(c, x, y):
        dx = (w - 40) / (n - 1)
        for row, (lo, hi, t, lab) in enumerate([(0, 15, 7, "1: good"), (7, 15, 11, "2: bad"), (7, 11, 9, "3: bad"), (7, 9, 8, "4: bad, found")]):
            yy = y + st.body * (1.2 + row * 1.85)
            for i in range(n):
                col = GREEN if i <= lo else RED if i >= hi else "#C9CFD6"
                c.circle(x + 20 + i * dx, yy, st.body * .3, fill=col)
            c.circle(x + 20 + t * dx, yy, st.body * .5, stroke=INK, sw=4)
            px = x + 20 + t * dx
            c.text(px + st.body * .75, yy - st.body * .42, lab, st.body * .8, "b", INK)
    return h, draw


def in_packfile(w, st):
    b = st.body
    segs = [("PACK", "v2, count", 1.3, MID), ("commit", "zlib", 1.1, GREEN), ("tree", "zlib", 1, BLUE), ("blob", "full, zlib", 1.6, PURPLE), ("ofs-delta", "base is n bytes back", 1.9, AMBER), ("ref-delta", "base by hash", 1.5, AMBER), ("checksum", "SHA", 1.1, MID)]
    tot = sum(s[2] for s in segs)

    def draw(c, x, y):
        px = x
        for n, d, k, col in segs:
            sw = w * k / tot
            c.rect(px, y, sw - 5, b * 2.7, fill=col)
            c.text(px + sw / 2, y + b * 1.15, n, fit(n, "mb", b * .9, sw - 18), "mb", WHITE, "middle")
            c.text(px + sw / 2, y + b * 2.1, d, fit(d, "r", b * .8, sw - 18), "r", WHITE, "middle")
            px += sw
    return b * 2.7, draw
