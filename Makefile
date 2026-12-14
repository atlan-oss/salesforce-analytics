PYTHON ?= $(shell command -v python3.11 || command -v python3)
PLUGIN := ./plugins/atlanai-salesforce

.PHONY: check build validate eval

check:
	$(PYTHON) tools/build.py --check
	$(PYTHON) tools/check.py
	$(PYTHON) -m unittest discover -s tools

build:
	$(PYTHON) tools/build.py

validate: check
	claude plugin validate . --strict
	claude plugin validate $(PLUGIN) --strict --profile directory
	claude plugin validate $(PLUGIN)/skills --strict
	claude --plugin-dir $(PLUGIN) plugin details sales-analytics-agent

eval: check
	$(PYTHON) -m tools.evaluate
