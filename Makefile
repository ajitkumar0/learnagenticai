.PHONY: help install test clean run lint format

help:
	@echo "JIRA Knowledge Graph Agent - Makefile Commands"
	@echo "================================================"
	@echo "install       - Install dependencies"
	@echo "test          - Run tests"
	@echo "test-cov      - Run tests with coverage"
	@echo "lint          - Run linting checks"
	@echo "format        - Format code with black"
	@echo "clean         - Remove generated files"
	@echo "run           - Run the agent (requires .env configuration)"
	@echo "run-example   - Run basic example"
	@echo "list-projects - List available JIRA projects"

install:
	pip install -r requirements.txt

test:
	pytest tests/ -v

test-cov:
	pytest --cov=src --cov-report=html --cov-report=term tests/

lint:
	ruff check src/ tests/
	black --check src/ tests/

format:
	black src/ tests/ examples/
	ruff check --fix src/ tests/

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache
	rm -rf .coverage htmlcov
	rm -rf dist build

run:
	python -m src.main

run-example:
	python examples/basic_usage.py

list-projects:
	python -m src.main --list-projects

analyze-project:
	@read -p "Enter project key: " project; \
	python -m src.main --project $$project --max-issues 20

analyze-issue:
	@read -p "Enter issue key: " issue; \
	python -m src.main --issue $$issue
