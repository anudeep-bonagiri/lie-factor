PY = .venv/bin/python

.PHONY: setup spike selfcheck test screen

setup:
	uv venv .venv && uv pip install -p .venv -r requirements.txt

spike:
	$(PY) spike/spike.py

selfcheck:
	$(PY) -m liefactor.selfcheck

test:
	$(PY) -m pytest -q tests

screen:
	$(PY) -m liefactor.screen
