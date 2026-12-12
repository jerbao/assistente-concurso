.PHONY: help instalar dev dev-front gen-api testar lint formatar docker-dev subir

help: ## Lista os comandos
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-12s %s\n", $$1, $$2}'

instalar: ## Instala as dependências do backend (uv) e do frontend (npm)
	cd backend && uv sync
	cd frontend && npm install

dev: ## API local com recarga em http://localhost:8000
	cd backend && uv run uvicorn assistente.api.main:app --reload --port 8000

dev-front: ## Frontend React em http://localhost:5173 (proxy /api -> :8000)
	cd frontend && npm run dev

gen-api: ## Exporta OpenAPI do FastAPI e regenera frontend/src/shared/api/schema.d.ts
	cd backend && uv run python -c "import json; from assistente.api.main import app; print(json.dumps(app.openapi(), ensure_ascii=False, indent=2))" > ../frontend/openapi.json
	cd frontend && npm run gen:api

testar: ## Testes do backend (pytest) e do frontend (vitest + typecheck)
	cd backend && uv run pytest -q
	cd frontend && npm run typecheck && npm test

lint: ## Verificações de estilo (ruff)
	cd backend && uv run ruff check . && uv run ruff format --check .

formatar: ## Formata o backend
	cd backend && uv run ruff check --fix . && uv run ruff format .

docker-dev: ## Sobe frontend + backend em containers
	docker compose -f docker-compose.dev.yml up --build

subir: ## Produção: baixa as imagens e sobe (usa .env)
	docker compose pull && docker compose up -d
