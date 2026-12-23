#!/usr/bin/env python3
# SPDX-License-Identifier: CC0-1.0
"""Check commands, options and config keys on the posters against Git's docs.
usage: check_content.py <git source tree at the release described>"""
import functools
import pathlib
import re
import shlex
import subprocess
import sys

root = pathlib.Path(__file__).resolve().parent.parent
docs = pathlib.Path(sys.argv[1]) / "Documentation"


@functools.lru_cache(None)
def read(path):
    if not path.exists():
        return ""
    t = path.read_text(errors="replace")
    return re.sub(r"^include::(?:\{build_dir\}/)?([^\[]+)\[\]", lambda m: read((path.parent / m[1]).resolve()), t, flags=re.M)


@functools.lru_cache(None)
def opts(cmd):
    """options known to a command: its manual plus the shared option files"""
    t = read(docs / (("git-" if cmd not in ("scalar", "gitk") else "") + cmd + ".adoc"))
    if not t:
        return None
    t = t.replace("[no-]", "no-") + t.replace("[no-]", "") + re.sub(r"\[-\w+\]", "", t)
    s = set(re.findall(r"(?<![\w-])(--?[A-Za-z0-9][\w-]*)", t))
    s |= {"--no-" + o[2:] for o in s if o.startswith("--")}
    return s


src_usage = {}


def builtin_opts(cmd):
    """fall back to the installed binary, if it is the same release"""
    if cmd not in src_usage:
        r = subprocess.run(["git", cmd, "--git-completion-helper-all"], capture_output=True, text=True, cwd="/")
        h = subprocess.run(["git", cmd, "-h"], capture_output=True, text=True, cwd="/")
        src_usage[cmd] = set(x.rstrip("=") for x in r.stdout.split()) | set(re.findall(r"(?<![\w-])(--?[\w-]+)", (h.stdout + h.stderr).replace("[no-]", "")))
    return src_usage[cmd]


config = {l.strip().lower() for l in subprocess.run(["git", "help", "--config"], capture_output=True, text=True).stdout.split("\n") if l}
cfg_re = [re.compile("^" + re.sub(r"<[^>]*>|\\\*", ".+", re.escape(c)).replace(r"\<", "<") + "$") for c in
          {re.sub(r"<[^>]*>|\*", "\0", c) for c in config}]
cfg_re = [re.compile("^" + re.escape(re.sub(r"<[^>]*>|\*", "\0", c)).replace("\0", ".+").replace("\\\x00", ".+") + "$") for c in config]
sections = {c.split(".")[0] for c in config}
glob_opts = read(docs / "git.adoc")
commands = {p.stem[4:] for p in docs.glob("git-*.adoc")} | {"scalar"}

n = 0
out = []
for f in sorted(root.glob("content/*.txt")):
    if "-history-" in f.name:
        continue
    code = []
    inblock = False
    for i, line in enumerate(f.read_text().split("\n"), 1):
        if line == "```":
            inblock = not inblock
            continue
        if inblock:
            code.append((i, re.sub(r"\s{2,}# .*", "", line.lstrip("$> "))))
            continue
        if " :: " in line:
            code.append((i, line.split(" :: ")[0]))
            line = line.split(" :: ", 1)[1]
        code += [(i, c) for c in re.findall(r"`([^`]+)`", line)]
    for i, c in code:
        for part in re.split(r"&&|\|(?!\|)|;|\bthen\b|\$\(", c):
            m = re.match(r"\s*(?:[A-Z_0-9]+=\S+ )*(?:sudo -u git )?(git|scalar)\s+(.*)", part)
            if m:
                toks = re.findall(r"\"[^\"]*\"|'[^']*'|\S+", m[2])
                if m[1] == "scalar":
                    cmd = "scalar"
                else:
                    while toks and toks[0].startswith("-"):
                        g = toks.pop(0)
                        if re.sub(r"=.*", "", g) not in glob_opts:
                            out.append(f"{f.name}:{i}: git {g}")
                        if g in ("-C", "-c") and toks:
                            toks.pop(0)
                    if not toks:
                        continue
                    cmd = toks.pop(0).rstrip(",:")
                if not re.fullmatch(r"[a-z][\w-]*", cmd):
                    continue
                if cmd not in commands:
                    out.append(f"{f.name}:{i}: unknown command: git {cmd}  [{part.strip()}]")
                    continue
                for t in toks:
                    if t == "--":
                        break
                    t = t.rstrip(",:.")
                    mm = re.match(r"--?[A-Za-z0-9][\w-]*", t)
                    if not mm or cmd in ("filter-repo",):
                        continue
                    o = mm[0]
                    n += 1
                    known = opts(cmd) or set()
                    if o in known or o in builtin_opts(cmd) or re.fullmatch(r"-\d+", o):
                        continue
                    if not o.startswith("--") and (o[:2] in known or o[:2] in builtin_opts(cmd)):
                        rest = o[2:]
                        if not rest or re.search(r"\d", rest) or all("-" + x in known | builtin_opts(cmd) for x in rest):
                            continue
                    out.append(f"{f.name}:{i}: git {cmd} {o}  [{part.strip()[:70]}]")
        for k in re.findall(r"(?<![\w./$-])([a-z][A-Za-z]+(?:\.[\w<>*/:-]+)*\.[A-Za-z][\w<>-]*)", c):
            if k.split(".")[0].lower() in sections and "/" not in k and "@" not in c:
                n += 1
                if not any(r.match(k.lower()) for r in cfg_re):
                    out.append(f"{f.name}:{i}: config {k}")
print("\n".join(dict.fromkeys(out)))
print(n, "options and keys checked,", len(set(out)), "to review")
