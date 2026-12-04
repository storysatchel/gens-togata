# 00 — Baseline: the WeasyPrint pipeline at v0.20.0

Captured 2026-12-04 from a detached worktree at tag **v0.20.0** (`8af2944`). Main
was not modified; the build ran in `$TMPDIR/gt-baseline-v0200`.

This is the "before" picture the weavon spike has to be measured against: what the
pipeline is, every display-aware construct it relies on, the numbers the output
hits today, and what it costs to build.

---

## 1. The pipeline

```
content.yaml ──┐
               ├─► render.py ─┬─► build/book.html   ──► weasyprint ──► dist/Gens Togata.pdf
styles.css ────┘              │   (styles.css INLINED)
                              └─► audio/part_1..9.txt + audio/transcript.txt   (TTS narration)

styleguide.yaml ─► render.py ─► build/styleguide.html ─► weasyprint ─► dist/Gens Togata - Style Guide.pdf
```

Driven by `Makefile`: `all: pdf styleguide`; `pdf: render` then
`weasyprint build/book.html "dist/Gens Togata.pdf"`. `render` is
`uv run --quiet --with ruamel.yaml python render.py`.

### Facts an engine swap has to respect

- **`styles.css` is not linked, it is inlined.** `render.py:116` emits
  `<style>{CSS}</style>` into the document head. There is no stylesheet file in
  `build/`. Anything that consumes `build/book.html` gets one self-contained file.
- **Two asset references are relative to `build/`**, not to the repo root:
  - `@font-face … url('../assets/fonts/GenesysGlyphsAndDice-3.0.ttf')` (styles.css:39)
  - `<img class="festoon" src="../assets/cover-festoon.png">` (render.py:117)
