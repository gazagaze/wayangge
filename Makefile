.PHONY: install dev test lint fmt verify repair docker eval promote test-venv
install: ; pip install -e .
dev: ; pip install -e ".[dev,server]"
test: ; pytest -q
lint: ; ruff check darkcode
fmt: ; ruff format darkcode
verify: ; python3 scripts/verify.py
repair: ; python3 scripts/scaffold-missing.py && python3 scripts/verify.py
docker: ; docker build -t darkcode .

eval: ; .venv/bin/python scripts/eval.py -n 200 --seed 0
promote: ; .venv/bin/python scripts/promote.py
test-venv: ; .venv/bin/python -m pytest tests/ -q
