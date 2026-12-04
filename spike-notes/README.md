# spike-notes — THROWAWAY SPIKE. DO NOT MERGE.

Everything in this directory, and every commit on the branch that carries it, is a
**throwaway investigation**. It is not a feature branch, it is not staged work, and no
part of it is intended for `main`.

* **Branch:** `spike/weavon-pdf` (pushed as `spike/weavon-pdf-v0.20.20`)
* **Base:** `01e18c2`, tag **v0.20.20**
* **Worktree:** `/home/user/code/gens-togata.weavon-pdf`
* **Question:** could [weavon](https://github.com/weavon/weavon) replace the PDF engine?
* **Answer:** **no.** Read [`VERDICT.md`](VERDICT.md).

`main`, tags and releases were not modified by any card in this spike.

## Why this must not be merged

`render.py` was **deleted from main** by `d5b0de0` ("Migrate PDF renderer to Takumi"). It
exists on this branch only, restored during the rebase as the `content.yaml → weavon
markdown` projection that the measurements needed. It is **not** a second shipping
renderer. The `weavon-*` targets in this branch's `Makefile` are measurement scaffolding
in the same way. Merging any of it would resurrect a dead renderer alongside the live one.

The right disposition is to keep the branch around as evidence for as long as the verdict
is of interest, then delete it. Nothing here needs to land.

## Reading order

| File | What it is |
|---|---|
| [`VERDICT.md`](VERDICT.md) | **Start here.** The verdict, Q1–Q6 answers, all twelve gaps, CI comparison, recommendation. |
| [`00-baseline.md`](00-baseline.md) | The WeasyPrint pipeline at **v0.20.0**. Historical — WeasyPrint is no longer on main, and the 52-page figure is dead (current main is 113). |
| [`01-setup.md`](01-setup.md) | Installing weavon 0.2.0 (prebuilt x86-64 binary; no source build, so no cargo cache was created). |
| [`02-weavon-capabilities.md`](02-weavon-capabilities.md) | Capability matrix from the docs and CLI probes. Where the no-CSS/no-columns blocker was first established. |
| [`03-prototype-gaps.md`](03-prototype-gaps.md) | What the prototype actually built, and gaps G1–G9. Page numbers in this file are from the pre-rebase v0.20.0 tree. |
| [`04-evidence.md`](04-evidence.md) | Measurements on the rebased tree against **Takumi**, plus gaps G10–G12. |
| [`evidence/`](evidence/) | Command+output captures, re-runnable scripts, 28 page images (8 before/after pairs). |
| [`baseline/`](baseline/), [`weavon/`](weavon/) | Page images from the two earlier cards. |

## Caveat on stale numbers

`00-baseline.md` and `03-prototype-gaps.md` were written before the rebase onto v0.20.20,
when main still shipped WeasyPrint and the book was 52 pages. Their *mechanisms* still
hold and their repros still reproduce; their *numbers* are superseded by `04-evidence.md`
and `VERDICT.md`. Where the two disagree, the later file wins.
