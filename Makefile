
# Config (override via environment or `make VAR=value target`) 
POETRY        ?= poetry
PYTHON        ?= python
HOST          ?= 0.0.0.0
PORT          ?= 5000
FLASK_ENV     ?= development
FLASK_APP     ?= app:create_app  
FRONTEND_DIR=frontend
# (prod)
WORKERS       ?= 2
THREADS       ?= 4
TIMEOUT       ?= 120
UPLOAD_DIR    ?= uploads
ENV_FILE      ?= .env

# Colors for menu
Y  := \033[33m
G  := \033[32m
R  := \033[31m
B  := \033[34m
E  := \033[0m


.PHONY: help install install-ai env dev run prod gunicorn test lint format check export-requirements clean clean-venv clean-pyc clean-build init curl-upload

help:
	@echo "$(B)Run any of these make commands$(E)"
	@echo "  $(G)install$(E)              Install dependencies with Poetry"
	@echo "  $(G)install-ai$(E)           Install deps including [tool.poetry.extras.ai]"
	@echo "  $(G)env$(E)                  Create $(ENV_FILE) (if missing) and ensure $(UPLOAD_DIR)/ exists"
	@echo "  $(G)dev$(E)                  Run Flask in development mode (reloader)"
	@echo "  $(G)run$(E)                  Alias for 'dev'"
	@echo "  $(G)prod$(E)                 Run with Gunicorn (production)"
	@echo "  $(Y)test$(E)                 Run pytest"
	@echo "  $(Y)lint$(E)                 Run flake8"
	@echo "  $(Y)format$(E)               Run black (in-place)"
	@echo "  $(Y)check$(E)                Black check + flake8 + pytest"
	@echo "  $(G)export-requirements$(E)  Export requirements.txt (no hashes)"
	@echo "  $(R)clean$(E)                Remove caches, build artifacts"
	@echo "  $(R)clean-venv$(E)           Remove Poetry venv"
	@echo "  $(R)clean-pyc$(E)            Remove __pycache__/*.pyc"
	@echo "  $(R)clean-build$(E)          Remove dist/build wheels"

# ---- Setup ----

install:
	@echo "$(Y)Installing dependencies...$(E)"
	$(POETRY) install

install-ai:
	@echo "$(Y)Installing dependencies with 'ai' extra...$(E)"
	$(POETRY) install --with ai

env:
	@echo "$(Y)Bootstrapping environment...$(E)"
	@[ -d "$(UPLOAD_DIR)" ] || (echo "  - creating $(UPLOAD_DIR)/"; mkdir -p "$(UPLOAD_DIR)")
	@if [ ! -f "$(ENV_FILE)" ]; then \
		echo "  - creating $(ENV_FILE)"; \
		echo "FLASK_APP=$(FLASK_APP)"         >  $(ENV_FILE); \
		echo "FLASK_ENV=$(FLASK_ENV)"         >> $(ENV_FILE); \
		echo "HOST=$(HOST)"                   >> $(ENV_FILE); \
		echo "PORT=$(PORT)"                   >> $(ENV_FILE); \
		echo "UPLOAD_DIR=$(UPLOAD_DIR)"       >> $(ENV_FILE); \
		echo "MAX_CONTENT_LENGTH=10485760"    >> $(ENV_FILE); \
	else \
		echo "  - $(ENV_FILE) already exists"; \
	fi


dev: env
	@echo "Using FLASK_APP=$(FLASK_APP)"
	@$(POETRY) run flask --app $(FLASK_APP) run --debug -h $(HOST) -p $(PORT)

run: dev

prod: env
	@echo "$(G)Starting Gunicorn (prod) on http://$(HOST):$(PORT)$(E)"
	@$(POETRY) run gunicorn -w $(WORKERS) --threads $(THREADS) --timeout $(TIMEOUT) \
		-b $(HOST):$(PORT) $(FLASK_APP)

gunicorn: prod


test:
	$(POETRY) run pytest -q

lint:
	$(POETRY) run flake8 .

format:
	$(POETRY) run black .

check:
	@echo "$(Y)black --check ...$(E)"; $(POETRY) run black --check .
	@echo "$(Y)flake8 ...$(E)";        $(POETRY) run flake8 .
	@echo "$(Y)pytest ...$(E)";        $(POETRY) run pytest -q


export-requirements:
	@echo "$(Y)Exporting requirements.txt (no hashes)...$(E)"
	$(POETRY) export -f requirements.txt -o requirements.txt --without-hashes


clean: clean-pyc clean-build
	@echo "$(R)Done cleaning.$(E)"

clean-venv:
	@echo "$(R)Removing Poetry venv$(E)"
	-$(POETRY) env remove --all 2>/dev/null || true

clean-pyc:
	@echo "$(R)Removing __pycache__ and *.pyc$(E)"
	@find . -type d -name "__pycache__" -prune -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.py[co]" -delete 2>/dev/null || true

clean-build:
	@echo "$(R)Removing build artifacts$(E)"
	@rm -rf build dist *.egg-info 2>/dev/null || true
