#!/usr/bin/env python3
# SPDX-License-Identifier: CC0-1.0
"""Write content/15-command-index.txt.

  make_command_index.py                     from data/commands.json
  make_command_index.py <git source tree>   refresh data/commands.json first
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data/commands.json"

if len(sys.argv) > 1:
    src, cmds = pathlib.Path(sys.argv[1]), []
    for line in (src / "command-list.txt").read_text().split("\n"):
        if line.startswith("#") or not line.strip():
            continue
        name, cat, *attr = line.split()
        text = (src / f"Documentation/{name}.adoc").read_text()
        m = re.search(r"^NAME\n-+\n\S+ - (.+?)\n\n", text, re.S | re.M)
        cmds.append(dict(name=name, cat=cat, attr=attr, desc=" ".join(m[1].split())))
    DATA.write_text(json.dumps(cmds, indent=0))

PANELS = [
    ("Everyday commands", "mainporcelain"), ("Managing the repository", "ancillarymanipulators"), ("Asking questions", "ancillaryinterrogators"),
    ("Working with other systems", "foreignscminterface"), ("Plumbing: read", "plumbinginterrogators"), ("Plumbing: write", "plumbingmanipulators"),
    ("Plumbing: transfer", "synchingrepositories"), ("Transfer helpers", "synchelpers"), ("Script helpers", "purehelpers"),
    ("File formats and interfaces", "userinterfaces"), ("Formats and protocols for developers", "developerinterfaces"), ("Guides", "guide")]
NOTE = {"git-history": "experimental", "git-replay": "experimental", "git-repo": "experimental", "git-last-modified": "experimental",
        "git-format-rev": "experimental", "git-backfill": "experimental", "git-whatchanged": "removed in 3.0", "git-pack-redundant": "removed in 3.0",
        "git-filter-branch": "use git filter-repo"}
SUB = """git stash :: `push pop apply list show drop clear branch create store export import`
git remote :: `add rename remove set-head set-branches get-url set-url show prune update`
git worktree :: `add list lock move prune remove repair unlock`
git submodule :: `add status init deinit update set-branch set-url summary foreach sync absorbgitdirs`
git bisect :: `start bad good terms skip next reset visualize replay log run`
git config :: `list get set unset rename-section remove-section edit`
git notes :: `list add copy append edit show merge remove prune get-ref`
git reflog :: `show list exists write delete drop expire`
git sparse-checkout :: `init list set add reapply disable check-rules clean`
git maintenance :: `run start stop register unregister is-needed`
git refs :: `migrate verify list exists optimize create delete update rename`
git history :: `reword split fixup drop`
git repo :: `info structure`
git hook :: `run list`
git bundle :: `create verify list-heads unbundle`
git rerere :: `clear forget diff remaining status gc`
git commit-graph :: `verify write`
git multi-pack-index :: `write compact verify expire repack`
git credential :: `fill approve reject capability`
scalar :: `clone list register unregister run reconfigure diagnose delete`"""

cmds = json.loads(DATA.read_text())
out = ["@num 15", "@title Every command", f"@subtitle All {sum(c['cat'] not in ('guide', 'userinterfaces', 'developerinterfaces') for c in cmds)} commands documented in Git 2.56.1, "
       "grouped by purpose, with guides and file formats", "@group deep", "@cols 6", ""]
seen = set()
for title, cat in PANELS:
    part = [c for c in cmds if c["cat"] == cat]
    seen |= {c["name"] for c in part}
    docs = cat in ("guide", "userinterfaces", "developerinterfaces")
    halves = [part]
    if len(part) > 24:
        k = (len(part) + 1) // 2
        halves = [part[:k], part[k:]]
    for i, h in enumerate(halves):
        span = ""
        if len(halves) > 1:
            f = lambda n: n.replace("git-", "", 1)
            span = f" ({f(h[0]['name'])[0]} to {f(h[-1]['name'])[0]})"
        out.append(f"== {title}{span}")
        if docs and i == 0:
            out += ["Read with `git help <name>`.", ""]
        for c in h:
            n = c["name"]
            shown = n if docs or not n.startswith("git-") else "git " + n[4:]
            if n == "gitweb":
                shown = n
            d = re.sub(r"\.$", "", c["desc"]).replace("linkgit:", "").replace("[1]", "")
            d = re.sub(r"^(A|An|The) (?=[a-z])", "", d)
            d = d[0].upper() + d[1:]
            if n in NOTE:
                d += f" *({NOTE[n]})*"
            out.append(f"{shown} :: {d}")
        out.append("")
out += ["== Commands with subcommands", SUB, ""]
out += ["== Exit codes", "0 :: Success; for `git diff --exit-code`, no differences", "1 :: Ordinary failure, conflicts, or differences found",
        "128 :: Fatal error, such as not being in a repository", "129 :: Wrong usage. Asking for help with `-h` exits 0 since 2.56",
        "128+<n> :: Stopped by signal *n*, for example 141 when a pager closes early", "",
        "== Add your own", "Any executable named `git-foo` on your `PATH` runs as `git foo`. Aliases do the same for short commands: see poster 2.", ""]
missing = {c["cat"] for c in cmds if c["name"] not in seen}
assert missing <= {"complete"}, missing
(ROOT / "content/15-command-index.txt").write_text("\n".join(out))
