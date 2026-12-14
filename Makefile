.PHONY: install ingest run-api run-ui docker-up docker-down clean

install:
	pip install -r requirements.txt

ingest:
	python scripts/ingest.py --reset

ingest-no-reset:
	python scripts/ingest.py

run-api:
	uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --reload

run-ui:
	streamlit run app/ui/streamlit_app.py --server.port 8501

docker-up:
	docker-compose up --build -d

docker-down:
	docker-compose down

clean:
	rm -rf data/vectorstore/*
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true