#!/usr/bin/env python3
# SPDX-License-Identifier: CC0-1.0
"""Check output/: page size, fonts, live text in PDF and SVG, PNG dimensions,
and that git-posters.pdf holds every poster, in order."""
import pathlib
import re
import struct
import sys
import xml.etree.ElementTree as ET

import pymupdf

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "output"
NS = "{http://www.w3.org/2000/svg}"
squash = lambda s: re.sub(r"\s+", "", s)
bad = 0
names = sorted(p.stem for p in (ROOT / "content").glob("[0-9][0-9]-*.txt"))
for n in names:
    err = []
    doc = pymupdf.open(OUT / "pdf" / f"{n}.pdf")
    page = doc[0]
    size = [v / 72 for v in (page.rect.width, page.rect.height)]
    if len(doc) != 1 or [round(v, 3) for v in size] != [72, 48]:
        err.append(f"PDF is {len(doc)} page(s) of {size} in")
    fonts = page.get_fonts()
    err += [f"PDF font {f[3]}" for f in fonts if "IBMPlex" not in f[3].replace(" ", "") or f[1] == "n/a"]
    if page.get_images():
        err.append("PDF contains images")
    pdf_text = sorted(squash(page.get_text()))
    for b in page.get_text("dict")["blocks"]:  # tops are judged by cap height, not by the taller line box
        for span in (s for l in b.get("lines", []) for s in l["spans"] if s["text"].strip()):
            x0, _, x1, _ = span["bbox"]
            y = span["origin"][1]
            if x0 < 0 or x1 > page.rect.width or y - span["size"] * 0.7 < 0 or y > page.rect.height:
                err.append(f"PDF text off the page: {span['text'][:30]}")
    root = ET.parse(OUT / "svg" / f"{n}.svg").getroot()
    if (root.get("width"), root.get("height")) != ("72in", "48in"):
        err.append(f"SVG is {root.get('width')} x {root.get('height')}")
    texts = list(root.iter(NS + "text"))
    svg_text = sorted(squash("".join("".join(t.itertext()) for t in texts)))
    if svg_text != pdf_text:
        err.append(f"SVG and PDF text differ ({len(svg_text)} and {len(pdf_text)} characters)")
    fams = set(re.findall(r'font-family[=:]\s*["\']?([^"\';}]+)', ET.tostring(root, "unicode")))
    if any("IBM Plex" not in f for f in fams):
        err.append(f"SVG font families {fams}")
    with open(OUT / "png" / f"{n}.png", "rb") as f:
        w, h = struct.unpack(">II", f.read(24)[16:])
    if w * 2 != h * 3 or w < 7200:
        err.append(f"PNG is {w} x {h}")
    print(f"{n:32s} {len(texts):5d} SVG text elements, {len(pdf_text):6d} characters, {len(fonts)} fonts, PNG {w}x{h}  {'; '.join(err) or 'ok'}")
    bad += bool(err)
err = []
comb = OUT / "git-posters.pdf"
if not comb.exists():
    err.append("missing")
else:
    doc = pymupdf.open(comb)
    if len(doc) != len(names):
        err.append(f"{len(doc)} pages, expected {len(names)}")
    for i, n in enumerate(names[:len(doc)]):
        single = pymupdf.open(OUT / "pdf" / f"{n}.pdf")[0]
        if doc[i].get_text() != single.get_text() or doc[i].rect != single.rect:
            err.append(f"page {i + 1} differs from {n}.pdf")
    if [e[2] for e in doc.get_toc()] != list(range(1, len(names) + 1)):
        err.append("bookmarks missing or out of order")
    fonts = {f[3] for i in range(len(doc)) for f in doc[i].get_fonts()}
    err += [f"font {f}" for f in fonts if "IBMPlex" not in f.replace(" ", "")]
print(f"{comb.name:32s} {'; '.join(err) or 'ok'}")
bad += bool(err)
print(f"{len(names)} posters and the combined PDF checked, {bad} with problems")
sys.exit(bool(bad))
