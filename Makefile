# Monorepo Makefile

.PHONY: install clean

# Create venv + install root deps
install:
	poetry lock && poetry install
	cd ui && poetry lock && poetry install

# Clean cache artifacts
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name "*_cache" -exec rm -rf {} +
	find . -type d -name ".venv" -exec rm -rf {} +

test:
	poetry run python ui/manage.py test tests --settings=tests.settings
