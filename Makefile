PYTHON := python3
VENV := flyinenv
VENV_PYTHON := $(VENV)/bin/python3

MAIN := src/main.py
ARGS ?=
REQUIREMENTS := requirements.txt
MYPY_FLAGS := --warn-return-any \
			  --warn-unused-ignores \
			  --ignore-missing-imports \
			  --disallow-untyped-defs \
			  --check-untyped-defs

install:
	test -d $(VENV) || $(PYTHON) -m venv $(VENV)
	$(VENV_PYTHON) -m pip install --upgrade pip
	$(VENV_PYTHON) -m pip install -r $(REQUIREMENTS)

run: 
	$(VENV_PYTHON) $(MAIN) $(ARGS)

debug:
	$(VENV_PYTHON) -m pdb $(MAIN) $(ARGS)

clean: clean-venv
	find . -type d -name "__pycache__" -prune -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -prune -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -prune -exec rm -rf {} +
	find . -type f \( -name "*.pyc" -o -name "*.pyo" \) -delete

clean-venv:
	test -n "$(VENV)" && test "$(VENV)" != "/" && rm -rf "$(VENV)"

lint:
	$(VENV_PYTHON) -m flake8 src
	$(VENV_PYTHON) -m mypy src $(MYPY_FLAGS)

lint-strict:
	$(VENV_PYTHON) -m flake8 src
	$(VENV_PYTHON) -m mypy src --strict


.PHONY: install run debug lint lint-strict clean clean-venv