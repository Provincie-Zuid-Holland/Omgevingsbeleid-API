.DEFAULT_GOAL := help

RUN := uv run

.PHONY: help
help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-30s\033[0m %s\n", $$1, $$2}'


# ---------------------------------------------------------------------------
# Local development
# ---------------------------------------------------------------------------

.PHONY: run debug
run: ## Run the API with auto-reload
	$(RUN) uvicorn app.main:app --reload

debug: ## Run the API in debug mode
	$(RUN) python -m debugpy --listen localhost:8001 -m uvicorn app.main:app --port 8000 --reload


# ---------------------------------------------------------------------------
# Local database
# ---------------------------------------------------------------------------

.PHONY: drop-database init-database load-fixtures reset-test-database
drop-database: ## Drop the local database
	$(RUN) python -m app.cmds dropdb

init-database: ## Create the local database
	$(RUN) python -m app.cmds initdb

load-fixtures: ## Load fixtures into the local database
	$(RUN) python -m app.cmds load-fixtures

reset-test-database: drop-database init-database load-fixtures ## Drop, create and fill the local database


# ---------------------------------------------------------------------------
# Lint & format
# ---------------------------------------------------------------------------

.PHONY: check check-fix format fix
check: ## Check lint and formatting without fixing (also used in CI)
	$(RUN) ruff check ./app/ ./tests/
	$(RUN) ruff format --check ./app/ ./tests/

check-fix: ## Fix lint issues found by Ruff
	$(RUN) ruff check --fix ./app/ ./tests/

format: ## Format code with Ruff
	$(RUN) ruff format ./app/ ./tests/

fix: check-fix format ## Fix lint issues and format the code


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

.PHONY: test testx testcase testcov
test: ## Run all tests
	$(RUN) python -m pytest

testx: ## Run tests verbose, stop at first failure
	$(RUN) python -m pytest -vv -x

testcase: ## Run tests matching a name: make testcase case=<name>
	$(RUN) python -m pytest -s -vvv -x -k $(case)

testcov: ## Run tests with coverage (XML report)
	$(RUN) python -m pytest --cov --cov-report=xml


# ---------------------------------------------------------------------------
# Docker
# ---------------------------------------------------------------------------

.PHONY: docker-init docker-up docker-down docker-restart docker-api docker-psql \
	docker-alembic-create-revision docker-alembic-show-upgrade docker-alembic-do-upgrade docker-load-fixtures \
	docker-create-tables-no-migrations docker-drop-database

# Services
docker-init: docker-up docker-alembic-do-upgrade ## Start services and build the schema with migrations

docker-up: ## Start the docker services
	docker compose up -d --build --wait

docker-down: ## Stop the docker services, also removes volumes and orphans
	docker compose down -v --remove-orphans

docker-restart: docker-down docker-init ## Recreate everything from scratch

docker-api: ## Open a shell in the api container
	docker compose exec api /bin/bash

docker-psql: ## Open psql in the postgres container
	docker compose exec -it postgres psql -U omgevingsbeleid omgevingsbeleid

# Migrations (the normal route)
docker-alembic-create-revision: ## Autogenerate a new Alembic migration
	docker compose exec api python -m alembic revision --autogenerate

docker-alembic-show-upgrade: ## Show the SQL for pending migrations
	docker compose exec api python -m alembic upgrade head --sql

docker-alembic-do-upgrade: ## Apply pending migrations
	docker compose exec api python -m alembic upgrade head

docker-load-fixtures: ## Load fixtures into the docker database
	docker compose exec api python -m app.cmds load-fixtures

# Without migrations: bypasses Alembic; don't mix with docker-init on the same database.
# Use docker-restart for a clean database.
docker-create-tables-no-migrations: ## Create tables from the models WITHOUT migrations (breaks a later docker-init)
	docker compose exec api python -m app.cmds initdb

docker-drop-database: ## Drop tables WITHOUT migrations (alembic_version stays; use docker-restart instead)
	docker compose exec api python -m app.cmds dropdb


# ---------------------------------------------------------------------------
# Docker production example (see docs/docker-productie.md)
# ---------------------------------------------------------------------------

PROD_COMPOSE := docker compose -f docker-compose.production.yml --env-file .env.production

.PHONY: prod-build prod-up prod-down prod-logs prod-migrate prod-create-user
prod-build: ## Build the production example image
	$(PROD_COMPOSE) build

prod-up: ## Start the production example services
	$(PROD_COMPOSE) up -d --build --wait

prod-down: ## Stop the production example services (keeps the database volume)
	$(PROD_COMPOSE) down

prod-logs: ## Follow the logs of the production example services
	$(PROD_COMPOSE) logs -f

prod-migrate: ## Apply pending migrations in a one-off container (production example)
	$(PROD_COMPOSE) run --rm --build api alembic upgrade head

prod-create-user: ## Create a user: make prod-create-user args='email "Naam" "Technisch Beheerder"'
	$(PROD_COMPOSE) exec api python -m app.cmds create-user $(args)
