.PHONY: help install run test lint up down logs redis-cli clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

install: ## Install dependencies
	pip install -r requirements.txt

run: ## Run the API locally with autoreload
	uvicorn main:app --reload --host 0.0.0.0 --port 8000

test: ## Run the test suite
	pytest

lint: ## Run flake8
	flake8 app main.py tests

up: ## Build and start the stack (API + Redis)
	docker compose up --build

down: ## Stop the stack and remove containers
	docker compose down

logs: ## Tail the API logs
	docker compose logs -f weather-api

redis-cli: ## Open redis-cli inside the Redis container
	docker compose exec redis redis-cli

clean: ## Remove caches and stored data
	rm -rf data/*.json data/events.db .pytest_cache
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
