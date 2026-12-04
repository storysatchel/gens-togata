# 03 — weavon prototype: what was built, and every gap hit (t_c75d5417)

Branch `spike/weavon-pdf`. Nothing on `main` is touched. The WeasyPrint path
(`make pdf`) is unchanged and still produces the shipping digest.

## What exists now

* `render.py --target weavon [OUTDIR]` — a second display-aware output path next to
  `to_html()`. `content.yaml` is still the only source of truth; no markup was moved
  into it. It writes a **weavon book project** into `build/weavon/`:
  `weavon.yaml` + `00-front.md` + one `NN-slug.md` per chapter (15 files, 161 KB)
  + a copy of `assets/cover-festoon.png`.
* `make weavon-pdf` → `weavon build --trust-config --target pdf` → copies to
  `dist/Gens Togata (weavon).pdf`.
* `make weavon-all` → all four weavon targets (PDF, EPUB, DOCX, HTML+search.json).

Verified output of `make weavon-pdf`:

```
$ make weavon-pdf
uv run --quiet --with ruamel.yaml python render.py --target weavon
weavon project -> …/build/weavon (15 markdown files, 161249 bytes + weavon.yaml)
cd build/weavon && weavon build --trust-config --target pdf
Built 1/1 targets (0 failed) into …/build/weavon/out in 153 ms
PDF -> dist/Gens Togata (weavon).pdf

$ pdfinfo "dist/Gens Togata (weavon).pdf"
Pages:           56
Page size:       396 x 612 pts
Tagged:          yes
```

56 pages against the WeasyPrint baseline's 52, at the same trim size. Build time
is **0.15 s** for the PDF (0.148 s for all four targets) against **16.4 s** of
WeasyPrint layout — see `00-baseline.md`.

## Scorecard against the nine things the task asked me to attempt

| # | Target | Result | Where |
|---|---|---|---|
| 1 | 396×612 pt page | ✅ exact | front-matter `papersize: 5.5in,8.5in` |
| 2 | Two-column body, full-width H1/H2 banners, full-width tables | ⛔ **impossible** | G1 — stopped here, per the task rule |
| 3 | Two-level TOC, dotted leaders, real page numbers | ⛔ **impossible in PDF** | G2 (works in HTML/EPUB) |
| 4 | Genesys glyph font embedded from `assets/fonts/…ttf` | ⛔ **unusable** | G3 |
| 5 | Small caps | ✅ | `[x]{.smallcaps}` |
| 6 | Superscript endnote markers | ✅ | `<sup>N</sup>` |
| 7 | Sidebars | ⚠️ content only, no box | G4 |
| 8 | Statblocks | ⚠️ content only, no panel | G4 |
| 9 | Cover | ⚠️ inline title block + image, not a cover page | G5 |

Plus four gaps found while building that the capability research had not hit:
G6 (`weavon.yaml` rejects page geometry), G7 (output-dir sandbox), G8 (no table
column control), G9 (`weavon build` ignores `SOURCE_DATE_EPOCH`).

---

## G1 — ⛔ No CSS, no columns. STOPPED here; columns were not faked.

The task says to stop if the capability research says weavon cannot do CSS-driven
multi-column layout. It does say that (`02-weavon-capabilities.md`), and it
reproduces against this repo's own generated chapter files and this repo's own CSS.

**Repro 1 — the real `.cols` CSS is byte-identically ignored.**
`spike-notes/weavon/cols.css` is the two-column rule set lifted from `styles.css`:

```
$ cd build/weavon && export SOURCE_DATE_EPOCH=0
$ weavon 02-setting-overview.md --pdf-engine=embedded --no-config \
      -V papersize=5.5in,8.5in -o nocss.pdf
$ weavon 02-setting-overview.md --pdf-engine=embedded --no-config \
      -V papersize=5.5in,8.5in -c cols.css -o css.pdf
$ md5sum nocss.pdf css.pdf
04e4d99915b8cd69ba21a9b93f61f598  nocss.pdf
04e4d99915b8cd69ba21a9b93f61f598  css.pdf
```

Identical bytes: `-c/--css` has literally zero effect on the embedded PDF engine.

**Repro 2 — Pandoc's own column divs stack instead of setting side by side.**

```
$ weavon col.md --pdf-engine=embedded -f markdown+fenced_divs -o col.pdf
$ pdftotext -bbox col.pdf - | grep -E 'LeftColumnProbe|RightColumnProbe'
<word xMin="72.000000" yMin="72.825000" …>LeftColumnProbe</word>
<word xMin="72.000000" yMin="94.825000" …>RightColumnProbe</word>
```

Same `xMin`, lower `yMin` — stacked vertically, not two columns.

