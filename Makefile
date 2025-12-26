SHELL := /bin/bash

PYTHON := python3.10

.PHONY: build test run-stub run-local-light lint

build:
	docker compose build

test:
	docker compose run --rm pipeline pytest -q

run-stub:
	docker compose run --rm pipeline python -m src.pipeline_orchestrator mode=stub

run-local-light:
	docker compose run --rm pipeline python -m src.pipeline_orchestrator mode=stub dry_run=true

lint:
	docker compose run --rm pipeline python -m compileall src
