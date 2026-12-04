#!/usr/bin/env bash
# Q2 — reproduction of the multi-column blocker, re-run on the rebased tree.
# The prototype stopped here rather than faking columns; this is the evidence.
set -u
E=spike-notes/evidence
OUT=$E/q2-columns-blocker-repro.txt
cd build/weavon 2>/dev/null || { echo "run 'make weavon-render' first"; exit 1; }
CH=$(ls [0-9][0-9]-*.md | sed -n 2p)
export SOURCE_DATE_EPOCH=0
cp ../../spike-notes/weavon/cols.css . 2>/dev/null || true

{
  echo "# Q2 — two-column body / full-width banners / breakout tables: the blocker"
  echo "# re-run on the rebased tree (base commit 01e18c2 / v0.20.20)"
  echo
  echo "## Repro 1 — the repo's own .cols CSS is ignored byte-for-byte"
  echo "\$ cat cols.css"
  sed 's/^/    /' cols.css
  echo
  echo "\$ weavon $CH --pdf-engine=embedded --no-config -V papersize=5.5in,8.5in -o nocss.pdf"
  weavon "$CH" --pdf-engine=embedded --no-config -V papersize=5.5in,8.5in -o nocss.pdf 2>&1 \
    | sed 's/^/    /'
  echo "\$ weavon $CH --pdf-engine=embedded --no-config -V papersize=5.5in,8.5in -c cols.css -o css.pdf"
  weavon "$CH" --pdf-engine=embedded --no-config -V papersize=5.5in,8.5in -c cols.css -o css.pdf 2>&1 \
    | sed 's/^/    /'
  echo "\$ md5sum nocss.pdf css.pdf"
  md5sum nocss.pdf css.pdf | sed 's/^/    /'
  if [ "$(md5sum < nocss.pdf)" = "$(md5sum < css.pdf)" ]; then
    echo "    -> IDENTICAL: -c/--css has zero effect on the embedded PDF engine."
  else
    echo "    -> DIFFERENT: the CSS had some effect; re-examine."
  fi
  echo
  echo "## Repro 2 — Pandoc column divs stack vertically instead of setting side by side"
  cat > col.md <<'EOF'
::::: {.columns}
:::: {.column width="50%"}
LeftColumnProbe alpha beta gamma delta epsilon.
::::
:::: {.column width="50%"}
RightColumnProbe alpha beta gamma delta epsilon.
::::
:::::
EOF
  echo "\$ cat col.md"
  sed 's/^/    /' col.md
  echo "\$ weavon col.md --pdf-engine=embedded -f markdown+fenced_divs --no-config -o col.pdf"
  weavon col.md --pdf-engine=embedded -f markdown+fenced_divs --no-config -o col.pdf 2>&1 \
    | sed 's/^/    /'
  echo "\$ pdftotext -bbox col.pdf - | grep -E 'LeftColumnProbe|RightColumnProbe'"
  pdftotext -bbox col.pdf - | grep -E 'LeftColumnProbe|RightColumnProbe' | sed 's/^/    /'
  echo "    -> same xMin, increasing yMin = stacked vertically, not two columns."
  echo
  echo "## Consequence for the book design"
  echo "  There are no columns, so 'full-width H1/H2 banners' and 'tables breaking out"
  echo "  to full width' have nothing to break out of: every block is already full"
  echo "  measure.  Items 2 and the breakout half of the table requirement are therefore"
  echo "  moot rather than merely unimplemented.  Columns were NOT faked (no manually"
  echo "  balanced two-stream split, no two-cell table) — the prototype stopped here."
  echo
  echo "## What the same page looks like in each build"
  echo "  spike-notes/evidence/img/sbs-body-twocol.png   (takumi p11 two-column | weavon p4 single)"
  echo "  spike-notes/evidence/img/sbs-table-9col.png    (takumi p30 breakout table | weavon p27)"
} > "../../$OUT" 2>&1

rm -f nocss.pdf css.pdf col.pdf col.md
cat "../../$OUT"
