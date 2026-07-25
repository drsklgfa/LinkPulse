.PHONY: install dev worker test lint verify docker-up docker-down clean

install:
	python -m pip install -r requirements-dev.txt

dev:
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

worker:
	python -m app.worker

test:
	pytest --cov=app --cov-report=term-missing

lint:
	ruff check app tests scripts

verify:
	python scripts/check_repository.py
	python -m compileall -q app
	pytest

docker-up:
	docker compose up --build

docker-down:
	docker compose down

clean:
	python scripts/clean.py
