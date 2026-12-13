# Arquitetura e fluxo de dev

Branch: `arquitetura/base-modular` (a partir de `feat/interface-web`).
Escopo: organizar, empacotar e preparar o deploy. Nenhuma funcionalidade nova.

## 1. Decisões (e o porquê)

| Decisão | Escolha | Motivo |
|---|---|---|
| Autenticação | **Nenhuma.** Mantém o `X-Usuario` (id anônimo gerado no navegador) | projeto acadêmico; o isolamento entre usuários continua sendo por id injetado no servidor |
| Banco | **Manter SQLite + Chroma**, em um volume Docker | sem conhecimento do funcionamento atual não há base para migrar; a migração fica como possível trabalho futuro |
| Deploy | **Kubernetes com ArgoCD**, 2 Deployments leves | GitOps: o CI só troca o digest no repositório de manifestos; imagens vêm do GHCR, sem build no cluster |
| Frontend | **React + Vite + TypeScript** (tipos gerados do OpenAPI), build multi-stage servido por nginx | tipagem estrita, componentes modulares, `react-markdown` seguro, nginx estático sem custo extra |
| MCP | **Manter stdio dentro do backend** | evita um 3º container; o servidor MCP é subprocesso do backend |
| Observabilidade | Langfuse cloud (opcional, por variável de ambiente) | nada para hospedar |

## 2. Estrutura do repositório

```
assistente-concurso/
├── backend/
│   ├── pyproject.toml          # deps, ruff, pytest
│   ├── Dockerfile
│   ├── src/assistente/
│   │   ├── conhecimento/       # Frente 1: Ingestão e RAG (edital/, material.py, leis.py)
│   │   ├── ferramentas/        # Frente 2: MCP (mcp_servidor.py, cliente.py)
│   │   ├── estudo/             # Frente 2: progresso, revisões e escopo
│   │   ├── infra/              # Frente 2: config, memória (checkpointer) e observabilidade
│   │   ├── agentes/            # Frentes 3 e 4: base, workflow, agente, multiagente, revisor
│   │   ├── seguranca/          # Frente 5: entrada, saída, material, aprovação
│   │   ├── api/                # Frente 5: FastAPI (main.py, rotas_edital.py)
│   │   └── avaliacao/          # Todos: casos, juiz, estado, runner
│   └── tests/
├── frontend/                   # web/ atual + nginx.conf + Dockerfile
├── exemplos/  resultados/  RESULTADOS.md
├── docs/
├── .github/workflows/
├── docker-compose.yml          # local com as imagens do GHCR
├── docker-compose.dev.yml      # dev: build local + bind mount
├── Makefile
├── .env.example
└── README.md
```

Esta fase é uma **mudança mecânica**: `git mv` + ajuste de imports. Lógica e comportamento permanecem; os testes têm que passar antes e depois.

## 3. Execução

```mermaid
flowchart LR
    B[Navegador] --> N["frontend (nginx)"]
    N -->|"/api"| A["backend (FastAPI)"]
    A -->|stdio| M[servidor MCP]
    A --> V[("volume: SQLite + Chroma")]
    A -.-> L[Langfuse]
    A --> O[OpenRouter]
```

Dois containers. O nginx serve os arquivos estáticos e faz proxy de `/api` para o backend (mesma origem, sem CORS). Só o nginx publica porta.

## 4. CI/CD (GitHub Actions)

- **`ci.yml`** (PR e push na `main`): ruff, pytest, teste JS, build das duas imagens, gitleaks.
- **`cd.yml`** (push na `main`): publica as imagens no GHCR e troca o digest no repositório de manifestos; o ArgoCD aplica no cluster.
- **`avaliacao.yml`** (manual): roda a comparação das 3 arquiteturas com orçamento limitado.

Os segredos do deploy no GitHub são `MANIFESTOS_REPO` e `MANIFESTOS_DEPLOY_KEY` (escrita só no repositório de manifestos). A chave do LLM fica num Secret no cluster.

## 5. Fluxo de dev

- Branches curtas (`feat/*`, `fix/*`, `chore/*`), PR para `main` com CI verde e 1 revisão.
- Conventional Commits.
- `make dev | test | lint | up`.
- Decisões relevantes registradas em `docs/adr/`, que depois alimentam o README-relatório.
