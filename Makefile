.PHONY: help setup up down restart logs clean install run-app run-dashboard

help:
	@echo "MediCore Makefile - Available commands:"
	@echo "  make setup         - Create necessary directories and .env file"
	@echo "  make up            - Build and start the application in Docker"
	@echo "  make down          - Stop and remove the Docker containers"
	@echo "  make restart       - Restart the Docker containers"
	@echo "  make logs          - View the Docker logs"
	@echo "  make clean         - Remove Python cache files"
	@echo "  make install       - Install local Python dependencies"
	@echo "  make run-app       - Run the Streamlit chat app locally (without Docker)"
	@echo "  make run-dashboard - Run the pre-built dashboard locally (without Docker)"

setup:
	@echo "Setting up project structure..."
	python -c "import os; os.makedirs('traces', exist_ok=True)"
	python -c "import os, shutil; shutil.copy('.env.example', '.env') if not os.path.exists('.env') else None"
	@echo "Setup complete. Please remember to fill in your API keys in the .env file!"

up:
	docker-compose up --build -d

down:
	docker-compose down

restart: down up

logs:
	docker-compose logs -f

clean:
	python -c "import pathlib, shutil; [shutil.rmtree(p, ignore_errors=True) for p in pathlib.Path('.').rglob('__pycache__')]"
	@echo "Cleaned up __pycache__ directories."

install:
	pip install -r requirements.txt

run-app:
	streamlit run app.py

run-dashboard:
	streamlit run dashboard.py
