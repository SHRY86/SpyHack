PORT ?= 5174
PYTHON ?= $(shell command -v python3.12 || uv python find 3.12 2>/dev/null || echo python3.12)
PY = .venv/bin/python
.PHONY: setup dev run test
setup:
	$(PYTHON) -m venv .venv
	$(PY) -m pip install -r requirements.txt
	$(PY) scripts/models.py
	mkdir -p recordings data/cache
	cp -n docs/manifest.example.json recordings/ || test -f recordings/manifest.example.json
dev: setup
	$(PY) -m pip install -r requirements-dev.txt
	.venv/bin/playwright install chromium
run:
	$(PY) -m uvicorn app.main:app --host 127.0.0.1 --port $(PORT) --no-access-log --ws-max-size 65536
test:
	.venv/bin/ruff check app tests scripts
	$(PY) -m pytest -q

.PHONY: evaluate e2e
evaluate:
	$(PY) -m scripts.evaluate $(ARGS)
e2e:
	$(PY) -m scripts.browser
