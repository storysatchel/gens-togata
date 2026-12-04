#!/usr/bin/env python3
"""Locate representative pages in the baseline PDF, excluding the front matter
(cover p1, legal p2, TOC p3-4) so chapter titles don't all resolve to the TOC.
"""
import json
import re
import subprocess
from collections import defaultdict

from ruamel.yaml import YAML

PDF = "dist/Gens Togata.pdf"
NPAGES = 52
BODY_START = 5  # p1 cover, p2 legal, p3-4 TOC

yaml = YAML(typ="safe")
DOC = yaml.load(open("content.yaml"))


def norm(s):
    s = re.sub(r"\[\[(.+?)\]\]", r"\1", str(s))
    s = re.sub(r"\{\{\d+\}\}", "", s)
    s = s.replace("**", "").replace("*", "")
    return re.sub(r"[^a-z0-9]+", "", s.lower())


page_text = {}
for p in range(1, NPAGES + 1):
    page_text[p] = subprocess.run(
        ["pdftotext", "-f", str(p), "-l", str(p), PDF, "-"],
        capture_output=True, text=True, check=True).stdout
page_norm = {p: norm(t) for p, t in page_text.items()}


def find_page(needle, min_len=20, start=BODY_START):
    n = norm(needle)
    if len(n) < min_len:
        return None
    for p in range(start, NPAGES + 1):
        if n in page_norm[p]:
            return p
    return None


def longest_plain_segment(txt):
    """Longest stretch of prose with no [[token]] or {{N}} inside it.

    A dice token renders as a glyph and an endnote marker as a superscript
    digit, so any probe spanning one of them can never match the page text.
    """
    parts = re.split(r"\[\[.+?\]\]|\{\{\d+\}\}", str(txt))
    return max(parts, key=lambda s: len(norm(s))) if parts else ""


def find_page_near(txt, min_len=25, start=BODY_START):
    return find_page(longest_plain_segment(txt), min_len=min_len, start=start)


hits = defaultdict(list)
dice_words = {"boost", "setback", "advantage", "success", "triumph",
              "despair", "threat", "difficulty", "ability", "proficiency",
              "challenge", "failure"}

for ci, ch in enumerate(DOC["chapters"]):
    ch_title = str(ch["title"])
    # chapter opens on the first page that starts with its title
    for p in range(BODY_START, NPAGES + 1):
        if page_norm[p].startswith(norm(ch_title)):
            hits["h1_chapter_opening"].append((p, ch_title))
            break
    for b in ch["blocks"]:
        t = b.get("type")
        if t == "h2":
            for p in range(BODY_START, NPAGES + 1):
                if norm(b["text"]) in page_norm[p]:
                    hits["h2_banner"].append((p, f"{ch_title} -> {b['text']}"))
                    break
        elif t == "sidebar":
            probe = (b.get("body") or [""])[0]
            p = find_page(probe, min_len=30)
            if p:
                hits["sidebar"].append((p, b.get("title", "")))
        elif t == "statblock":
            probe = b.get("desc") or b.get("name", "")
            p = find_page(probe, min_len=25)
            if p:
                nf = len(b.get("fields", []))
                hits["statblock"].append(
                    (p, f"{b.get('name','')} (chars={bool(b.get('chars'))}, fields={nf})"))
        elif t == "table":
            # cells get re-flowed by pdftotext; probe the single longest cell
            cells = [str(c) for r in b["rows"] for c in r]
            probe = max(cells, key=len) if cells else ""
            p = find_page_near(probe, min_len=25)
            if p:
                hits["table_fullwidth"].append(
                    (p, f"{len(b['columns'])}col x {len(b['rows'])}row | "
                        f"{' / '.join(str(c) for c in b['columns'])[:70]}"))
        elif t == "endnotes":
            probe = b["items"][0] if b.get("items") else ""
            p = find_page(probe, min_len=30)
            if p:
                hits["endnotes_block"].append((p, f"{ch_title}: {len(b['items'])} notes"))
        elif t == "procedure":
            probe = (b.get("steps") or [""])[0]
            p = find_page(probe, min_len=25)
            if p:
                hits["procedure"].append((p, b.get("title", "")))
        elif t == "readaloud":
            p = find_page(b.get("text", ""), min_len=30)
            if p:
                hits["readaloud"].append((p, str(b.get("text", ""))[:45]))

        # cross-cutting inline features
        txt = str(b.get("text") or "")
        if re.search(r"\{\{\d+\}\}", txt):
            p = find_page_near(txt, min_len=30)
            if p:
                nmark = len(re.findall(r"\{\{\d+\}\}", txt))
                hits["endnote_markers"].append((p, f"{nmark} marker(s): {txt[:45]}"))
        toks = re.findall(r"\[\[(.+?)\]\]", txt)
        dice = [t for t in toks if all(w.lower() in dice_words for w in t.split())]
        smallcaps = [t for t in toks if t not in dice]
        if dice:
            p = find_page_near(txt, min_len=30)
            if p:
                hits["dice_glyphs"].append((p, f"{len(dice)} glyph token(s): {dice[:4]}"))
        if smallcaps:
            p = find_page_near(txt, min_len=30)
            if p:
                hits["smallcaps_tags"].append((p, f"{smallcaps[:4]}"))

out = {k: sorted(set(v)) for k, v in hits.items()}
print(json.dumps(out, indent=1))