Consequence: the book's core page design is not reproducible. Items that depend on
columns are therefore moot, not merely unimplemented: **full-width H1/H2 banners**
and **full-width breakout tables** have no columns to break out of, so the prototype
simply sets every block full-measure. Faking columns (splitting content into two
manually balanced streams, or a two-cell table) was explicitly out of scope and was
not done.

Everything below G1 is what the prototype *does* deliver in single-column form.

## G2 — ⛔ No TOC page in the PDF: no leaders, no page numbers

`weavon.yaml` accepts `toc: true` / `toc-depth: 2` without complaint, and they are
real for HTML and EPUB — but the PDF gains nothing.

```
$ cd build/weavon
$ sed 's/^toc: true/toc: false/' weavon.yaml > weavon-notoc.yaml
$ weavon build --trust-config                            --target pdf --output-dir out-toc
$ weavon build --trust-config --config weavon-notoc.yaml --target pdf --output-dir out-notoc
$ pdfinfo out-toc/book.pdf   | grep -E 'Pages|File size'   # Pages: 56, 754347 bytes
$ pdfinfo out-notoc/book.pdf | grep -E 'Pages|File size'   # Pages: 56, 754347 bytes
$ pdftotext out-toc/book.pdf toc.txt ; pdftotext out-notoc/book.pdf notoc.txt
$ md5sum toc.txt notoc.txt
1514c01998930afe54f96c75343da0b8  toc.txt
1514c01998930afe54f96c75343da0b8  notoc.txt
$ grep -i '^Contents' toc.txt
(no match)
```

Identical page count, identical file size, identical extracted text, and no
"Contents" page anywhere. `/Outlines` bookmarks are present in both (2 occurrences),
so the PDF is navigable in a reader — but a printed TOC with dotted leaders and real
page numbers, which is what the digest has on page 3, cannot be produced.

The same `toc: true` *does* work for the other targets, built by `make weavon-all`:

* `out/index.html` → `<nav id="book-toc" aria-label="Table of contents">` plus a
  client-side search box backed by `search.json`.
* `out/book.epub` → `EPUB/nav.xhtml` (7.1 KB) and `EPUB/toc.ncx` (13.2 KB).

## G3 — ⛔ The Genesys glyph font cannot be applied to dice runs

weavon has no per-span font selection. The only lever is `mainfont`, which sets the
font for the **whole document**, and the Genesys TTF defines latin letter slots with
dice symbols. Reproduced here against this repo's own font file:

```
$ printf 'Plain latin body and a PUA glyph here: advantage boost.\n' > mix.md
$ weavon mix.md --pdf-engine=embedded --no-config \
      -V mainfont=…/assets/fonts/GenesysGlyphsAndDice-3.0.ttf -o gen.pdf
$ pdffonts gen.pdf
XOEJXP+Arimo-Regular         CID TrueType  Identity-H  yes yes yes
AIWIPZ+GenesysGlyphsAndDice  CID TrueType  Identity-H  yes yes yes
```

The font embeds and subsets correctly — and the page is unreadable:
`spike-notes/weavon/05-repro-mainfont-genesys-mangles-latin.png` renders as

> P●Ain ●A◉in bo⊗ An⊗ A PUA ◈●①✿ ✿ere: A⊗An◉A◈e boo✿◉.

**What the prototype does instead:** `[[advantage]]`, `[[boost]]`, `[[difficulty]]`
and friends degrade to the small-caps *name* of the die or symbol
(`[advantage]{.smallcaps}`), which weavon does render properly
(`02-p17-prose-dice-smallcaps.png`). This is a visible, honest downgrade from the
coloured glyphs of the WeasyPrint edition, not a workaround — a Genesys supplement
that spells out "ADVANTAGE ADVANTAGE" where the book prints two glyphs is readable
but is not the same product.

## G4 — ⚠️ Sidebars, statblocks, procedure/readaloud/synopsis boxes lose their frames

`render.py --target weavon` emits them as Pandoc fenced divs
(`::: sidebar`, `::: statblock`, `::: procedure`, `::: readaloud`, `::: synopsis`,
`::: example`, `::: chk`, `::: endnotes`). The embedded engine renders the div's
**children** and drops the element, its class and any styling — there is no CSS to
style it with anyway (G1). So:

* sidebar → an `####` heading plus body paragraphs, flush with the body text,
  no rule, no tint, no break-inside protection — page 2 of the 56-page PDF shows
  "A Note on Slavery and History" as a bare heading
  (`spike-notes/weavon/06-p02-sidebar-no-box.png`).
* statblock → bold name line, italic kind, a characteristics **table**, then the
  fields as bold-labelled paragraphs. This survives better than expected and is
  legible — see `03-p30-statblocks-no-frame.png` — but the bordered card is gone and
  nothing stops a block splitting across a page break.
