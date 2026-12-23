#!/usr/bin/env python3
# SPDX-License-Identifier: CC0-1.0
"""Generate the Git posters as SVG, PDF and PNG.

  ./build.py                 all posters, all formats (PNG at 150 dpi)
  ./build.py 4 11            only posters 4 and 11
  ./build.py -f pdf svg      choose formats
  ./build.py --dpi 300       larger PNGs (21600 x 14400; about 2 GB RAM each, so add -j 1)

Whenever PDFs are built, output/git-posters.pdf is also made: all posters in
order, one per page, with a bookmark for each. With poster numbers given, the
other posters are taken from the PDFs already in output/pdf/.
"""
import argparse
import concurrent.futures
import pathlib
import tempfile

import pymupdf

from gitposters import canvas, layout

ROOT = pathlib.Path(__file__).resolve().parent


def one(job):
    p, total, out, formats, dpi = job
    c, meta, info = layout.build(p, total=total)
    title = f"Git poster {int(p.name[:2])}: {meta['title']}"
    path = {fmt: out / fmt / f"{p.stem}.{fmt}" for fmt in ("svg", "pdf", "png")}
    if "svg" in formats:
        path["svg"].write_text(c.svg(title), encoding="utf-8")
    if "pdf" in formats:
        c.pdf(path["pdf"], title)
    if "png" in formats:
        with tempfile.TemporaryDirectory() as tmp:
            src = path["pdf"]
            if "pdf" not in formats:
                src = pathlib.Path(tmp) / "poster.pdf"
                c.pdf(src, title)
            canvas.png(src, path["png"], dpi)
    slack = " ".join(f"{s:.0%}" for s in info["slack"])
    return "\n".join([f"{p.stem:32s} body {info['body']:.1f} pt   column slack {slack}"] + [f"   note: {m}" for m in info["notes"]])


def combine(files, out):
    """Join the single PDFs, in poster order, into one file with bookmarks."""
    srcs = [out / "pdf" / f"{p.stem}.pdf" for p in files]
    missing = [s.name for s in srcs if not s.exists()]
    if missing:
        return f"{COMBINED} not made: {len(missing)} of {len(srcs)} poster PDFs missing (first {missing[0]}); build all PDFs once"
    doc, toc = pymupdf.open(), []
    for s in srcs:
        with pymupdf.open(s) as one:
            toc.append([1, one.metadata["title"] or s.stem, len(doc) + 1])
            doc.insert_pdf(one)
    doc.set_toc(toc)
    doc.set_metadata({"title": f"Git posters 1-{len(srcs)}", "creator": "git-poster",
                      "subject": f"{len(srcs)} Git reference posters, 72 x 48 in, one per page"})
    doc.save(out / COMBINED, garbage=4, deflate=True)  # garbage=4 stores each font once, not once per page
    return f"{COMBINED}: {len(srcs)} pages, {(out / COMBINED).stat().st_size / 2**20:.1f} MiB"


COMBINED = "git-posters.pdf"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("numbers", nargs="*", type=int)
    ap.add_argument("-f", "--formats", nargs="+", default=["svg", "pdf", "png"], choices=["svg", "pdf", "png"])
    ap.add_argument("--dpi", type=int, default=150)
    ap.add_argument("-j", "--jobs", type=int, default=4, help="posters built at once (default 4; about 0.5 GB each at 150 dpi)")
    ap.add_argument("-o", "--out", type=pathlib.Path, default=ROOT / "output")
    a = ap.parse_args()
    files = sorted((ROOT / "content").glob("[0-9][0-9]-*.txt"))
    for fmt in a.formats:
        (a.out / fmt).mkdir(parents=True, exist_ok=True)
    jobs = [(p, len(files), a.out, a.formats, a.dpi) for p in files if not a.numbers or int(p.name[:2]) in a.numbers]
    if not jobs:
        ap.error("no such poster")
    with concurrent.futures.ProcessPoolExecutor(min(a.jobs, len(jobs))) as ex:
        for line in ex.map(one, jobs):
            print(line, flush=True)
    if "pdf" in a.formats:
        print(combine(files, a.out))


if __name__ == "__main__":
    main()