- **`render.py` is the only display-aware code** (AGENTS.md's hard rule).
  `content.yaml` carries typed blocks and no markup; `to_html()` and `to_speech()`
  are two independent projections of the same block tree. A weavon path must be a
  *third projection*, not a transformation of the HTML.
- **14 chapters**, 187,506 B of YAML → 218,694 B of HTML → 52-page PDF.
- Narration is a side effect of `make render`: 9 parts, 24,257 words total. It is
  engine-independent and unaffected by a PDF-engine swap.

---

## 2. Display-aware construct inventory

Everything below is layout behaviour the current PDF depends on. Grouped by how
hard it is likely to be to reproduce.

### 2a. Page model (`styles.css:1-8`)

| Construct | Declaration |
|---|---|
| Page size | `@page { size: 5.5in 8.5in }` → **396 × 612 pt** half-letter digest |
| Margins | `0.5in 0.5in 0.55in 0.5in` |
| Running folio | `@bottom-center { content: counter(page) }`, 8pt, `#6b4a1b` |
| Cover exception | `@page :first { @bottom-center { content: "" } margin: 0 }` — no folio, zero margin |
| Base type | `html { font-size: 7pt; line-height: 1.26 }`, DejaVu Serif |

### 2b. Multi-column flow and break-out — the load-bearing one

| Construct | Declaration |
|---|---|
| Two-column body | `.cols { column-count: 2; column-gap: 0.15in }` |
| Full-width break-out | `column-span: all` on `h1.ch`, `h2`, `.scenario-h`, `.endnotes` |
| Chapter page break | `.chapter { page-break-before: always }` |
| TOC isolation | `.toc { break-before: page; break-after: page }` |
| Float-free orphan control | `break-inside: avoid` on `.statblock`, `.sidebar`, `.proc`, `.ex`, `.readaloud`, `table.gear tr`; `break-after: avoid` on `h3` |

`render.py` drives this structurally too (`to_html`, lines 135-158): `openc()` /
`closec()` wrap runs of blocks in `<div class="cols">`, and any block flagged
`full=True` **closes the multicol**, emits `<div class="fullw">…</div>`, then
reopens it. `full=True` applies to `h2`, `table`, `endnotes`, and — via the
`after_head` flag — a bare `type: p` immediately following an H1 or H2.

So full-width behaviour is achieved **twice**: once in the DOM (`.fullw` outside
`.cols`) and once in CSS (`column-span: all`). A replacement engine needs either
mechanism to work; it does not need both.

### 2c. TOC with leaders and real page numbers (`styles.css:75-82`)

```css
.toc-l1 a::after, .toc-l2 a::after {
  content: leader('.') target-counter(attr(href url), page);
}
```

This is CSS Generated Content for Paged Media. Two levels: `.toc-l1` (chapters,
8pt bold uppercase maroon) and `.toc-l2` (h2/h3/scenario, 6.6pt, indented 13pt).
`render.py` runs a TOC pre-pass (lines 124-132) emitting `#c{ci}` / `#c{ci}s{si}`
hrefs, and the chapter loop stamps the identical ids. Page numbers are resolved at
layout time — nothing is hard-coded. **This is the single most engine-specific
feature in the document.**

### 2d. Typographic effects

| Construct | Where |
|---|---|
| Small-caps | `font-variant: small-caps` on `h2`, `.tag`, `.ex .lbl`, `.scenario-h` |
| Uppercase + tracking | `h1.ch`, `h3`, `.act`, `.toc-l1 a`, `.endnotes h4`, `.statblock .nm` |
| Superscript endnote marker | `sup.en { font-size: .64em; line-height: 0; vertical-align: super }`, gold, bold |
| Justification | `text-align: justify` on `p` and `li` (visible letter-fitting on every body page) |
| Inline emphasis | `**` → `<strong>`, `*` → `<em>` via `md_html` |

### 2e. Boxed components

| Component | Styling |
|---|---|
| `.statblock` | 1px `#6e1b1b` border, `#f6efdf` fill, 2px radius, `break-inside: avoid`; contains a nested `.chars` table (one header row reverse-video, one value row, centered) |
| `.sidebar` | 2px left rule `#8a5a12`, `#f1e7cf` fill, 6.4pt |
| `.proc` | full border `#8a5a12`, `#faf5e6` fill, numbered `<ol>` |
| `.ex` / `.synopsis` | 2px left rule, tinted fill |
| `.readaloud` | 0.8px border, `#efe3c6` fill, italic, 2px radius |
| `.chk` | dashed `#b89b63` border |
| `table.gear` | `width:100%`, collapsed borders, reverse-video `th` (`#6e1b1b` on `#f6efdf`), zebra `tr:nth-child(even)` `#f3ead6`, `vertical-align: top`, 5.9pt |
| `.motiv` variant | first column centered + bold, 7% width |

### 2f. Cover (`styles.css:47-53`, `render.py:117-121`)

`height: 100vh` flex column, white, `page-break-after: always`. Line-art festoon
`<img>` at `width: 100%`. Title 34pt bold; subtitle 13pt uppercase, 2.5px tracking;
tagline 10.5pt italic. The imprint line `.psys` is **absolutely positioned**
(`bottom: 0.5in`) rather than pushed by flex auto-margins — WeasyPrint ignores
flex auto-margins, so this is already a documented engine workaround.

### 2g. Glyph font (`styles.css:39-46`, `render.py:14-27`)

`@font-face { font-family: 'Genesys'; src: url('../assets/fonts/GenesysGlyphsAndDice-3.0.ttf') }`.
`md_html` maps `[[boost]]`, `[[setback]]`, `[[advantage]]`, `[[success]]`,
`[[triumph]]`, `[[despair]]`, `[[threat]]`, `[[failure]]`, `[[difficulty]]`,
`[[ability]]`, `[[proficiency]]`, `[[challenge]]` and the bare `●` to
`<span class="gly {color}">c</span>` where `c` is a Latin letter in the glyph font.
Six colour classes: boost `#1f8f80`, setback `#231f20`, difficulty `#552c7f`,
ability `#2e8b43`, proficiency `#b99400`, challenge `#771214`. `.gly` is sized
`1.15em` with `vertical-align: -0.08em` and `letter-spacing: 0.5px`.

Non-dice `[[Mythic]]`, `[[Fated]]`, `[[Grounded]]` fall through to `.tag`
(small-caps, bold, gold).

### 2h. Block-type → markup map (`render.py:80-111`)

`h3` `h4` `scenario` `p`(styles: body/lead/small/deriv/act/chk) `readaloud`
`synopsis` `example` `sidebar` `procedure` `list` `table` `statblock` `endnotes`.
Fourteen types; any weavon path must cover all fourteen or the content silently
drops.

---

## 3. Baseline evidence

### 3.1 Build (local, warm, detached worktree at v0.20.0)

```
$ time make                       # all = pdf + styleguide
make  19.83s user 0.56s system 98% cpu 20.790 total

$ time make render                # content.yaml -> HTML + 9 narration parts
real    0m0.332s

$ time make pdf                   # render + weasyprint (book only)
real    0m16.896s

$ time weasyprint build/book.html /dev/null
real    0m16.412s
```

**~97% of the build is WeasyPrint layout.** `render.py` costs 0.33 s. The style
guide accounts for the remaining ~3.9 s. Any engine swap is competing against a
16.4 s layout step, and is *not* competing against the renderer.

### 3.2 PDF identity

```
$ pdfinfo "dist/Gens Togata.pdf" | grep -E 'Pages|Page size|Producer'
Producer:        WeasyPrint 70.0
Pages:           52
Page size:       396 x 612 pts
```

52 pages, 396 × 612 pt, PDF 1.7, 541,419 bytes, `Tagged: no`.

```
$ pdffonts "dist/Gens Togata.pdf"
name                                 type              encoding         emb sub uni
KTGASA+DejaVu-Serif-Bold             CID TrueType      Identity-H       yes yes yes
BAWKYD+DejaVu-Serif                  CID TrueType      Identity-H       yes yes yes
ZQSDIT+DejaVu-Serif-Italic           CID TrueType      Identity-H       yes yes yes
WZXFVY+DejaVu-Serif-Bold-Small-Caps  CID TrueType      Identity-H       yes yes yes
YVKGEF+DejaVu-Serif-Bold-Italic      CID TrueType      Identity-H       yes yes yes
JDPLLM+Genesys                       CID TrueType      Identity-H       yes yes yes
ECYXMQ+WenQuanYi-Zen-Hei-Medium      CID TrueType      Identity-H       yes yes yes
```

All seven embedded and subset. **`+Genesys` is present** — the acceptance signal.
Note `DejaVu-Serif-Bold-Small-Caps` is a real synthesised face, i.e. small-caps is
being produced by font selection, not by faking capitals.

### 3.3 Cross-check against the published v0.20.0 release

```
$ gh release download v0.20.0 --repo storysatchel/gens-togata --pattern '*.pdf'
Gens-Togata-v0.20.0.pdf              52 pages, 396 x 612 pts, ESKRSD+Genesys  ✓
Gens-Togata-Style-Guide-v0.20.0.pdf   7 pages, 396 x 612 pts, ESKRSD+Genesys  ✓
```

Local rebuild matches the shipped artifact on page count, page size and font
embedding. **One difference**, worth knowing before the swap:

- published 7th font: `XKQQSR+DejaVu-Sans` — local 7th font: `ECYXMQ+WenQuanYi-Zen-Hei-Medium`
- cause: `★` (U+2605) appears 11 times in the rendered HTML and is **not in
  DejaVu Serif's cmap** (3,741 glyphs). The engine falls back to whatever the host
  fontconfig offers — DejaVu Sans on the CI runner, WenQuanYi locally.
- consequence: file sizes differ (534,747 B published vs 541,419 B local) purely
  from the fallback face. Any replacement engine will hit the same character, and
  a stricter engine may render `★` as `.notdef` instead of silently falling back.

### 3.4 Representative pages — `spike-notes/baseline/`

Rendered with `pdftoppm -r 150 -png`, 825 × 1275 px each. All eleven were visually
checked; the descriptions below are what is actually on the page, not what the
block types imply.

| File | PDF page | What it is evidence of |
|---|---|---|
| `01-p01-cover.png` | 1 | Cover: white ground, line-art festoon + theatre mask, 34pt title, tracked uppercase subtitle, italic tagline, imprint pinned to the bottom margin. No folio. |
| `02-p03-toc-leaders.png` | 3 | TOC page 1 of 2. Two levels, dotted leaders, right-aligned real page numbers, full-width `CONTENTS` banner with rule. Single column. |
| `03-p06-endnote-markers-twocol.png` | 6 | Two-column body under a full-width H1 banner and full-width lead paragraph. Superscript endnote markers 1-7 in gold inside justified prose. Gold uppercase H3 heads. |
| `04-p07-sidebar-endnotes-smallcaps.png` | 7 | Two sidebar boxes (one per column, tan fill + gold left rule), small-caps `.tag` runs (GROUNDED / FATED / MYTHIC), and the full-width numbered **NOTES** block spanning both columns at the chapter end. |
| `05-p08-h1-h2-banner-statblocks.png` | 8 | Full-width H1 chapter banner, full-width lead paragraph, full-width small-caps H2 banner (`ARCHETYPES`), then two-column flow carrying a sidebar and three statblock cards with reverse-video characteristic tables. Dice glyphs inside a statblock field. Folio `8`. |
| `06-p14-dice-glyphs-dense.png` | 14 | Densest dice-glyph page: teal boost squares, black setback squares, gold advantage chevrons, purple difficulty, gold triumph, black despair — inline at 1.15em in justified two-column text. |
| `07-p16-fullwidth-table-9col.png` | 16 | The 9-column × 11-row weapons table breaking out of the two-column flow to full width, zebra striped, no overflow at the trim. Chapter H1 banner above. |
| `08-p17-fullwidth-table-dice.png` | 17 | Armor/shields table (6 cols) plus difficulty/boost/setback glyphs in body text. |
| `09-p22-statblock-adversaries.png` | 22 | Adversaries chapter opening — statblock cards with characteristics tables, one per column. |
| `10-p31-procedure-box.png` | 31 | `procedure` block (bordered, numbered `<ol>`) in column flow. |
| `11-p32-readaloud-scenario.png` | 32 | `scenario` full-width banner + `readaloud` italic boxes + `synopsis`. |

Supporting files in the same directory:

- `page-map.json` — every sidebar / statblock / table / endnote / dice-glyph /
  small-caps occurrence mapped to its PDF page in the baseline.
- `find_pages.py` — the script that produced it. Re-run it against a weavon PDF to
  get the same map for the "after" side and diff page assignments mechanically.
  (`uv run --quiet --with ruamel.yaml python find_pages.py`, from a build dir.)

Two gotchas learned building that map, worth not re-learning:

- `pdffonts -f N -l N` is **useless per page** here. WeasyPrint puts all fonts in
  a shared resource dictionary inherited by every page, so all 52 pages report all
  7 fonts. Locate glyphs by text, not by font.
- A text probe spanning a `[[dice]]` token or a `{{N}}` marker can never match the
  extracted page text — the former becomes a glyph, the latter a superscript digit
  glued to the adjacent word. Probe only the longest marker-free prose segment.

---

## 4. CI footprint

No Dockerfile, no `requirements.txt`, no `pyproject.toml`. Dependencies are pinned
inline in `.github/workflows/release.yml` on a stock `ubuntu-latest` runner.

**apt** (step 3): `libpango-1.0-0 libpangocairo-1.0-0 libpangoft2-1.0-0
libharfbuzz0b libharfbuzz-subset0 fonts-dejavu-core`, `--no-install-recommends`,
then `fc-cache -f`.

Installed size of the six direct packages (measured locally, Ubuntu noble —
comparable to the runner):

| Package | Installed |
|---|---|
| fonts-dejavu-core | 2,292 KB |
| libharfbuzz0b | 1,140 KB |
| libharfbuzz-subset0 | 1,086 KB |
| libpango-1.0-0 | 530 KB |
| libpangoft2-1.0-0 | 150 KB |
| libpangocairo-1.0-0 | 108 KB |
| **direct total** | **≈ 5.3 MB** |

(Transitive glib/cairo/freetype/fribidi are already on the runner image, so the
apt step only pays for these.)

**pip** (step 5): `pip install "weasyprint>=60" "ruamel.yaml"`. Resolved closure,
measured in a clean venv:

```
weasyprint 70.0, pydyf, tinycss2, tinyhtml5, cssselect2, pyphen, fonttools,
pillow, cffi, pycparser, brotli, zopfli, webencodings, ruamel-yaml
→ 14 packages, 66 MB site-packages
```

**Wall clock**, run `40273154152` (the actual v0.20.0 tag build):

| Step | Duration |
|---|---|
| Set up job + checkout | 2 s |
| Install WeasyPrint system libraries + fonts (apt) | **12 s** |
| setup-python 3.12 | 0 s (cached on image) |
| Install Python dependencies (pip) | **4 s** |
| Render HTML + narration | 1 s |
| Build PDF (both documents) | **27 s** |
| Publish GitHub Release | 4 s |
| **Job total** | **53 s** |

So the whole WeasyPrint dependency cost in CI is **16 s of install (12 apt + 4
pip) and ~71 MB of footprint**. That is the bar a single static Rust binary has to
beat — it is a real but modest saving. The 27 s layout step is the larger prize.

---

## 5. Flags for the rest of the spike

1. **`AGENTS.md` is stale.** It states the page is "a portrait digest, **4.25in ×
   5.5in (306 × 396 pt)**". The actual page since `b5397b7` (v0.19.0) is 5.5in ×
   8.5in / 396 × 612 pt, which is what `styles.css`, the built PDF and the
   published release all agree on. Not fixed here — this worktree is a throwaway
   spike and the card says don't touch main — but it should be corrected on main
   independently of the spike's outcome.
2. **`origin` has moved well past v0.20.0.** `origin/main` is now `01e18c2` and
   tags run to `v0.20.20`; the local clone and this spike branch are both pinned at
   `8af2944` / v0.20.0. The card specifies v0.20.0 as the baseline, so that is what
   was measured — but "52 pages" is a fact about v0.20.0, not about current main.
   Re-baseline before any merge decision.
3. **Hardest things to port, in order:** (a) `leader('.') + target-counter()` TOC;
   (b) CSS multicol with `column-span: all` break-out; (c) `@page :first` margin
   override for the cover; (d) synthesised small-caps face; (e) `★` font fallback.
4. **Cheapest things to port:** everything in §2e. The boxed components are plain
   borders, fills and `break-inside: avoid` — no engine-specific machinery.
