.PHONY: install run seed test docker

install:
	python -m pip install -r requirements.txt

seed:
	python scripts/seed_demo.py

run:
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

test:
	pytest -q

docker:
	docker compose up --build
