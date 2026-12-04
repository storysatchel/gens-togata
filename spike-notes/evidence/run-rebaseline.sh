#!/usr/bin/env bash
# Re-baseline: the CURRENT main pipeline (Takumi, commit 01e18c2 / v0.20.20),
# which is what replaced WeasyPrint on main while this spike was running.
# Run from the MAIN worktree (/home/user/code/gens-togata) with E pointed at the spike evidence dir.
set -u
E=spike-notes/evidence
P="dist/Gens Togata.pdf"

{
  echo "# Re-baseline on current main — base commit and pipeline"
  echo
  echo "\$ git log --oneline -1 origin/main"
  git log --oneline -1 origin/main
  echo "\$ git describe --tags origin/main"
  git describe --tags origin/main
  echo "\$ git tag --sort=-v:refname | head -3"
  git tag --sort=-v:refname | head -3
  echo
  echo "## Is WeasyPrint still the engine on main?"
  echo "\$ git grep -il weasyprint origin/main -- .   ->  (empty = no hits anywhere in the tree)"
  git grep -il weasyprint origin/main -- . || true
  echo "\$ git ls-tree --name-only origin/main | grep -E 'render\\.py|package\\.json'"
  git ls-tree --name-only origin/main | grep -E 'render\.py|package\.json' || echo "  (no render.py)"
  echo "\$ git log --oneline --all --grep=Takumi -i | tail -3"
  git log --oneline origin/main --grep=Takumi -i | tail -3
  echo
  echo "## The pipeline on main today"
  echo "\$ sed -n '1,20p' Makefile"
  sed -n '1,20p' Makefile
  echo
  echo "\$ grep -A8 '\"dependencies\"' package.json"
  grep -A8 '"dependencies"' package.json
  echo
  echo "## Build timings (warm, after bun install)"
  for i in 1 2 3; do
    rm -f "$P"
    s=$( { /usr/bin/time -f "%e" make pdf > /dev/null; } 2>&1 | tail -1 )
    echo "  make pdf run $i: ${s} s"
  done
  echo "\$ bun install --frozen-lockfile (cold cache already warm here)"
  rm -f node_modules/.installed
  { /usr/bin/time -f "  bun install: %e s" make node_modules/.installed > /dev/null; } 2>&1 | tail -1
  echo
  echo "## PDF identity"
  echo "\$ pdfinfo \"$P\""
  pdfinfo "$P"
  echo
  echo "\$ pdffonts \"$P\""
  pdffonts "$P"
  echo
  echo "\$ pdfinfo -f 1 -l 999 \"$P\" | grep 'size:' | sed 's/.*size: *//' | sort | uniq -c"
  pdfinfo -f 1 -l 999 "$P" | grep 'size:' | sed 's/.*size: *//' | sort | uniq -c
} > "$E/q6-rebaseline-current-main.txt" 2>&1

cat "$E/q6-rebaseline-current-main.txt"
