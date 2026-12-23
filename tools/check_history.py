#!/usr/bin/env python3
# SPDX-License-Identifier: CC0-1.0
"""Check that code terms on posters 16-20 occur in that version's release notes.
usage: check_history.py <git source tree>"""
import pathlib
import re
import sys

root = pathlib.Path(__file__).resolve().parent.parent
notes = pathlib.Path(sys.argv[1]) / "Documentation/RelNotes"


def load(v):
    v = {"2.98": "2.98.0"}.get(v, v)
    v = v if v.count(".") == 2 else v + ".0"
    for e in ("adoc", "txt"):
        p = notes / f"{v}.{e}"
        if p.exists():
            return re.sub(r"\s+", " ", p.read_text(errors="replace")).lower()
    return None


bad = n = 0
for f in sorted(root.glob("content/*-history-*.txt")):
    text, title = None, ""
    for line in f.read_text().split("\n"):
        if line.startswith("== "):
            title = line[3:]
            vs = re.findall(r"\b[12]\.\d+(?:\.\d+)?\b", title.split("(")[0])
            if " to " in title.split("(")[0] and len(vs) == 2 and vs[0].count(".") == 2:
                pre, a = vs[0].rsplit(".", 1)
                vs = [f"{pre}.{i}" for i in range(int(a), int(vs[1].rsplit(".", 1)[1]) + 1)]
            got = [t for t in map(load, vs) if t]
            text = " ".join(got) if got and "3.0" not in title else None
        elif line.startswith("- ") and text:
            for code in re.findall(r"`([^`]+)`", line):
                words = [w for w in re.split(r"[\s,]+", code.lower()) if w not in ("git",) and not w.startswith("<")]
                miss = [w for w in words if re.sub(r"[=:<].*$", "", w) not in text and w not in text]
                n += 1
                if miss:
                    bad += 1
                    print(f"{title:28s} {code!r}: missing {miss}")
print(f"{n} terms checked, {bad} to review")
