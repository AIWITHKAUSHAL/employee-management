.PHONY: install run test lint docker-build docker-up docker-down clean

install:
	pip install -r requirements-dev.txt

run:
	uvicorn app.main:app --reload --port 8000

test:
	pytest -v

lint:
	ruff check app tests

docker-build:
	docker build -t employee-management-api:1.0.0 .

docker-up:
	docker compose up --build -d

docker-down:
	docker compose down

clean:
	rm -f employees.db
	find . -type d -name __pycache__ -exec rm -rf {} +
