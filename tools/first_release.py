#!/usr/bin/env python3
# SPDX-License-Identifier: CC0-1.0
"""Find the first x.y.0 release whose docs contain each fixed string.
usage: first_release.py <git repo with tags> term...      (binary search, parallel)
A term may be PATH::string to look in one file only."""
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

repo, terms = sys.argv[1], sys.argv[2:]
tags = subprocess.run(["git", "-C", repo, "tag", "-l"], capture_output=True, text=True).stdout.split()
tags = [t for t in tags if re.fullmatch(r"v2\.\d+\.0|v1\.[5-9]\.\d+|v1\.[89]\.0", t)]
tags.sort(key=lambda t: [int(x) for x in t[1:].split(".")])


def has(tag, term):
    path, _, s = term.rpartition("::")
    spec = [f"Documentation/{path}.txt", f"Documentation/{path}.adoc"] if path else ["Documentation", ":!Documentation/RelNotes"]
    r = subprocess.run(["git", "-C", repo, "grep", "-qiF", "-e", s, tag, "--", *spec], capture_output=True)
    return r.returncode == 0


def first(term):
    if not has(tags[-1], term):
        return term, "not in newest"
    lo, hi = -1, len(tags) - 1
    while hi - lo > 1:
        m = (lo + hi) // 2
        lo, hi = (lo, m) if has(tags[m], term) else (m, hi)
    return term, tags[hi]


with ThreadPoolExecutor(8) as ex:
    for t, v in ex.map(first, terms):
        print(f"{v:14s} {t}")
