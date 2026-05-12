COMPOSE ?= docker compose
SECURE_FLOW_API_KEY ?= change-me

.PHONY: help build up down restart ps logs logs-mock logs-pipeline ingest smoke-test secure-flow test test-mock test-pipeline clean

help:
	@printf "Customer Data Pipeline commands:\n"
	@printf "  make build          Build all Docker images\n"
	@printf "  make up             Start all services in the background\n"
	@printf "  make down           Stop and remove containers\n"
	@printf "  make restart        Restart all services\n"
	@printf "  make ps             Show service status\n"
	@printf "  make logs           Tail all service logs\n"
	@printf "  make logs-mock      Tail mock-server logs\n"
	@printf "  make logs-pipeline  Tail pipeline-service logs\n"
	@printf "  make ingest         Trigger pipeline ingestion\n"
	@printf "  make smoke-test     Run API smoke test flow\n"
	@printf "  make secure-flow    Start services, ingest, and smoke test with API_KEY\n"
	@printf "  make test           Run all unit tests in Docker\n"
	@printf "  make clean          Stop services and remove volumes\n"

build:
	$(COMPOSE) build

up:
	$(COMPOSE) up -d --build

down:
	$(COMPOSE) down

restart: down up

ps:
	$(COMPOSE) ps

logs:
	$(COMPOSE) logs -f

logs-mock:
	$(COMPOSE) logs -f mock-server

logs-pipeline:
	$(COMPOSE) logs -f pipeline-service

ingest:
	@if [ -z "$$API_KEY" ]; then \
		printf "API_KEY is required for ingestion. Example: API_KEY=change-me make ingest\n" >&2; \
		exit 1; \
	fi
	curl -H "X-API-Key: $$API_KEY" -X POST "http://localhost:8000/api/ingest"

smoke-test:
	bash scripts/smoke-test.sh

secure-flow:
	API_KEY="$${API_KEY:-$(SECURE_FLOW_API_KEY)}" $(MAKE) up
	API_KEY="$${API_KEY:-$(SECURE_FLOW_API_KEY)}" $(MAKE) ingest
	API_KEY="$${API_KEY:-$(SECURE_FLOW_API_KEY)}" $(MAKE) smoke-test

test: test-mock test-pipeline

test-mock:
	$(COMPOSE) run --rm --build mock-server python -m pytest

test-pipeline:
	$(COMPOSE) run --rm --build pipeline-service python -m pytest

clean:
	$(COMPOSE) down -v
