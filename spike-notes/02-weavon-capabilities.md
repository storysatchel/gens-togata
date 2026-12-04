# 02 — weavon capability matrix for *Gens Togata* (t_88ce28c8)

Research only. No changes to gens-togata's build. All probes were run in
`$TMPDIR/wtest` and `$TMPDIR/bookdemo` against the binary installed by t_9aceade3:

```
$ weavon --version
weavon 0.2.0        # Weavon 0.2.0 (compatible with Pandoc 3.13), features +server +lua
```

Docs read in full: `docs/{README,VISION,ADR,ARCHITECTURE,INTEGRATIONS,ISSUES}.md` and the
root `README.md` at <https://github.com/weavon/weavon/tree/main/docs>.

---

## ⛔ BLOCKER — weavon's embedded PDF engine has no CSS and no multi-column layout

**`--pdf-engine=embedded` does not consume CSS at all, and offers no multi-column
text layout by any other mechanism.** This is not a missing flag I failed to find;
the engine is AST-direct and never builds a CSS box tree.

Evidence (all with `SOURCE_DATE_EPOCH` pinned, so byte-identical output = zero effect):

```
$ cat style.css
body { column-count: 2; font-variant: small-caps; }
h1 { column-span: all; }

$ weavon t.md --pdf-engine=embedded -V papersize=5.5in,8.5in -o a.pdf      # md5 211e9cb7
$ weavon t.md --pdf-engine=embedded -V papersize=5.5in,8.5in -c style.css -o b.pdf   # md5 211e9cb7
$ weavon t.md --pdf-engine=embedded -V papersize=5.5in,8.5in -H head.html -o c.pdf   # md5 211e9cb7
```

