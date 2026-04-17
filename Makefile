VENV   := .venv
PYTHON := $(VENV)/bin/python
PIP    := $(VENV)/bin/pip

.PHONY: setup run lint clean

setup:
	python3.11 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt

run:
	$(PYTHON) -m yolo_labeler $(DATASET)

lint:
	$(VENV)/bin/ruff check yolo_labeler/

clean:
	rm -rf $(VENV)
	find . -name '__pycache__' -exec rm -rf {} +
