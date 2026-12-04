# VERDICT — weavon as the *Gens Togata* PDF engine

**Throwaway spike. Do not merge. See `README.md` in this directory.**

| | |
|---|---|
| Verdict | **NOT FEASIBLE** as the renderer for the print digest. Feasible only as a *second*, single-column accessible edition. |
| Recommendation | **Abandon** the replacement idea. Optionally keep `make weavon-all` as an EPUB/HTML/DOCX side target — a separate, much smaller decision. |
| Base commit | `01e18c2` (**v0.20.20**), *Restore two-column layout and margin sidebars after image merge* |
| Spike branch | `spike/weavon-pdf` @ `3d3214f`, pushed as `spike/weavon-pdf-v0.20.20` |
| Worktree | `/home/user/code/gens-togata.weavon-pdf` |
| weavon version | 0.2.0 (Pandoc 3.13 compatible), prebuilt x86-64 binary |

## Say it plainly, at the top

**weavon cannot do CSS-driven multi-column layout.** Its embedded PDF engine does not
read CSS at all — `-c/--css`, `-H/--include-in-header` and inline `<style>` produce
byte-identical PDFs — and it has no non-CSS column model either: Pandoc `::: columns`
divs stack vertically. *Gens Togata*'s page is a two-column flow with full-width H1/H2
banners and breakout tables; that page cannot be built by this engine. The blocker is
architectural, not a missing flag: the engine renders AST-direct and never builds a CSS
box tree (`docs/ADR.md` ADR 31), and the CSS/page-preset roadmap item is still marked
**Open** in `docs/VISION.md`. Columns were **not faked**; the prototype stopped at the
blocker and the reproduction is the evidence
([`evidence/q2-columns-blocker-repro.txt`](evidence/q2-columns-blocker-repro.txt)).

## Two premises of this spike turned out to be obsolete

