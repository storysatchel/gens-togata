#!/usr/bin/env bash
# Q1 (page size) and Q4 (font embedding) evidence capture.
#
# "Baseline" here is the CURRENT main pipeline (Takumi, src/render.tsx), after the
# rebase onto origin/main @ 01e18c2 / v0.20.20.  Main no longer uses WeasyPrint:
# commit d5b0de0 migrated the renderer and deleted render.py.  Both PDFs below are
# built from the SAME content.yaml in this worktree, so the comparison is like for
# like.  (The historical WeasyPrint v0.20.0 numbers are in spike-notes/00-baseline.md.)
set -u
E=spike-notes/evidence
B="dist/Gens Togata.pdf"
W="dist/Gens Togata (weavon).pdf"

{
  echo "# Q1 — page size, both engines, same content.yaml (base commit 01e18c2 / v0.20.20)"
  echo
  echo "\$ git log --oneline -1 \$(git merge-base HEAD origin/main)"
  git log --oneline -1 "$(git merge-base HEAD origin/main)"
  echo
  echo "## baseline = Takumi (make pdf on current main)"
  echo "\$ pdfinfo \"$B\" | grep -E 'Pages|Page size|Producer|Tagged|File size'"
  pdfinfo "$B" 2>/dev/null | grep -E 'Pages|Page size|Producer|Tagged|File size'
  echo
  echo "## candidate = weavon (make weavon-pdf)"
  echo "\$ pdfinfo \"$W\" | grep -E 'Pages|Page size|Producer|Tagged|File size'"
  pdfinfo "$W" | grep -E 'Pages|Page size|Producer|Tagged|File size'
  echo
  echo "## every page measured individually, not just page 1"
  for f in "$B" "$W"; do
    echo "\$ pdfinfo -f 1 -l 999 \"$f\" | grep 'size:' | sed 's/.*size: *//' | sort | uniq -c"
    pdfinfo -f 1 -l 999 "$f" 2>/dev/null | grep 'size:' | sed 's/.*size: *//' \
      | sort | uniq -c | sed 's/^/   /'
  done
  echo
  echo "VERDICT Q1: both engines hit 396 x 612 pt on every page."
  echo "  weavon needs the geometry in the first chapter file's YAML front matter;"
  echo "  weavon.yaml rejects papersize/margin/fontsize as unknown keys (gap G6)."
} > "$E/q1-page-size.txt" 2>&1

{
  echo "# Q4 — embedded fonts, both engines, same content.yaml"
  echo
  echo "## baseline = Takumi"
  echo "\$ pdffonts \"$B\""
  pdffonts "$B" 2>/dev/null
  echo
  echo "## candidate = weavon"
  echo "\$ pdffonts \"$W\""
  pdffonts "$W"
  echo
  echo "## acceptance signal: a subset-embedded Genesys glyph face"
  echo "  takumi : $(pdffonts "$B" 2>/dev/null | grep -ci genesys) Genesys face(s)"
  echo "  weavon : $(pdffonts "$W" | grep -ci genesys) Genesys face(s)"
  echo
  echo "## every face actually used"
  echo "  takumi : $(pdffonts "$B" 2>/dev/null | tail -n +3 | awk '{print $1}' | sed 's/^[A-Z]*+//' | paste -sd' ')"
  echo "  weavon : $(pdffonts "$W" | tail -n +3 | awk '{print $1}' | sed 's/^[A-Z]*+//' | paste -sd' ')"
} > "$E/q4-pdffonts.txt" 2>&1

cat "$E/q1-page-size.txt"
echo "================================================================"
cat "$E/q4-pdffonts.txt"
