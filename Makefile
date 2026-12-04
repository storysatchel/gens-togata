.PHONY: all render pdf styleguide audio clean weavon-render weavon-pdf weavon-all

all: pdf styleguide

render:
	uv run --quiet --with ruamel.yaml python render.py

pdf: render
	mkdir -p dist
	weasyprint build/book.html "dist/Gens Togata.pdf"
	@echo "PDF -> dist/Gens Togata.pdf"

styleguide:
	mkdir -p dist build
	uv run --quiet --with ruamel.yaml python render.py styleguide.yaml build/styleguide.html
	weasyprint build/styleguide.html "dist/Gens Togata - Style Guide.pdf"
	@echo "PDF -> dist/Gens Togata - Style Guide.pdf"

audio: render
	@echo "Narration -> audio/part_*.txt and audio/transcript.txt"

# ---- weavon spike (branch spike/weavon-pdf) -------------------------------
# content.yaml -> weavon book project -> weavon's embedded PDF engine.
# This is NOT a replacement for `make pdf`: the embedded engine reads no CSS,
# so the output is single-column with no dotted-leader TOC and no dice glyphs.
# See spike-notes/03-prototype-gaps.md.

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
