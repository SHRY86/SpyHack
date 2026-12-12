PYTHON ?= python3.12
PY = .venv/bin/python
.PHONY: setup dev run test
setup:
	$(PYTHON) -m venv .venv
	$(PY) -m pip install -r requirements.txt
	$(PY) scripts/models.py
dev: setup
	$(PY) -m pip install -r requirements-dev.txt
	.venv/bin/playwright install chromium
run:
	$(PY) -m uvicorn app.main:app --host 127.0.0.1 --port 8765 --no-access-log --ws-max-size 65536
test:
	.venv/bin/ruff check app tests scripts
	$(PY) -m pytest -q