1. **WeasyPrint is already gone from main.** Commit `d5b0de0` "Migrate PDF renderer to
   Takumi" replaced the renderer and deleted `render.py`. `git grep -il weasyprint
   origin/main` → 0 files; same for `libpango|libharfbuzz`. The card's goal — "replace
   WeasyPrint, drop the apt+pip footprint" — was achieved by someone else with a
   different engine. Re-baselining WeasyPrint on current main was therefore impossible;
   everything is measured **against Takumi**, same `content.yaml`.
2. **"52 pages" is dead.** Current main is **113 pages**. The v0.20.0 WeasyPrint numbers
   in [`00-baseline.md`](00-baseline.md) are history and are labelled as such.

## Headline, like for like (same `content.yaml`, same host)

| | takumi (current main) | weavon |
|---|---|---|
| Pages | 113 | 112 |
| Page size, every page | 396 × 612 pt | 396 × 612 pt |
| Tagged | yes | yes |
| Build, warm, mean of 3 | **13.95 s** | **0.88 s** (layout alone 0.30 s) |
| Genesys glyph face embedded | yes (`+GenesysGlyphsAndDice`) | **no** |
| Body face | Libre Baskerville (serif) | Arimo (sans) |
| Printed TOC | 100 entries, 2 levels, leaders, 100/100 page numbers verified | **none** |
| Chapters starting their own page | 9/9 | 2/9 |

## Questions 1–6

**Q1 — Page size 396 × 612 pt.** ✅ **Yes, both engines, on every page** (not just page 1).
weavon only reaches it through gap G6: `weavon.yaml` rejects `papersize`/`margin`/
`fontsize`, so the geometry has to live in the first chapter's front matter.
→ [`evidence/q1-page-size.txt`](evidence/q1-page-size.txt)

**Q2 — Two-column body, full-width H1/H2 banners, breakout tables.** ⛔ **No — hard blocker.**
The repo's own `.cols` CSS is ignored byte-for-byte (`md5sum nocss.pdf css.pdf` identical);
column divs stack (same `xMin`, lower `yMin`). Banners and breakout tables are then moot —
every weavon block is already full measure.
→ [`evidence/q2-columns-blocker-repro.txt`](evidence/q2-columns-blocker-repro.txt),
[`evidence/img/sbs-body-twocol.png`](evidence/img/sbs-body-twocol.png),
[`evidence/img/sbs-table-9col.png`](evidence/img/sbs-table-9col.png)

**Q3 — Two-level TOC, dotted leaders, real page numbers.** ⛔ **No TOC page at all in weavon's PDF.**
`toc: true` / `toc-depth: 2` are accepted but only reach the HTML and EPUB targets; both
PDFs do carry `/Outlines` bookmarks. The Takumi side was verified rather than assumed:
100 entries, 10 L1 + 90 L2, and **100/100 printed page numbers land on a page that
actually carries that heading**.
→ [`evidence/q3-toc-verification.txt`](evidence/q3-toc-verification.txt),
[`evidence/img/sbs-toc.png`](evidence/img/sbs-toc.png)

**Q4 — Genesys font, small caps, superscripts, sidebars, statblocks, cover.** ⚠️ **Mixed, and the
important half fails.** Genesys glyphs ⛔ (G3: document-wide `mainfont` is the only lever,
and it turns the latin text to dice symbols); small caps ✅ real, verified at 500 dpi;
superscript endnote markers ✅; sidebars, statblocks and endnote apparatus ⚠️ content
survives but every frame, tint and rule is gone; cover ⚠️ no cover page — title, festoon
and legal block flow down page 1 under a running head and folio.
→ [`evidence/q4-pdffonts.txt`](evidence/q4-pdffonts.txt),
[`evidence/q4-smallcaps.txt`](evidence/q4-smallcaps.txt),
`evidence/img/sbs-{sidebar,statblock,endnotes,cover,glyphs}.png`

**Q5 — Page count and visual diff.** 113 → **112 pages**, near parity for opposite reasons on
each side: weavon loses the cover, both TOC pages and 7 of 9 chapter breaks, and wins them
back in single-column setting and in tables that inflate to a page each. Content coverage
58,672 vs 57,718 extracted words (98.4 %) — **no block type is silently dropped**. Eight
before/after pairs at 150 dpi, each located by prose probe so the two panels show the
*same* `content.yaml` block.
→ [`evidence/q5-page-map.txt`](evidence/q5-page-map.txt),
[`evidence/q5-content-coverage.txt`](evidence/q5-content-coverage.txt),
[`evidence/img/`](evidence/img/)

**Q6 — Build time and CI footprint.** weavon is **~16× faster end to end** (0.88 s vs 13.95 s)
and ~46× faster on layout alone (0.30 s). That is the one unambiguous win. But the apt+pip
footprint it was meant to delete **was already deleted** by the Takumi migration, and the
spike's weavon path still needs python + `uv` + `ruamel.yaml` for `render.py` — so adopting
it as drawn **adds** a second language runtime next to bun instead of removing one.
→ [`evidence/q6-build-time-and-footprint.txt`](evidence/q6-build-time-and-footprint.txt),
[`evidence/q6-rebaseline-current-main.txt`](evidence/q6-rebaseline-current-main.txt)

### CI footprint, side by side

| | current main (Takumi) | weavon as prototyped |
|---|---|---|
| Install steps | `oven-sh/setup-bun@v2` + `bun install --frozen-lockfile` (5 deps / 50 lockfile lines, **54 MB** `node_modules`); `astral-sh/setup-uv@v6` for `uvx pdfimpose` | one `curl … install.sh` → **14 MB** static binary (libc/libm/libgcc_s only) — **plus** the same python + `uv` + `ruamel.yaml` for `render.py` |
| apt / pip | none | none |
| Layout time | 13.95 s | 0.88 s |
| Net change | — | saves ~13 s of build, saves no install class, adds a runtime |
| *(historical, v0.20.0 WeasyPrint)* | *12 s apt (~5.3 MB) + 4 s pip (14 pkgs, 66 MB), 16.4 s layout, 52 pages* | — |

## Every gap

| # | What is missing | Severity | Workaround / upstream |
|---|---|---|---|
| **G1** | No CSS, no multi-column layout; `-c`, `-H`, `<style>` are no-ops; column divs stack | **Blocker** | None. Architectural (ADR 31, AST-direct). Upstream `docs/VISION.md` "PDF page presets" = **Open**. Faking columns was out of scope and was not done. |
| **G2** | No printed TOC in the PDF target: no leaders, no page numbers | **Blocker** | Would have to be generated outside weavon entirely. `toc: true` works for HTML/EPUB; `/Outlines` bookmarks exist in the PDF. |
| **G3** | Genesys glyph font cannot be applied to dice runs — no per-span font selection; `mainfont` is document-wide and mangles all latin | **Blocker** | Prototype degrades `[[advantage]]` to the small-caps die *name*. Readable, but a Genesys book that spells out "ADVANTAGE ADVANTAGE" is a different product. Upstream feature request: per-span / fallback-chain fonts. |
| **G4** | Sidebars, statblocks, procedure/readaloud/synopsis boxes lose frames, tints, rules and `break-inside: avoid` | **Major** | None without CSS (G1). Content survives and is legible; the design does not. |
| **G5** | No cover page; no `@page :first` margin override; title block flows inline on page 1 under the running head | **Major** | None. `-V titlepage`, `-V cover-image` ignored. |
| **G6** | `weavon.yaml` rejects `papersize`/`margin`/`fontsize`; `book` preset forces 432 × 648 | **Minor** | Put the geometry in the first chapter file's YAML front matter (what the prototype does). |
| **G7** | `weavon build` refuses an `output-dir` outside the project root; the same sandbox blocks `../../assets/…` images | **Minor** | Copy assets into the project dir, copy the finished PDF out via the Makefile. |
| **G8** | No table column-width or per-table font control; the 9-column gear table wraps headers mid-word | **Major** | Only the global `fontsize`. No `colwidths` equivalent; upstream gap. |
| **G9** | `weavon build` ignores `SOURCE_DATE_EPOCH` in book mode — wall-clock `CreationDate` leaks | **Minor** | Compare page count / file size / extracted text instead of bytes. Upstream bug: single-file path honours it, book mode does not. |
| **G10** | Chapter page breaks lost: 9/9 chapters start a fresh page in Takumi, **2/9** in weavon | **Major** | Needs `page-break-before`, i.e. CSS (G1). Could be forced only by restructuring the projection. |
| **G11** | Body set in Arimo (sans) against the digest's serif; the engine default is the only typeface | **Major** | The sole lever is `mainfont`, already spent by G3. A serif edition means giving up the dice font permanently. |
| **G12** | *(process, not weavon)* The spike's `render.py` projection has no home on main — main deleted `render.py` in `d5b0de0` | **Major** | Any future weavon work must be rewritten against `src/render.tsx`, or it begins life as an unmaintained fork of the content walker. |

Four blockers-or-majors (G1, G2, G3, G10) are each independently fatal to reproducing the
digest, and none has a workaround that does not change the product.

## Recommendation: abandon

Not "proceed after upstream fixes." Closing G1 means building a CSS box tree or a column
model in an engine whose stated architecture is AST-direct — a rewrite of the thing, not a
patch, and it is only item-level **Open** on the roadmap. G2, G3, G10 and G11 all follow
from the same absence. Meanwhile the one real win, 13 s of build time, is now being won
against Takumi, which already shipped the dependency cleanup that originally motivated
this card.

What is genuinely worth something, and is a separate decision: from the same
`content.yaml`, weavon produces a fast, tagged, reproducible **single-column reading
edition** plus EPUB, DOCX and a searchable HTML site in under a second. If an accessible
companion edition is wanted, `make weavon-all` is the cheap way to get one — but it would
have to be re-implemented as a Takumi-side target in `src/`, per G12, and it must never be
confused with the print digest.

## Re-running the evidence

```sh
cd /home/user/code/gens-togata.weavon-pdf        # worktree on spike/weavon-pdf
make pdf                                          # takumi baseline  -> dist/Gens Togata.pdf
make weavon-pdf                                   # candidate        -> dist/Gens Togata (weavon).pdf
bash  spike-notes/evidence/run-q1-q4.sh           # Q1 page size, Q4 fonts
python3 spike-notes/evidence/verify_toc.py        # Q3 TOC + page-number verification
bash  spike-notes/evidence/run-q2-repro.sh        # Q2 columns blocker reproduction
uv run --quiet --with ruamel.yaml python spike-notes/evidence/map_pages.py   # Q5 page map
bash  spike-notes/evidence/make_images.sh         # Q2/Q4/Q5 before/after images
bash  spike-notes/evidence/run-q6.sh              # Q6 timings + footprint
```

## Separate finding for main, not fixed here

`AGENTS.md` on main states the page is 4.25in × 5.5in (306 × 396 pt). The actual trim since
`b5397b7` / v0.19.0 is **5.5in × 8.5in = 396 × 612 pt**, confirmed by `styles.css`, the local
rebuild and the published release assets. Reported, deliberately not fixed on this branch.
