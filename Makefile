.PHONY: install dev test lint fmt verify repair docker
install: ; pip install -e .
dev: ; pip install -e ".[dev,server]"
test: ; pytest -q
lint: ; ruff check darkcode
fmt: ; ruff format darkcode
verify: ; python scripts/verify.py
repair: ; python scripts/scaffold-missing.py && python scripts/verify.py
docker: ; docker build -t darkcode .
