#!/usr/bin/env python3
"""Q5 — mechanical page map of both PDFs from content.yaml, and the diff.

Generalises spike-notes/baseline/find_pages.py to run against any of the two
builds, so every display construct can be located in the WeasyPrint baseline and
in the weavon PDF and the page assignments compared without eyeballing.

Usage (from the repo root):
    uv run --quiet --with ruamel.yaml python spike-notes/evidence/map_pages.py
Writes spike-notes/evidence/q5-page-map-diff.json and prints a text report.
"""
import json
import re
import subprocess
from collections import defaultdict

from ruamel.yaml import YAML

BUILDS = {
    # current main's shipping pipeline after the Takumi migration (d5b0de0)
    "takumi": {"pdf": "dist/Gens Togata.pdf", "body_start": 5},   # p1 cover, p2 legal, p3-4 TOC
    "weavon": {"pdf": "dist/Gens Togata (weavon).pdf", "body_start": 1},  # no TOC, inline cover
}
PRIMARY = "takumi"
OUT_JSON = "spike-notes/evidence/q5-page-map-diff.json"

yaml = YAML(typ="safe")
DOC = yaml.load(open("content.yaml"))

DICE_WORDS = {"boost", "setback", "advantage", "success", "triumph", "despair",
              "threat", "difficulty", "ability", "proficiency", "challenge", "failure"}


def norm(s):
    s = re.sub(r"\[\[(.+?)\]\]", r"\1", str(s))
    s = re.sub(r"\{\{\d+\}\}", "", s)
    s = s.replace("**", "").replace("*", "")
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def npages(pdf):
    out = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True, check=True).stdout
    return int(re.search(r"^Pages:\s+(\d+)", out, re.M).group(1))


def longest_plain_segment(txt):
    parts = re.split(r"\[\[.+?\]\]|\{\{\d+\}\}", str(txt))
    return max(parts, key=lambda s: len(norm(s))) if parts else ""


class Build:
    def __init__(self, name, pdf, body_start):
        self.name, self.pdf, self.body_start = name, pdf, body_start
        self.n = npages(pdf)
        self.page_norm = {}
        for p in range(1, self.n + 1):
            t = subprocess.run(["pdftotext", "-f", str(p), "-l", str(p), pdf, "-"],
                               capture_output=True, text=True, check=True).stdout
            self.page_norm[p] = norm(t)

    def find(self, needle, min_len=20):
        n = norm(needle)
        if len(n) < min_len:
            return None
        for p in range(self.body_start, self.n + 1):
            if n in self.page_norm[p]:
                return p
        return None

    def find_near(self, txt, min_len=25):
        return self.find(longest_plain_segment(txt), min_len=min_len)

    # weavon stamps a running head ("Gens Togata" + folio) at the top of every
    # page, so "starts the page" means "starts right after that head".
    HEAD_RE = re.compile(r"^genstogata\d+")

    def _body_head(self, p):
        t = self.page_norm[p]
        return self.HEAD_RE.sub("", t)

    def chapter_opening(self, title, probe=""):
        """(page the chapter opens on, True if the heading starts that page).

        Chapter titles also occur in running prose (the Introduction names every
        chapter), so a bare text search is not enough: prefer a page whose body
        *begins* with the title, and otherwise fall back to the page carrying the
        chapter's first prose block.
        """
        t = norm(title)
        for p in range(self.body_start, self.n + 1):
            if t and self._body_head(p).startswith(t):
                return p, True
        p = self.find(longest_plain_segment(probe), min_len=25)
        return p, False


