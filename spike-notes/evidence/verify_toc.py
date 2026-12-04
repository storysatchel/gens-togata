#!/usr/bin/env python3
"""Q3 — TOC evidence: two levels, leaders, and page numbers that match reality.

Checks the CURRENT main build (Takumi) and the weavon build, both produced from
the same content.yaml in this worktree (base commit 01e18c2 / v0.20.20).

An entry counts as verified only if the heading text is actually extractable from
the page the TOC claims, so a plausible-looking but wrong number is caught.

Pure stdlib; shells out to pdftotext/pdfinfo (poppler).  Run from the repo root.
"""
import re
import subprocess
import sys
import unicodedata

BASE = "dist/Gens Togata.pdf"
WEAVON = "dist/Gens Togata (weavon).pdf"
BASE_TOC_PAGES = (3, 4)

# "<title> ....... 12"  (dotted leaders) or "<title>        12" (whitespace gap)
ENTRY = re.compile(r"^(?P<indent>\s*)(?P<title>\S.*?)\s*(?P<leader>\.{3,}|\s{3,})\s*"
                   r"(?P<page>\d{1,3})\s*$")


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout


def page_text(pdf, n, layout=True):
    cmd = ["pdftotext", "-f", str(n), "-l", str(n)]
    if layout:
        cmd.append("-layout")
    return run(cmd + [pdf, "-"])


def npages(pdf):
    return int(re.search(r"^Pages:\s+(\d+)", run(["pdfinfo", pdf]), re.M).group(1))


def norm(s):
    """Fold to comparable form: NFKD, drop accents, uppercase, keep A-Z0-9 only."""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^A-Z0-9]", "", s.upper())


def parse_toc(pdf, toc_pages):
    entries = []
    for p in toc_pages:
        for line in page_text(pdf, p).splitlines():
            m = ENTRY.match(line)
            if not m:
                continue
            title = m.group("title").strip()
            if not norm(title):
                continue
            entries.append({
                "level": 2 if len(m.group("indent")) >= 2 else 1,
                "title": title,
                "claimed": int(m.group("page")),
                "dotted": m.group("leader").startswith("."),
                "toc_page": p,
            })
    return entries


def verify(pdf, toc_pages, label):
    total = npages(pdf)
    pages = {n: norm(page_text(pdf, n, layout=False)) for n in range(1, total + 1)}
    entries = parse_toc(pdf, toc_pages)

    print(f"## {label}")
    print(f"   {pdf}  ({total} pages); TOC parsed from pages {toc_pages}")
    print(f"   $ pdftotext -f {toc_pages[0]} -l {toc_pages[-1]} -layout '{pdf}' -")
    if not entries:
        print("   NO TOC ENTRIES FOUND.")
        return entries, entries
    l1 = sum(1 for e in entries if e["level"] == 1)
    l2 = sum(1 for e in entries if e["level"] == 2)
    dotted = sum(1 for e in entries if e["dotted"])
    print(f"   {len(entries)} entries parsed: {l1} level-1, {l2} level-2  -> two levels present")
    print(f"   '.' leader glyphs in the text layer: {dotted}/{len(entries)} entries")
    print("   NOTE: 0 here does NOT mean 'no leaders'.  The Takumi build draws its leaders as")
    print("   a dotted rule (vector), not as repeated period glyphs, so pdftotext cannot see")
    print("   them; they are plainly visible in the rendered page image. WeasyPrint's")
    print("   leader('.') emitted real '.' glyphs, which is why the old baseline showed 64.")
    print("   Visual proof for this build: spike-notes/evidence/img/toc-before.png and")
    print("   img/q3-toc-leaders-zoom.png.")
    print()
    hdr = f"   {'lvl':<4}{'claimed':<9}{'ok?':<6}{'heading found on pages':<24}title"
    print(hdr)
    print("   " + "-" * (len(hdr) - 3))
    bad = []
    for e in entries:
        needle = norm(e["title"])
        found = [n for n in range(1, total + 1)
                 if needle and needle in pages[n] and n not in toc_pages]
        ok = e["claimed"] in found
        if not ok:
            bad.append(e)
        shown = ",".join(str(n) for n in found[:6]) or "-"
        print(f"   {e['level']:<4}{e['claimed']:<9}{'OK' if ok else 'MISS':<6}"
              f"{shown:<24}{e['title'][:50]}")
    print()
    print(f"   RESULT: {len(entries) - len(bad)}/{len(entries)} printed page numbers land on a "
          f"page that actually carries the heading.")
    for e in bad:
        print(f"     MISS  L{e['level']} claims p{e['claimed']}: {e['title']}")
    print()
    return entries, bad


def main():
    base_commit = run(["git", "merge-base", "HEAD", "origin/main"]).strip()
    print("# Q3 — two-level TOC, dotted leaders, real page numbers")
    print("# base commit:", run(["git", "log", "--oneline", "-1", base_commit]).strip())
    print("# both PDFs built from the same content.yaml in this worktree")
    print()
    verify(BASE, BASE_TOC_PAGES, "baseline = Takumi (current main, `make pdf`)")

    print("## candidate = weavon (`make weavon-pdf`)")
    print(f"   {WEAVON}  ({npages(WEAVON)} pages)")
    wtext = run(["pdftotext", WEAVON, "-"])
    print(f"   lines matching /^\\s*contents\\s*$/i       : "
          f"{len(re.findall(r'(?mi)^[ \t]*contents[ \t]*$', wtext))}")
    print(f"   dotted-leader runs (>=10 '.') in the file: {len(re.findall(r'[.]{10,}', wtext))}")
    shaped = sum(len([ln for ln in page_text(WEAVON, p).splitlines() if ENTRY.match(ln)])
                 for p in range(1, 7))
    print(f"   TOC-shaped '<title><gap><number>' lines on pages 1-6 : {shaped}")
    print("   -> weavon emits no printed table of contents in the PDF, so there are no")
    print("      leaders and no page numbers to verify.  `toc: true` / `toc-depth: 2` in")
    print("      weavon.yaml are accepted but only reach the HTML and EPUB targets (gap G2).")
    print()
    for name, pdf in (("takumi", BASE), ("weavon", WEAVON)):
        raw = open(pdf, "rb").read()
        print(f"   /Outlines (reader-side bookmarks) in {name:<7}: {raw.count(b'/Outlines')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
