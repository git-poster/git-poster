# Git posters

Twenty landscape posters, 6 ft x 4 ft (72 x 48 in), each as PDF, SVG and PNG,
plus `git-posters.pdf`: all twenty in order, one per page, with a bookmark for each.

Download them from the [releases page](https://github.com/git-poster/git-poster/releases/latest), or build them yourself (see Building).

| No. | Poster | No. | Poster |
|---|---|---|---|
| 1 | Git at a glance | 11 | Inside Git |
| 2 | Setup and configuration | 12 | Large projects and many repositories |
| 3 | Recording changes | 13 | Hooks, attributes and automation |
| 4 | Branching and merging | 14 | Security, signing and servers |
| 5 | Rewriting history | 15 | Every command |
| 6 | Remotes and collaboration | 16 | What changed, 0.99 to 1.9 |
| 7 | Inspecting history | 17 | What changed, 2.0 to 2.19 |
| 8 | Revisions and selection | 18 | What changed, 2.20 to 2.34 |
| 9 | Diffs, patches and e-mail | 19 | What changed, 2.35 to 2.47 |
| 10 | Undo, recover and debug | 20 | What changed, 2.48 to today, and Git 3.0 |

Posters 1 to 15 describe **Git 2.56.1**, the latest stable release on 19 December 2026.
Git 2.98 was then at release candidate 2; poster 20 covers it, marked as a pre-release.

## Printing

Send the PDF. It is vector, at full size, with fonts embedded. Colour is RGB, and there is no bleed or crop marks;
if your printer needs bleed, ask them to add it or print at about 98%.
The PNGs are 10800 x 7200 pixels (150 dpi).

## Editing the text

Text is live in both the SVG and the PDF; nothing is converted to outlines.

**Install the seven fonts in `fonts/` before you open a file in an editor.** Browsers use the fonts embedded in the
SVG, but Inkscape ignores them and would substitute wider ones, so text would overlap.
On Linux: `cp fonts/*.ttf ~/.local/share/fonts/ && fc-cache`. On macOS and Windows, double-click each file.

Edited text does not re-flow into other panels. For anything more than a small change, edit the content and rebuild.

## Building

Needs Python 3 and PyMuPDF (`pip install -r requirements.txt`).

```
./build.py                 # all posters, all formats, into output/
./build.py 4 11            # only these posters
./build.py -f pdf svg      # only these formats
./build.py 4 --dpi 300 -j 1
```

Building PDFs also makes `output/git-posters.pdf` from the single PDFs, in poster order. When you rebuild only some
posters, the others are taken from `output/pdf/`, so build all PDFs once first.

The words are in `content/*.txt`, in a small markup explained at the top of `gitposters/layout.py`.
The type size is chosen automatically, as large as fits, so a poster with more text gets smaller type.
Diagrams are in `gitposters/diagrams.py`. Poster 15's content is generated: change `tools/make_command_index.py`, not the text file.

## Checking

```
tools/check_output.py                  # page size, fonts, live text, PNG size, combined PDF
tools/check_content.py <git source>    # commands, options and settings against the manual pages
tools/check_history.py <git source>    # each version's terms against its release notes
tools/first_release.py <git clone> --autostash    # first release whose documentation mentions a term
```

The two content checks print lines for a person to review, not only errors: for example `git lfs` is not part of Git.

## Licence

The posters (the PDF, SVG and PNG files and the text in `content/`) are dedicated to the public domain under
CC0 1.0 Universal (https://creativecommons.org/publicdomain/zero/1.0/). You may copy, change, print and share them,
also commercially, without asking. Each poster says so at the bottom.

The scripts that generate and check them (`build.py`, `gitposters/` and `tools/`) are dedicated to the public domain
under CC0 1.0 as well. Each script starts with `SPDX-License-Identifier: CC0-1.0`.

The full legal text of CC0 1.0 is in `LICENSE`.

## Fonts

IBM Plex Sans Condensed and IBM Plex Mono, under the SIL Open Font License (`fonts/OFL.txt`).
CC0 does not cover the fonts embedded in the PDF and SVG files; they stay under that licence, which allows embedding.
These posters are unofficial and not affiliated with the Git project.
