.PHONY: help instalar dev testar lint formatar docker-dev subir

help: ## Lista os comandos
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-12s %s\n", $$1, $$2}'

instalar: ## Instala as dependências do backend (uv)
	cd backend && uv sync

dev: ## API local com recarga em http://localhost:8000
	cd backend && uv run uvicorn assistente.api.main:app --reload --port 8000

testar: ## Testes do backend e do frontend
	cd backend && uv run pytest -q
	node --test frontend/tests/markdown.test.mjs

lint: ## Verificações de estilo (ruff)
	cd backend && uv run ruff check . && uv run ruff format --check .

formatar: ## Formata o backend
	cd backend && uv run ruff check --fix . && uv run ruff format .

docker-dev: ## Sobe frontend + backend em containers, com recarga
	docker compose -f docker-compose.dev.yml up --build

subir: ## Produção: baixa as imagens e sobe (usa .env)
	docker compose pull && docker compose up -d
