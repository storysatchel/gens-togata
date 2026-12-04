.PHONY: all pdf folio styleguide audio excerpt typecheck clean \
        weavon-render weavon-pdf weavon-all

all: pdf styleguide

DEPS := node_modules/.installed

$(DEPS): package.json bun.lock
	bun install --frozen-lockfile
	@touch $@

pdf: $(DEPS)
	bun run src/render.tsx content.yaml "dist/Gens Togata.pdf"

folio: pdf
	uvx pdfimpose==2.10.0 hardcover --signature 2x1 --group 4 --output "dist/Gens Togata - Folio.pdf" "dist/Gens Togata.pdf"

styleguide: $(DEPS)
	bun run src/render.tsx styleguide.yaml "dist/Gens Togata - Style Guide.pdf"

excerpt: $(DEPS)
	bun run src/excerpt.tsx

audio: $(DEPS)
	bun run src/render.tsx --audio-only
	@echo "Narration -> audio/part_*.txt and audio/transcript.txt"

typecheck: $(DEPS)
	bun run typecheck

# ---- weavon spike (branch spike/weavon-pdf) -------------------------------
# content.yaml -> weavon book project -> weavon's embedded PDF engine.
# This is NOT a replacement for `make pdf`: the embedded engine reads no CSS,
# so the output is single-column with no dotted-leader TOC and no dice glyphs.
# See spike-notes/03-prototype-gaps.md and spike-notes/04-evidence.md.
#
# NOTE after the rebase onto v0.20.20: main migrated the shipping renderer from
# WeasyPrint (render.py + styles.css) to Takumi (src/render.tsx) in d5b0de0, and
# deleted render.py. render.py survives on THIS SPIKE BRANCH ONLY, purely as the
# content.yaml -> weavon-markdown projection the spike measures; it is not a
# second shipping renderer and must not be merged to main.

weavon-render:
	uv run --quiet --with ruamel.yaml python render.py --target weavon

weavon-pdf: weavon-render
	cd build/weavon && weavon build --trust-config --target pdf
	mkdir -p dist
	cp build/weavon/out/book.pdf "dist/Gens Togata (weavon).pdf"
	@echo "PDF -> dist/Gens Togata (weavon).pdf"

# The multi-target edition, where weavon's TOC and CSS actually do apply.
weavon-all: weavon-render
	cd build/weavon && weavon build --trust-config --target all
	mkdir -p dist
	cp build/weavon/out/book.pdf  "dist/Gens Togata (weavon).pdf"
	cp build/weavon/out/book.epub "dist/Gens Togata (weavon).epub"
	cp build/weavon/out/book.docx "dist/Gens Togata (weavon).docx"
	@echo "weavon targets -> dist/Gens Togata (weavon).{pdf,epub,docx} + build/weavon/out/"

clean:
	rm -rf build dist audio __pycache__ tools/__pycache__
