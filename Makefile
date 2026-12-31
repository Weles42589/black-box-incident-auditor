.PHONY: validate test reports clean

validate:
	python validate.py
	pytest tests/ -v

test:
	pytest tests/ -v

reports:
	python report.py
	python probability_grid.py
	python org_audit.py

all: validate reports

clean:
	rm -rf __pycache__ tests/__pycache__ adapters/__pycache__
	rm -rf .pytest_cache
	find . -name '*.pyc' -delete
