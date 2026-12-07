PYTHON ?= python3

.PHONY: dev test test-worker lint build

dev:
	@echo "shopcart dev server (stub)"

test:
	$(PYTHON) -m pytest -q

test-worker:
	$(PYTHON) -m pytest -q tests/worker

lint:
	@echo "ruff check . (stub: ruff is not installed in the sandbox)"
	@$(PYTHON) -c "import compileall,sys; sys.exit(0 if compileall.compile_dir('src', quiet=1) else 1)"

build:
	@echo "container build (stub)"
