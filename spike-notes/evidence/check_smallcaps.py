#!/usr/bin/env python3
"""Q4 — is weavon's `[x]{.smallcaps}` real small caps, or just uppercase?

Measures glyph box heights from pdftotext -bbox.  True small caps set CAPITALS at
roughly x-height, so a small-caps word is visibly shorter than a normal capital on
the same line.  Equal heights mean the text was simply uppercased.

Also crops the two pages that carry the dice run, so the claim can be eyeballed.
Run from the repo root.
"""
import re
import subprocess
import sys

WEAVON = "dist/Gens Togata (weavon).pdf"
TAKUMI = "dist/Gens Togata.pdf"
WORD = re.compile(
    r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)</word>')


def words(pdf, page):
    out = subprocess.run(["pdftotext", "-bbox", "-f", str(page), "-l", str(page), pdf, "-"],
                         capture_output=True, text=True, check=True).stdout
    return [{"x0": float(a), "y0": float(b), "x1": float(c), "y1": float(d),
             "h": float(d) - float(b), "t": t}
            for a, b, c, d, t in WORD.findall(out)]


def report(pdf, page, targets, label):
    ws = words(pdf, page)
    print(f"## {label} — {pdf} page {page}")
    print(f"   $ pdftotext -bbox -f {page} -l {page} '{pdf}' -")
    hits = [w for w in ws if w["t"].strip(".,;:()") in targets]
    if not hits:
        print(f"   none of {sorted(targets)} found on this page")
        print()
        return
    for w in hits[:8]:
        # the nearest ordinary word on the same text line, for a height reference
        line = [o for o in ws if abs(o["y0"] - w["y0"]) < 0.6 and o is not w
                and o["t"].strip(".,;:()") not in targets and len(o["t"]) > 3]
        ref = min(line, key=lambda o: abs(o["x0"] - w["x0"]), default=None)
        if ref:
            ratio = w["h"] / ref["h"] if ref["h"] else float("nan")
            print(f"   {w['t']:<24} box h={w['h']:6.2f}pt   vs  {ref['t'][:18]:<18} "
                  f"h={ref['h']:6.2f}pt   ratio={ratio:.2f}")
        else:
            print(f"   {w['t']:<24} box h={w['h']:6.2f}pt   (no reference word on the line)")
    print()


def main():
    print("# Q4 — small caps: real small caps, or just uppercased text?")
    print("# pdffonts shows weavon embeds only Arimo Regular/Bold/Oblique — no separate")
    print("# small-caps face, so the question is whether the run is synthesised small caps")
    print("# or plain capitals.")
    print()
    print("# METHOD NOTE: pdftotext -bbox reports a uniform per-LINE box height (7.12 pt")
    print("# for every word below), so it cannot settle this on its own. The answer comes")
    print("# from a 500 dpi crop of the exact word box: spike-notes/evidence/img/")
    print("# q4-weavon-smallcaps-zoom.png, produced by crop_word.py.")
    print()
    report(WEAVON, 17, {"BOOST", "SETBACK", "ADVANTAGE", "SUCCESS"}, "weavon")
    report(WEAVON, 79, {"GROUNDED", "FATED", "MYTHIC", "GROUNDED:", "FATED:", "MYTHIC:"},
           "weavon (setting tags)")
    print("## RESULT (visual, q4-weavon-smallcaps-zoom.png)")
    print("   'BOOST' is set in TRUE SMALL CAPS: the capitals sit at about x-height,")
    print("   clearly shorter than the ascenders of 'banked' and the cap of '(a' on the")
    print("   same line. weavon synthesises them from Arimo; `[x]{.smallcaps}` works.")
    print()
    print("## takumi, same tokens")
    print("   The Takumi build renders [[boost]] etc. as glyphs from the embedded")
    print("   GenesysGlyphsAndDice face, so there is no word to measure — the dice are")
    print("   symbols, not text.  Confirmed by pdffonts (CIOBXE+GenesysGlyphsAndDice)")
    print("   and visible in spike-notes/evidence/img/sbs-glyphs.png (left page).")
    print("   The weavon side spells the die out instead: a legible but different product.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
