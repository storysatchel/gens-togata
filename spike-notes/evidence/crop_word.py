#!/usr/bin/env python3
"""Crop a tight zoom around a given word on a given PDF page.

pdftotext -bbox reports a uniform per-line box height, so it cannot by itself
settle whether a run is real small caps; this makes the crop that can.

Usage: crop_word.py <pdf> <page> <word> <out.png> [dpi] [pad_pt]
"""
import re
import subprocess
import sys

WORD = re.compile(
    r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)</word>')


def main():
    pdf, page, target, out = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
    dpi = int(sys.argv[5]) if len(sys.argv) > 5 else 400
    pad = float(sys.argv[6]) if len(sys.argv) > 6 else 14.0

    xml = subprocess.run(["pdftotext", "-bbox", "-f", str(page), "-l", str(page), pdf, "-"],
                         capture_output=True, text=True, check=True).stdout
    hits = [(float(a), float(b), float(c), float(d), t) for a, b, c, d, t in WORD.findall(xml)
            if t.strip(".,;:()") == target]
    if not hits:
        print(f"word {target!r} not found on page {page} of {pdf}")
        return 1
    x0, y0, x1, y1, _ = hits[0]
    s = dpi / 72.0
    px, py = int(max(0, x0 - 6 * pad) * s), int(max(0, y0 - pad) * s)
    pw, ph = int((x1 - x0 + 12 * pad) * s), int((y1 - y0 + 2 * pad) * s)
    subprocess.run(["pdftoppm", "-r", str(dpi), "-png", "-f", str(page), "-l", str(page),
                    "-x", str(px), "-y", str(py), "-W", str(pw), "-H", str(ph),
                    pdf, out[:-4]], check=True)
    import glob
    import os
    produced = sorted(glob.glob(out[:-4] + "*.png"))
    if produced and produced[0] != out:
        os.replace(produced[0], out)
    print(f"{target!r} on page {page} at ({x0:.1f},{y0:.1f})-({x1:.1f},{y1:.1f}) pt -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
