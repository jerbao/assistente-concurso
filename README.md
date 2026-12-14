# EstudIA

Assistente de estudo com agentes de IA, para concursos, faculdade ou qualquer prova: lê o edital, monta o plano, gera e corrige questões e acompanha o desempenho. Projeto final de IA Agêntica (2026.2).

Em produção: <https://meuedital.jerb.net> (saúde da API em [`/api/health`](https://meuedital.jerb.net/api/health)).

> O README vai virar o relatório técnico exigido na entrega (problema, arquitetura, decisões, comparação e resultados). Hoje cobre a organização do projeto e como rodar. A comparação atual está em [RESULTADOS.md](RESULTADOS.md).

## Estrutura

```
backend/    API FastAPI + as 3 arquiteturas (workflow, agente, multiagente), pacote `assistente`
frontend/   SPA React + Vite + TypeScript (tipos gerados do OpenAPI), servida por nginx
exemplos/   edital e material usados nos testes e na demonstração
resultados/ saída da avaliação das arquiteturas
docs/       arquitetura e decisões
```

Detalhes e decisões em [docs/ARQUITETURA.md](docs/ARQUITETURA.md).

## Rodar com Docker (recomendado)

```bash
cp .env.example .env        # preencha OPENROUTER_API_KEY
make docker-dev             # ou: docker compose -f docker-compose.dev.yml up --build
```

Abra http://localhost:8080.

## Rodar sem Docker (desenvolvimento do backend)

Requer [uv](https://docs.astral.sh/uv/) e Python 3.12.

```bash
make instalar
make dev                    # API em http://localhost:8000 (docs em /docs)
make testar
make lint
```

## Deploy

Todo push na `main` passa pelo CI, publica as imagens no GHCR e troca o digest no repositório GitOps do cluster Kubernetes, que o ArgoCD aplica. Passo a passo da configuração inicial em [docs/DEPLOY.md](docs/DEPLOY.md).

## Fluxo de trabalho

- Branches curtas: `feat/*`, `fix/*`, `chore/*`. Nada direto na `main`.
- Pull request com o CI verde (lint, testes, build das imagens, gitleaks) e uma revisão.
- Commits no padrão Conventional Commits (`feat:`, `fix:`, `chore:`, `docs:`, `refactor:`).
- Chaves só no `.env` (ignorado pelo git) e nos *secrets* do GitHub.