def collect(b: Build):
    hits = defaultdict(list)
    for ch in DOC["chapters"]:
        ch_title = str(ch["title"])
        first_prose = next((str(b2.get("text") or "") for b2 in ch["blocks"]
                            if b2.get("type") == "p" and len(str(b2.get("text") or "")) > 60), "")
        p, at_top = b.chapter_opening(ch_title, first_prose)
        if p:
            hits["h1_chapter_opening"].append([p, ch_title])
            hits["_chapter_starts_page" if at_top else "_chapter_mid_page"].append([p, ch_title])
        for blk in ch["blocks"]:
            t = blk.get("type")
            if t == "h2":
                p = b.find(blk["text"], min_len=8)
                if p:
                    hits["h2_banner"].append([p, f"{ch_title} -> {blk['text']}"])
            elif t == "sidebar":
                p = b.find((blk.get("body") or [""])[0], min_len=30)
                if p:
                    hits["sidebar"].append([p, blk.get("title", "")])
            elif t == "statblock":
                p = b.find(blk.get("desc") or blk.get("name", ""), min_len=25)
                if p:
                    hits["statblock"].append([p, blk.get("name", "")])
            elif t == "table":
                cells = [str(c) for r in blk["rows"] for c in r]
                probe = max(cells, key=len) if cells else ""
                p = b.find_near(probe, min_len=25)
                if p:
                    hits["table_fullwidth"].append(
                        [p, f"{len(blk['columns'])}col x {len(blk['rows'])}row | "
                            f"{' / '.join(str(c) for c in blk['columns'])[:60]}"])
            elif t == "endnotes":
                p = b.find(blk["items"][0] if blk.get("items") else "", min_len=30)
                if p:
                    hits["endnotes_block"].append([p, f"{ch_title}: {len(blk['items'])} notes"])
            elif t == "procedure":
                p = b.find((blk.get("steps") or [""])[0], min_len=25)
                if p:
                    hits["procedure"].append([p, blk.get("title", "")])
            elif t == "readaloud":
                p = b.find(blk.get("text", ""), min_len=30)
                if p:
                    hits["readaloud"].append([p, str(blk.get("text", ""))[:45]])

            txt = str(blk.get("text") or "")
            if re.search(r"\{\{\d+\}\}", txt):
                p = b.find_near(txt, min_len=30)
                if p:
                    nmark = len(re.findall(r"\{\{\d+\}\}", txt))
                    hits["endnote_markers"].append([p, f"{nmark} marker(s): {txt[:40]}"])
            toks = re.findall(r"\[\[(.+?)\]\]", txt)
            dice = [x for x in toks if all(w.lower() in DICE_WORDS for w in x.split())]
            smallcaps = [x for x in toks if x not in dice]
            if dice:
                p = b.find_near(txt, min_len=30)
                if p:
                    hits["dice_glyphs"].append([p, f"{len(dice)} token(s): {dice[:4]}"])
            if smallcaps:
                p = b.find_near(txt, min_len=30)
                if p:
                    hits["smallcaps_tags"].append([p, f"{smallcaps[:4]}"])
    return {k: sorted({tuple(x) for x in v}) for k, v in hits.items()}


def main():
    builds, maps = {}, {}
    for name, cfg in BUILDS.items():
        b = Build(name, cfg["pdf"], cfg["body_start"])
        builds[name] = b
        maps[name] = collect(b)

    keys = sorted(k for k in set(maps[PRIMARY]) | set(maps["weavon"])
                  if not k.startswith("_"))
    print("# Q5 — construct -> page map, both builds")
    print("# built by matching content.yaml prose probes against per-page pdftotext output")
    print()
    for name, b in builds.items():
        print(f"  {name:<12} {b.pdf}  ({b.n} pages, body starts p{b.body_start})")
    print()
    print(f"{'construct':<22}{'takumi':<14}{'weavon':<12}{'located / total blocks'}")
    print("-" * 72)
    for k in keys:
        a, c = maps[PRIMARY].get(k, []), maps["weavon"].get(k, [])
        pa = sorted({x[0] for x in a})
        pc = sorted({x[0] for x in c})
        fa = f"{len(a)} on {len(pa)}pp"
        fc = f"{len(c)} on {len(pc)}pp"
        print(f"{k:<22}{fa:<14}{fc:<12}"
              f"first: p{pa[0] if pa else '-'} vs p{pc[0] if pc else '-'}")
    print()

    print()
    print("# Chapter page breaks  (.chapter { page-break-before: always })")
    for name in BUILDS:
        tops = maps[name].get("_chapter_starts_page", [])
        mids = maps[name].get("_chapter_mid_page", [])
        print(f"  {name:<12} {len(tops)}/{len(tops) + len(mids)} of the chapter headings "
              f"start their own page")
        for p, t in mids:
            print(f"      mid-page: p{p}  {t}")
    print()

    # correspondence of named items present in both
    print("# Same item, where it lands in each build (first 12 per construct)")
    corr = {}
    for k in keys:
        da = {x[1]: x[0] for x in maps[PRIMARY].get(k, [])}
        dc = {x[1]: x[0] for x in maps["weavon"].get(k, [])}
        both = [lab for lab in da if lab in dc]
        corr[k] = [{"item": lab, "takumi_page": da[lab], "weavon_page": dc[lab]}
                   for lab in both]
        if not both:
            continue
        print(f"\n## {k}  ({len(both)} items matched in both)")
        for lab in both[:12]:
            print(f"   tk p{da[lab]:<4} weavon p{dc[lab]:<4}  {lab[:66]}")
        if len(both) > 12:
            print(f"   … {len(both) - 12} more (see {OUT_JSON})")

    with open(OUT_JSON, "w") as fh:
        json.dump({"builds": {n: {"pdf": b.pdf, "pages": b.n} for n, b in builds.items()},
                   "map": {n: {k: [list(x) for x in v] for k, v in m.items()}
                           for n, m in maps.items()},
                   "correspondence": corr}, fh, indent=1)
    print(f"\nwrote {OUT_JSON}")


if __name__ == "__main__":
    main()