* endnotes → the numbered list renders, with the `<sup>N</sup>` markers in the prose
  correctly raised and shrunk; the block just has no rule above it.

## G5 — ⚠️ No cover page

There is no title-page mechanism (`-V titlepage`, `-V cover-image` are ignored). The
`book` preset prints the project `title` + `subtitle` as an inline title block at the
top of page 1, and everything else — festoon image, tagline, system line, legal
block — then flows down the same page, with the running head and page number already
on it (`01-p01-cover-attempt.png`). The digest's full-bleed cover with
`@page :first { margin: 0 }` has no equivalent.

## G6 — `weavon.yaml` rejects page geometry; it has to go in chapter front matter

Not in the capability notes, because they tested the single-file CLI. In project
mode the keys are refused:

```
$ weavon --print-config
[WARNING] weavon.yaml: line 5: unknown key `papersize`
[WARNING] weavon.yaml: line 6: unknown key `margin`
[WARNING] weavon.yaml: line 7: unknown key `fontsize`
```

and the book preset's own 432×648 (6×9in) is used instead. The fix the prototype
uses: put `papersize` / `margin` / `fontsize` in the YAML **front matter of the first
chapter file** (`00-front.md`), which the engine does read in book mode:

```
$ pdfinfo build/weavon/out/book.pdf | grep 'Page size'
Page size:       396 x 612 pts
```

Still only a single uniform `margin` — no inner/outer gutter for the spine, as the
capability notes found.

## G7 — `weavon build` refuses an output-dir outside the project root

```
$ weavon build --trust-config --target pdf     # with output-dir: ../../dist
weavon build: output-dir '…/gens-togata/dist' resolves outside allowed root
'…/gens-togata/build/weavon'
```

Same sandbox blocks `![](../../assets/cover-festoon.png)` — the image silently became
an `[image]` placeholder with nothing in `pdfimages -list`. The prototype therefore
copies `assets/cover-festoon.png` into `build/weavon/assets/` and the Makefile copies
the finished PDF out to `dist/`.

## G8 — No control over table column widths

Weavon sizes pipe-table columns itself. On a 396 pt page the 9-column gear table
wraps headers mid-word — "Weapo / n", "Specia / l" — and rows grow very tall
(`04-p20-wide-table-wrapped.png`). There is no `colwidths`, no table font size, no
`table.gear { font-size: 5.9pt }` equivalent; `fontsize` is global, and dropping the
whole book to 7.5 pt (which is what the prototype does, to land near the digest's
7 pt body) is as far as it goes.

## G9 — `weavon build` ignores `SOURCE_DATE_EPOCH`

The capability notes report reproducible bytes; that holds for the single-file path
but **not** for book mode. Control, same config twice:

```
$ export SOURCE_DATE_EPOCH=0
$ weavon build --trust-config --target pdf --output-dir out-ctl1
$ weavon build --trust-config --target pdf --output-dir out-ctl2
$ md5sum out-ctl1/book.pdf out-ctl2/book.pdf
6fd88d112b3ed9a5d710c917658ed7e8  out-ctl1/book.pdf
361a37eb3d9a5c058503adf4c068e4eb  out-ctl2/book.pdf
$ pdfinfo out-ctl1/book.pdf | grep CreationDate   # 13:06:49
$ pdfinfo out-ctl2/book.pdf | grep CreationDate   # 13:06:50
```

Wall-clock `CreationDate` leaks into the PDF. Byte comparison is useless for book
mode; the G2 evidence above compares page count, file size and extracted text instead.

---

## What this prototype is actually good for

The PDF it produces is not the *Gens Togata* digest and cannot become it. What it
*is*: a fast, tagged, single-column reading edition of the whole book, plus EPUB,
DOCX and a searchable HTML site, from the same `content.yaml`, in 0.15 s with a
13.7 MB static binary and no apt/pip dependencies.

That is a real second product, not a replacement for the first. The recommendation
the capability research reached stands and this prototype confirms it empirically:
keep WeasyPrint for `make pdf`, and consider keeping `make weavon-all` as the source
of a tagged accessible EPUB/HTML edition.

## Artifacts

* `spike-notes/weavon/01-p01-cover-attempt.png` — page 1 (G5)
* `spike-notes/weavon/02-p17-prose-dice-smallcaps.png` — small caps + degraded dice (G3)
* `spike-notes/weavon/03-p30-statblocks-no-frame.png` — statblocks (G4)
* `spike-notes/weavon/04-p20-wide-table-wrapped.png` — wide table (G8)
* `spike-notes/weavon/05-repro-mainfont-genesys-mangles-latin.png` — font repro (G3)
* `spike-notes/weavon/06-p02-sidebar-no-box.png` — sidebar (G4)
* `spike-notes/weavon/cols.css` — the CSS of Repro 1 (G1)
