#!/usr/bin/env bash
# Q1 (page size) and Q4 (font embedding) evidence capture.
# Run from the repo root of the spike worktree.
set -u
E=spike-notes/evidence
B="dist/Gens Togata.pdf"
W="dist/Gens Togata (weavon).pdf"

{
  echo "# Q1 — page size, both engines"
  echo
  echo "\$ pdfinfo \"$B\" | grep -E 'Pages|Page size|Producer|Tagged|File size'"
  pdfinfo "$B" | grep -E 'Pages|Page size|Producer|Tagged|File size'
  echo
  echo "\$ pdfinfo \"$W\" | grep -E 'Pages|Page size|Producer|Tagged|File size'"
  pdfinfo "$W" | grep -E 'Pages|Page size|Producer|Tagged|File size'
  echo
  echo "# every page measured individually (MediaBox per page), not just page 1"
  for f in "$B" "$W"; do
    echo "\$ pdfinfo -f 1 -l 999 \"$f\" | grep -c '396 x 612 pts'   # $f"
    pdfinfo -f 1 -l 999 "$f" | grep -c '396 x 612 pts'
    echo "  distinct page sizes:"
    pdfinfo -f 1 -l 999 "$f" | grep 'size:' | sed 's/.*size: *//' | sort -u | sed 's/^/    /'
  done
} > "$E/q1-page-size.txt" 2>&1

{
  echo "# Q4 — embedded fonts, both engines"
  echo
  echo "\$ pdffonts \"$B\""
  pdffonts "$B"
  echo
  echo "\$ pdffonts \"$W\""
  pdffonts "$W"
  echo
  echo "# acceptance signal: a subset-tagged +Genesys face"
  echo "\$ pdffonts \"$B\" | grep -ci genesys  ->" "$(pdffonts "$B" | grep -ci genesys)"
  echo "\$ pdffonts \"$W\" | grep -ci genesys  ->" "$(pdffonts "$W" | grep -ci genesys)"
} > "$E/q4-pdffonts.txt" 2>&1

cat "$E/q1-page-size.txt"
echo "================================================================"
cat "$E/q4-pdffonts.txt"
