.PHONY: verify test-backend test-frontend lint-backend lint-frontend

verify:
	python scripts/verify.py

lint-backend:
	cd backend && ruff check . && ruff format --check . && mypy app

test-backend:
	cd backend && pytest -q

lint-frontend:
	cd frontend && npm run lint

test-frontend:
	cd frontend && npm test && npm run build
