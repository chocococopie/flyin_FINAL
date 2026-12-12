.PHONY: install run debug clean lint lint-strict test benchmarks

MAP ?= maps/example.map

install:
	python3 -m pip install -r requirements.txt

run:
	python3 -m src.main $(MAP)

debug:
	python3 -m pdb -m src.main $(MAP)

clean:
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	rm -rf .mypy_cache .pytest_cache .coverage

lint:
	flake8 .
	mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict:
	flake8 .
	mypy . --strict

test:
	python3 -m unittest discover -s tests -v

benchmarks:
	python3 benchmarks.py
