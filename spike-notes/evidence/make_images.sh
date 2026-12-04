#!/usr/bin/env bash
# Q2/Q4/Q5 — before/after page images.
#
# before = Takumi (current main, `make pdf`), after = weavon (`make weavon-pdf`),
# both from the same content.yaml at base commit 01e18c2 / v0.20.20.
# Page pairs come from spike-notes/evidence/q5-page-map.txt, which locates the
# same content.yaml block in both PDFs, so each pair shows the SAME content.
set -eu
E=spike-notes/evidence
IMG=$E/img
mkdir -p "$IMG"
B="dist/Gens Togata.pdf"
W="dist/Gens Togata (weavon).pdf"
DPI=150

# label  takumi_page  weavon_page  what it is evidence of
PAIRS="
cover|1|1|Q4 cover: full-bleed cover page vs an inline title block on page 1 with a running head
toc|3|0|Q3 TOC: two-level contents with real page numbers vs no contents page at all
body-twocol|11|4|Q2 body: two-column justified prose + superscript endnote markers vs single column
endnotes|13|6|Q4 endnote apparatus: the numbered NOTES block at the chapter end
sidebar|9|3|Q4 sidebar: tinted/ruled box vs a bare heading in the text flow
statblock|15|8|Q4 statblock: bordered card + reverse-video characteristics vs unframed text
table-9col|30|27|Q2 full-width 9-column weapons table breaking out of the column flow
glyphs|21|17|Q4 dice glyph run: coloured Genesys glyphs vs spelled-out small-caps names
"

echo "# Q2/Q4/Q5 — before/after page images at ${DPI} dpi" > "$E/q5-images.txt"
echo "# before = takumi (current main)   after = weavon" >> "$E/q5-images.txt"
echo >> "$E/q5-images.txt"

echo "$PAIRS" | while IFS='|' read -r name bp wp what; do
  [ -z "${name:-}" ] && continue
  pdftoppm -r $DPI -png -f "$bp" -l "$bp" "$B" "$IMG/${name}-before" 
  bfile=$(ls "$IMG/${name}-before"*.png | head -1)
  mv "$bfile" "$IMG/${name}-before.png"

  if [ "$wp" = "0" ]; then
    # no weavon equivalent exists — say so in the image rather than fake a page
    geom=$(identify -format '%wx%h' "$IMG/${name}-before.png")
    convert -size "$geom" xc:white -gravity center -pointsize 34 -fill '#8a1a1a' \
      -annotate 0 "weavon:\nNO EQUIVALENT PAGE\n\nthe PDF target emits no\ntable of contents\n(gap G2)" \
      "$IMG/${name}-after.png"
    wlabel="weavon: none"
  else
    pdftoppm -r $DPI -png -f "$wp" -l "$wp" "$W" "$IMG/${name}-after"
    wfile=$(ls "$IMG/${name}-after"*.png | head -1)
    mv "$wfile" "$IMG/${name}-after.png"
    wlabel="weavon p${wp}"
  fi

  montage -label "takumi p${bp}  (current main)" "$IMG/${name}-before.png" \
          -label "$wlabel" "$IMG/${name}-after.png" \
          -tile 2x1 -geometry +12+12 -background '#dddddd' -pointsize 22 \
          "$IMG/sbs-${name}.png"

  printf '%-14s takumi p%-4s weavon p%-5s %s\n' "$name" "$bp" "${wp/0/-}" "$what" \
    >> "$E/q5-images.txt"
  echo "  side-by-side: $IMG/sbs-${name}.png" >> "$E/q5-images.txt"
done

echo >> "$E/q5-images.txt"
echo "Commands used:" >> "$E/q5-images.txt"
echo "  pdftoppm -r $DPI -png -f N -l N '<pdf>' <out>" >> "$E/q5-images.txt"
echo "  montage -label ... -tile 2x1 -geometry +12+12 before.png after.png sbs-<name>.png" \
  >> "$E/q5-images.txt"
cat "$E/q5-images.txt"
ls -la "$IMG" | head -40
