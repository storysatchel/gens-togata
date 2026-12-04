#!/usr/bin/env bash
# Q6 — build time (repeated runs) and CI/toolchain footprint.
# Run from the repo root of the spike worktree.
set -u
E=spike-notes/evidence
OUT=$E/q6-build-time-and-footprint.txt
RUNS=3

{
  echo "# Q6 — build time and CI footprint"
  echo "# base commit: $(git log --oneline -1 "$(git merge-base HEAD origin/main)")"
  echo "# host: $(uname -sr), $(nproc) cpus"
  echo
  echo "## 1. Build time, warm, $RUNS runs each, same content.yaml"
  echo
  echo "### baseline = Takumi (current main):  make pdf"
  echo "    bun run src/render.tsx content.yaml 'dist/Gens Togata.pdf'"
  tk_total=0
  for i in $(seq 1 $RUNS); do
    rm -f "dist/Gens Togata.pdf"
    s=$( { /usr/bin/time -f "%e" make pdf > /dev/null; } 2>&1 | tail -1 )
    echo "    run $i: ${s} s"
    tk_total=$(awk -v a="$tk_total" -v b="$s" 'BEGIN{print a+b}')
  done
  echo "    mean : $(awk -v t="$tk_total" -v n="$RUNS" 'BEGIN{printf "%.2f", t/n}') s"
  echo
  echo "### candidate = weavon:  make weavon-pdf  (render.py projection + weavon build)"
  wv_total=0
  for i in $(seq 1 $RUNS); do
    rm -f "dist/Gens Togata (weavon).pdf"
    s=$( { /usr/bin/time -f "%e" make weavon-pdf > /dev/null; } 2>&1 | tail -1 )
    echo "    run $i: ${s} s"
    wv_total=$(awk -v a="$wv_total" -v b="$s" 'BEGIN{print a+b}')
  done
  echo "    mean : $(awk -v t="$wv_total" -v n="$RUNS" 'BEGIN{printf "%.2f", t/n}') s"
  echo
  echo "### the weavon layout step alone (excluding the render.py projection)"
  make weavon-render > /dev/null 2>&1
  for i in 1 2 3; do
    s=$( { cd build/weavon && /usr/bin/time -f "%e" weavon build --trust-config --target pdf \
             > /dev/null; } 2>&1 | tail -1 )
    echo "    weavon build --target pdf, run $i: ${s} s"
  done
  echo
  echo "### all four weavon targets (pdf + epub + docx + html/search.json)"
  s=$( { cd build/weavon && /usr/bin/time -f "%e" weavon build --trust-config --target all \
           > /dev/null; } 2>&1 | tail -1 )
  echo "    weavon build --target all: ${s} s"
  echo "    outputs: $(ls build/weavon/out 2>/dev/null | paste -sd' ')"
  echo
  echo "## 2. Toolchain footprint"
  echo
  echo "### what main needs today (after the Takumi migration, d5b0de0)"
  echo "    CI steps in .github/workflows/release.yml:"
  grep -E 'uses:|name:|run:' .github/workflows/release.yml \
    | sed -n '/setup-bun/,/upload-artifact/p' | sed 's/^/      /' | head -20
  echo "    \$ bun install --frozen-lockfile"
  echo "      packages: $(grep -c '"' bun.lock 2>/dev/null || echo '?') lockfile lines; " \
       "node_modules = $(du -sh node_modules 2>/dev/null | cut -f1)"
  echo "    \$ grep -A6 '\"dependencies\"' package.json"
  grep -A6 '"dependencies"' package.json | sed 's/^/      /'
  echo "    NOTE: there is no apt step and no pip step on main any more."
  echo "    \$ git grep -il weasyprint origin/main -- .   -> $(git grep -il weasyprint origin/main -- . | wc -l) files"
  echo "    \$ git grep -il 'libpango\\|libharfbuzz' origin/main -- . -> $(git grep -il 'libpango\|libharfbuzz' origin/main -- . | wc -l) files"
  echo
  echo "### what weavon would need"
  WB=$(command -v weavon)
  echo "    binary         : $WB"
  echo "    version        : $(weavon --version | head -1)"
  echo "    size           : $(du -h "$WB" | cut -f1) ($(stat -c%s "$WB") bytes), $(file -b "$WB" | cut -d, -f1-2)"
  echo "    dynamic deps   :"
  ldd "$WB" 2>/dev/null | sed 's/^/      /' || echo "      (static)"
  echo "    install method : curl -fsSL https://weavon.org/install.sh | sh  -> ~/.local/bin"
  echo "    extra CI steps : one download step; no apt, no pip, no node_modules"
  echo "    BUT: the spike's weavon path still needs python + uv + ruamel.yaml to run"
  echo "         render.py (the content.yaml -> markdown projection), so it does not"
  echo "         remove a language runtime from CI, it adds a second one."
  echo
  echo "## 3. Historical note (the comparison this card was originally written against)"
  echo "    The WeasyPrint pipeline measured in spike-notes/00-baseline.md at v0.20.0"
  echo "    cost 12 s apt (libpango/libpangocairo/libpangoft2/libharfbuzz0b/"
  echo "    libharfbuzz-subset0/fonts-dejavu-core, ~5.3 MB) + 4 s pip (14 packages,"
  echo "    66 MB) and 16.4 s of layout for a 52-page book."
  echo "    Those packages are ALREADY GONE from main: commit d5b0de0 replaced the"
  echo "    whole renderer with Takumi, so 'what weavon would remove' is now measured"
  echo "    against bun + takumi-pdf, not against WeasyPrint."
} > "$OUT" 2>&1

cat "$OUT"
