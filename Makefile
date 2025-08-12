.PHONY: help setup build run-bot run-dispatcher run-worker run-builder lint test

help:
	@echo "Commands:"
	@echo "  setup          : Set up the local development environment"
	@echo "  build          : Build the docker images"
	@echo "  run-bot        : Run the bot server"
	@echo "  run-dispatcher : Run the ingester dispatcher"
	@echo "  run-worker     : Run an ingester worker"
	@echo "  run-builder    : Run the ingester builder"
	@echo "  lint           : Lint the codebase"
	@echo "  test           : Run the tests"

setup:
	@python3 -m venv venv
	@. venv/bin/activate && pip install -r requirements.txt

build:
	@docker build -t c3po-bot -f c3po/bot/Dockerfile .
	@docker build -t c3po-ingester -f c3po/ingester/Dockerfile .

run-bot:
	@python main.py bot

run-dispatcher:
	@python main.py dispatcher

run-worker:
	@python main.py worker

run-builder:
	@python main.py builder

lint:
	@echo "Linting not implemented yet"

test:
	@echo "Tests not implemented yet"