`-c/--css` and `-H/--include-in-header` change nothing in the PDF. (`--css` is
documented for EPUB only: root `README.md`, Known-differences table — *"EPUB stylesheet |
Weavon uses its own default stylesheet. | Use `--css`."*)

Nor is there a non-CSS column knob:

* `--columns=N` is Pandoc's *text-wrap width* for plain-text writers, not page columns. No effect on PDF (md5 unchanged).
* `-V columns=2` — no effect (md5 unchanged).
* No `--pdf-preset` produces columns: `article|report|book|letter|resume|slides` differ only in page size, margins and running heads (measured below).
* Pandoc's `::: columns` / `::: {.column width="50%"}` divs, which the shipped `slides`
  template uses, are **stacked vertically** by the embedded engine, not set side by side:

  ```
  $ weavon col.md --pdf-engine=embedded -f markdown+fenced_divs -o col.pdf
  $ pdftotext -bbox col.pdf - | grep -E '>(Left|Right)<'
  <word xMin="72.000000" yMin="120.125000" ...>Left</word>
  <word xMin="72.000000" yMin="157.525000" ...>Right</word>     # same x, lower y → stacked
  ```

Upstream confirms this is unbuilt, not undocumented — `docs/VISION.md`, roadmap table:

> | PDF page presets | Simple YAML and CSS presets for `--pdf-engine=embedded`, for margins, fonts, line spacing, headers, and footers, with no LaTeX template work. | **Open.** |

So *Gens Togata*'s core page design — two-column body with full-width H1/H2 banners
and tables breaking out of the columns — **cannot be produced by weavon's embedded
engine**, and there is no honest way to fake flowing columns in an engine that has no
column model. (Faking it with two manually balanced streams would break text flow
across pages and is explicitly out of scope per the task.)

Note the one real alternative: weavon can still *call* WeasyPrint
(`weavon doctor` lists `weasyprint: /home/linuxbrew/.linuxbrew/bin/weasyprint` under
`pdf engines:`), i.e. `--pdf-engine=weasyprint`. That is the current pipeline with an
extra process in front of it, not a replacement.

---

## Capability matrix against spike questions 1–4

| # | Spike question | Verdict | Mechanism |
|---|---|---|---|
| 1 | Page size 5.5×8.5in (396×612pt) | ✅ **Yes, exact** | `-V papersize=5.5in,8.5in` or YAML `papersize: 5.5in,8.5in` |
| 2 | Two-column body, full-width H1/H2 banners, full-width tables | ⛔ **Not supported** | no CSS, no column model, no preset, divs stack |
| 3 | Two-level TOC, dotted leaders, real page numbers | ⛔ **Not supported in PDF** | `--toc` is a no-op for `--pdf-engine=embedded`; only `/Outlines` bookmarks |
| 4 | Genesys glyph font + small-caps, superscript, sidebars, statblocks, cover | ⚠️ **Partial** | font embeds but only as the *whole* body font; small-caps/superscript work; sidebars/statblocks/cover do not |

---

## 1. Page size and margins

| Item | Supported | Exact key | Evidence |
|---|---|---|---|
| 396×612pt page | yes | `-V papersize=5.5in,8.5in` (also `-M papersize=…`, also YAML front matter `papersize:`) | `pdfinfo` → `Page size: 396 x 612 pts` |
| Named sizes | yes | `-V papersize=a5` → `419.53 x 595.28 pts` | probe |
| `halfletter`, `pagewidth`, `page-width`, `geometry=…`, `-M page-size` | **no** | — | all silently ignored, stayed `612 x 792 pts (letter)` |
| Uniform margin | yes | `-V margin=36pt` / `-V margin=0.4in` (default is `1in` = 72pt) | first-text-run `yMin` moved 72 → 36; md5 changed |
| Per-side margins | **no** | `margin-left`, `margin-right`, `margin-top`, `margin-bottom`, `margin-inner`, `margin-outer`, `margin-x`, `margins`, `pdf-margin`, `geometry=margin=…` | every one byte-identical to baseline |
| Body font size | yes | `-V fontsize=9pt` | md5 changed, line height shrank |
| Line spacing | **no** | `-V linestretch=1.4` | byte-identical |
| `@page` rules / named page masters | **no** | — | CSS is not read at all |

Consequence for a digest: **no gutter asymmetry.** A print-ready inner/outer margin
(wider at the spine) is impossible; weavon only offers one uniform margin on all four sides.

### `--pdf-preset` measured (same `multi.md`, `papersize` honoured on top)

| preset | page size (no papersize) | pages @396×612 | running head | footer |
|---|---|---|---|---|
| *(none)* / `article` | 612×792 letter | 21 | — | page number |
| `book` | **432×648 (6×9in)** | 14 | document title | *(none)* |
| `report` | 612×792 | 21 | document title (right) | page number |
| `letter`, `resume` | 612×792 | — | — | — |
| `slides` | 720×405 | — | — | — |

Running headers/footers therefore exist but are **preset-canned**: `-V header=`,
`-V header-left=`, `-V footer=`, `-V footer-center=`, `-V page-numbers=` are all
ignored (byte-identical). No chapter-name running head, no "Gens Togata · §" style header.

## 2. Book/project file and templates

| Item | Supported | Exact key | Evidence |
|---|---|---|---|
| Project file | yes | `weavon.yaml`, read automatically; `--config PATH`, `--trust-config`, `--profile NAME`, `--print-config` | `weavon init`, `weavon --print-config` |
| Book scaffold | yes | `weavon init --template book` → `weavon.yaml`, `ch01.md`, `ch02.md`, `data/metrics.csv` | ran it |
| Book keys | yes | `title`, `author`, `from`, `output-dir`, `chapters: [...]`, `targets: [pdf, epub, docx, html]`, `search: true`, `number-sections: true` | generated `weavon.yaml` |
| Multi-target build | yes | `weavon build --trust-config [--target all\|pdf,…]` | `Built 4/4 targets (0 failed) … in 11 ms` → `dist/book.{pdf,epub,docx}`, `index.html`, `search.json` |
| Other templates | yes | `paper`, `resume`, `slides`, `invoice`, `report` | `weavon init --help` |
| Book PDF uses `book` preset | yes | implicit | book demo PDF was `432 x 648 pts` with a title running head |
| Separate cover/title page in PDF | **no** | `-V titlepage=true`, `-V title-page=true`, `-V cover-image=…` all ignored | byte-identical; title block renders inline at the top of page 1 |
| User template for PDF | **no** | `--template` applies to text writers; the embedded engine renders from the AST | no PDF template in `-D/--print-default-template` |

## 3. CSS support level of the embedded engine

| Feature asked for | Supported | Note |
|---|---|---|
| CSS at all (`-c`, `-H`, inline `<style>`) | **no** | byte-identical output; see blocker above |
| `column-count` multi-column | **no** | no column model |
| `column-span: all` banners for H1/H2 | **no** | — |
| Full-width tables breaking out of columns | **n/a** | no columns to break out of; tables are rendered full-measure |
| `@page` rules | **no** | page geometry only via `papersize`/`margin` variables |
| small-caps | **yes** | `[text]{.smallcaps}` (`+bracketed_spans`) **and** `<span style="font-variant: small-caps">` both render as true small caps — measured glyph box 10.43pt vs 12.28pt for adjacent body text |
| superscript | **yes** | markdown `x^abc^` (`+superscript`) and raw `<sup>def</sup>` both raise and shrink: `yMin 156.88 / height 8.59` vs body `yMin 157.53 / height 12.28`. Subscript `z~ghi~` likewise. Good enough for `{{N}}` endnote markers. |
| custom `@font-face` (TTF) | **no** as CSS | only the `mainfont` variable — see §5 |
| running headers/footers | **preset-only** | see table in §1 |

Docs lag the binary here: `docs/VISION.md` still lists *"Inline HTML in PDF | Render
common inline HTML (`<sup>`, `<sub>`, and a `<span>` with a style) in embedded PDF
output. | **Open.**"* — but 0.2.0 already renders all three. Verified empirically, not
from the doc.

## 4. TOC generation

| Item | Supported | Evidence |
|---|---|---|
| TOC in **PDF** | **no** | `weavon toc.md --pdf-engine=embedded --toc --toc-depth=2 -s -o toc.pdf` → byte-identical to the run without `--toc`; `pdftotext` shows no TOC, `Pages: 1` |
| Two-level depth | **no (PDF)** | `--toc-depth=2` likewise a no-op |
| Dotted leaders | **no** | nothing to lead |
| Real page numbers | **no** | — |
| TOC in **HTML/EPUB** | yes | same source → `<nav id="TOC" role="doc-toc">` with the full two-level `<ul>` nest |
| PDF bookmarks | yes | `/Outlines` present (root `README.md`: *"The PDF has bookmarks (`/Outlines`), links, tables, code blocks, callouts and footnotes"*) |
| `number-sections` in PDF | **no** | `--number-sections` byte-identical; numbering appears in HTML/EPUB only |

So *Gens Togata*'s printed two-level TOC with dotted leaders and page numbers would have
to be produced outside weavon entirely.

## 5. Font embedding/subsetting of `assets/fonts/GenesysGlyphsAndDice-3.0.ttf`

| Item | Supported | Evidence |
|---|---|---|
| Embed + subset a custom TTF | **yes** | `-V mainfont=/abs/path/GenesysGlyphsAndDice-3.0.ttf` → `pdffonts`: `YXSTPH+GenesysGlyphsAndDice   CID TrueType   Identity-H   emb=yes sub=yes uni=yes` (plus a synthesised `-Bold`) |
| Automatic fallback for glyphs the main font lacks | yes | latin falls through to bundled `Arimo-Regular` in the same PDF |
| **Per-span font selection** | **no** | this is the problem — see below |
| PUA dice glyph with the default font | **no** | U+F0E1 renders as `?` (notdef) with bundled Croscore fonts |
| Font list / fallback chain in `mainfont` | **no** | `-V mainfont=Arimo,/path/Genesys.ttf` and the reverse order are both rejected silently → only `Arimo` embedded, glyph still `?` |
| Register a TTF as a general fallback via the data dir | **no** | copying the TTF into `<data-dir>/fonts/` (the `weavon setup --fonts` folder) does nothing; the packs are a fixed list: `cjk` (Kosugi), `arabic` (DroidNaskh), `math` (STIXTwoMath) |
| `sansfont`, `monofont`, `pdf-font`, `fontfile` | **no** | all byte-identical |

**The gap:** the only way to get the Genesys glyphs into the PDF is to make the Genesys
TTF the *whole document's* main font — at which point every latin letter that the font
happens to define is replaced by a dice symbol. Rendered proof
(`pdftoppm -r 150 -png mix_gen.pdf`), source text
`Plain latin body and a PUA glyph  inline here.`:

> P●⋏in ●⋏✲in bo✖ ⋏n✖ ⋏ PUA ◈●⁄☻♤ in●ine ♤ere.

(transcription approximate — the symbols are Genesys dice/result glyphs; only the
letters Genesys does *not* define, such as `i`, `n`, `o`, `e`, `r`, `P`, `U`, `A`,
survived as latin via the Arimo fallback.)

Inline dice glyphs inside running prose are therefore not achievable.

## 6. Raw HTML / divs / classes passthrough

| Item | Supported | Evidence |
|---|---|---|
| `<div class="sidebar">` box | **content only, no box** | the div's children are rendered as ordinary blocks; the element, its class and any styling are dropped |
| Fenced div `::: {.sidebar}` | same | content rendered, no frame/background/float |
| Statblock panel | **no** | ditto — just stacked paragraphs and a list |
| Cover page | **no** | no title-page mechanism (§2) |
| Inline `<sup>`, `<sub>`, `<span style>` | **yes** | §3 |
| Images | yes | JPEG and PNG embedded; SVG rendered natively (root `README.md`) |

## 7. PDF tags / accessibility

| Item | Supported | Evidence |
|---|---|---|
| Tagged PDF by default | **yes** | `pdfinfo` → `Tagged: yes`, every probe, with no extra flag |
| PDF/UA-1 | yes | `--pdf-standard=ua-1` (exit 0) |
| PDF/A-2b, PDF/A-2u | yes | `--pdf-standard=a-2b|a-2u` |
| Alt text on figures | yes (documented) | root `README.md`: *"it adds accessibility tags with alt text for figures"* |
| Reproducible bytes | yes | `SOURCE_DATE_EPOCH` → identical md5 across runs (relied on throughout this note) |
| PDF version | 1.7 | `pdfinfo` → `PDF version: 1.7` |

This is strictly better than the WeasyPrint path, which is untagged today — worth keeping
in mind as an accessibility argument *independent* of the layout question.

## 8. Speed and footprint (incidental, for the final verdict)

* 20KB markdown → 21-page PDF in **0.02 s** (`/usr/bin/time`).
* Book demo: 4 targets (PDF+EPUB+DOCX+HTML+search.json) in **11 ms**.
* Binary 13.7 MB, needs only libc/libm/libgcc_s (per `01-setup.md`); would replace
  `apt libpango/libharfbuzz` + `pip weasyprint` in CI.

---

## Bottom line for the spike

Weavon answers **Q1 yes** and nothing else that matters to this book's design.
Q2 (two columns + full-width banners + breakout tables) and Q3 (dotted-leader TOC with
page numbers) are both hard "no", and Q4 is only partly satisfied: small caps and
superscript endnote markers work, but inline dice glyphs, sidebars, statblocks and the
cover do not.

Those are not configuration gaps that more digging would close. They follow from the
architecture: the embedded engine renders directly from the document AST and never
builds a CSS box tree (`docs/ADR.md`, ADR 31: *"Build an AST-direct embedded PDF engine
in `weavon-pdf`"*), and the CSS-presets item that would soften this is still marked
**Open** in `docs/VISION.md`.

Recommendation for whoever writes the verdict: weavon is a genuine upgrade for
*tagged, reproducible, TeX-free, fast* PDF of structurally simple documents, and
`render.py`'s content/presentation split would make a weavon target cheap to add
for an EPUB/DOCX/HTML edition. It is not a WeasyPrint replacement for the print
digest, because the print digest is a CSS layout.

## Reproduction

Every probe script is in `$TMPDIR/wtest/` (`pagesize.sh`, `margins.sh`, `probe2.sh`,
`probe3.sh`) with its fixtures (`t.md`, `geo.md`, `toc.md`, `col.md`, `mix.md`,
`multi.md`, `style.css`, `head.html`). Scratch is pruned after 24h; the commands in
this note are self-contained.
