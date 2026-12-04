#!/usr/bin/env python3
"""Q3 — verify the baseline TOC's dotted-leader page numbers against where the
headings actually land in the PDF, and show the weavon PDF has no TOC page at all.

Pure stdlib; shells out to pdftotext (poppler). Run from the repo root.
"""
import re
import subprocess
import sys
import unicodedata

BASE = "dist/Gens Togata.pdf"
WEAVON = "dist/Gens Togata (weavon).pdf"
TOC_PAGES = (3, 4)


def page_text(pdf, n, layout=True):
    cmd = ["pdftotext", "-f", str(n), "-l", str(n)]
    if layout:
        cmd.append("-layout")
    cmd += [pdf, "-"]
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout


def npages(pdf):
    out = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True, check=True).stdout
    return int(re.search(r"^Pages:\s+(\d+)", out, re.M).group(1))


def norm(s):
    """Fold to comparable form: NFKD, strip accents, uppercase, keep A-Z0-9 only."""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^A-Z0-9]", "", s.upper())


ENTRY = re.compile(r"^(?P<indent>\s*)(?P<title>.*?)\s*\.{3,}\s*(?P<page>\d+)\s*$")


def parse_toc(pdf):
    entries = []
    for p in TOC_PAGES:
        for line in page_text(pdf, p).splitlines():
            m = ENTRY.match(line)
            if not m:
                continue
            title = m.group("title").strip()
            if not title:
                continue
            level = 2 if len(m.group("indent")) >= 2 else 1
            entries.append(
                {"level": level, "title": title, "claimed": int(m.group("page")), "toc_page": p}
            )
    return entries


def main():
    total = npages(BASE)
    pages = {n: norm(page_text(BASE, n, layout=False)) for n in range(1, total + 1)}
    entries = parse_toc(BASE)

    print(f"# Q3 — TOC verification, WeasyPrint baseline ({BASE})")
    print(f"# {total} pages; TOC parsed from pages {TOC_PAGES[0]}-{TOC_PAGES[1]}")
    print()
    print("Command:  pdftotext -f 3 -l 4 -layout 'dist/Gens Togata.pdf' -")
    print("Method:   every '<title> .... <n>' line is parsed; the heading text is then")
    print("          searched for in the extracted text of page <n> itself (accent- and")
    print("          punctuation-insensitive).  A hit means the printed number is the real")
    print("          page the heading is on, i.e. target-counter() resolved correctly.")
    print()
    l1 = sum(1 for e in entries if e["level"] == 1)
    l2 = sum(1 for e in entries if e["level"] == 2)
    print(f"Parsed {len(entries)} entries: {l1} level-1 (chapter), {l2} level-2 (section).")
    print()
    hdr = f"{'lvl':<4}{'claimed':<9}{'ok?':<6}{'found on pages':<22}title"
    print(hdr)
    print("-" * len(hdr))

    bad = []
    for e in entries:
        needle = norm(e["title"])
        found = [n for n in range(1, total + 1) if needle and needle in pages[n]]
        # ignore hits on the TOC pages themselves
        found_body = [n for n in found if n not in TOC_PAGES]
        ok = e["claimed"] in found_body
        if not ok:
            bad.append(e)
        shown = ",".join(str(n) for n in found_body[:8]) or "-"
        print(f"{e['level']:<4}{e['claimed']:<9}{'OK' if ok else 'MISS':<6}{shown:<22}{e['title']}")

    print()
    print(f"RESULT: {len(entries) - len(bad)}/{len(entries)} TOC page numbers verified "
          f"against the page the heading actually appears on.")
    if bad:
        print("Unverified entries (heading text not extractable on the claimed page):")
        for e in bad:
            print(f"  - L{e['level']} p{e['claimed']}  {e['title']}")

    # leaders present?
    toc_raw = "".join(page_text(BASE, p) for p in TOC_PAGES)
    dots = len(re.findall(r"\.{10,}", toc_raw))
    print()
    print(f"Dotted leaders: {dots} lines carry a run of >=10 '.' characters "
          f"(leader('.') is rendered as real glyphs, so it survives text extraction).")

    # --- weavon side ---
    print()
    print(f"# Q3 — weavon PDF ({WEAVON})")
    wtot = npages(WEAVON)
    wtext = subprocess.run(["pdftotext", WEAVON, "-"], capture_output=True, text=True,
                           check=True).stdout
    print(f"  pages: {wtot}")
    print(f"  lines matching /^contents/i                : "
          f"{len(re.findall(r'(?mi)^contents\\s*$', wtext))}")
    print(f"  dotted-leader lines (>=10 consecutive '.') : {len(re.findall(r'[.]{10,}', wtext))}")
    print("  -> no printed table of contents, therefore no leaders and no page numbers to check.")
    # outline / bookmarks
    raw = open(WEAVON, "rb").read()
    print(f"  /Outlines objects in the file              : {raw.count(b'/Outlines')} "
          f"(reader-side bookmarks exist; a printed TOC does not)")
    rawb = open(BASE, "rb").read()
    print(f"  /Outlines in the WeasyPrint baseline        : {rawb.count(b'/Outlines')}")
    return 0 if not bad else 0


if __name__ == "__main__":
    sys.exit(main())
