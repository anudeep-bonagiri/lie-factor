# make setup, then make numbers paper check. Source data goes to .raw/ and is never committed.
PY = .venv/bin/python
TEX = $(or $(shell command -v lualatex),$(HOME)/Library/TinyTeX/bin/universal-darwin/lualatex)

.PHONY: setup data text numbers paper slides test check
setup:
	uv venv .venv && uv pip install -p .venv -r requirements.txt
data:
	$(PY) analysis/ledger.py first && $(PY) analysis/ledger.py second
text: data  # what the GPU part of the text test reads, needs gh
	$(PY) analysis/text.py
numbers: data
	$(PY) analysis/run.py first && $(PY) analysis/run.py second && $(PY) analysis/after.py
paper:
	$(PY) paper/commits.py && $(PY) paper/fill.py && $(PY) paper/figures.py && $(PY) paper/picture.py
	cd paper && $(TEX) -interaction=nonstopmode -halt-on-error main.tex >/dev/null && $(TEX) -interaction=nonstopmode -halt-on-error main.tex >/dev/null && $(TEX) -interaction=nonstopmode -halt-on-error main.tex | grep -E 'Warning|Overfull|Output' || true
	cp paper/main.pdf gallery/sure-of-itself.pdf
slides:
	$(PY) paper/slides_pdf.py
test:
	$(PY) -m pytest -q tests
check: test
	node checks/recount.mjs first && node checks/recount.mjs second
	$(PY) checks/paper.py
	node checks/page.mjs
