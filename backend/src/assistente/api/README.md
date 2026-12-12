# Módulo `api/`

**Frente responsável:** Frente 5 (Segurança, interface e deploy).

Camada HTTP em **FastAPI** que expõe o assistente para o frontend (via proxy `/api` no nginx em produção, ou direto em `localhost:8000` em dev). Não contém lógica de IA nem SQL — apenas valida requisições, identifica o usuário via header `X-Usuario` e delega aos módulos de domínio.

---

## Arquivos do módulo

### `schemas.py` — Contratos HTTP e validação de usuário
Define `UsuarioId` (dependência FastAPI que valida o header `X-Usuario` com `^[A-Za-z0-9._-]{1,64}$`) e todos os modelos Pydantic de entrada/saída (`PedidoChat`, `PedidoAprovacao`, `RespostaChat`, `RespostaHealth`, `ItemMaterial`, `RespostaUploadMaterial`, `RespostaUploadEdital`, `RespostaConfirmacaoEdital`) usados para gerar o `/openapi.json` tipado do frontend.

### `main.py` — Aplicação FastAPI e rotas principais
Seleciona a arquitetura ativa por `infra.config.ARQUITETURA` (`workflow`, `agente`, `multiagente`) e inclui o roteador de editais.

| Método e Rota | Header obrigatório | Descrição |
|---|---|---|
| `GET /health` | — | Healthcheck usado pelo Docker e pelo smoke test do CD (`{"status": "ok", "arquitetura": ...}`). |
| `POST /material` | `X-Usuario` | Upload de PDF (limite 10 MB) com form field `tipo=edital` (extrai resumo e salva rascunho) ou `tipo=material` (indexa no ChromaDB com nome original). |
| `GET /material` | `X-Usuario` | Lista os PDFs indexados do usuário e contagem de trechos. |
| `POST /chat` | `X-Usuario` | Envia mensagem com `conversaId`, `mensagem`, `materiais` e `usarEdital` (escopo) para a arquitetura ativa. |
| `POST /aprovar` | `X-Usuario` | Retoma uma execução pausada por HITL (`conversaId`, `aprovado`, escopo). |

### `rotas_edital.py` — Fluxo de edital (`/edital`)
| Método e Rota | Header obrigatório | Descrição |
|---|---|---|
| `GET /edital` | `X-Usuario` | Retorna o edital salvo do usuário (404 se ainda não houver). |
| `POST /edital/url` | `X-Usuario` | Recebe `{url}` de um PDF de edital, baixa com `conhecimento.edital.download` (anti-SSRF) e segue o mesmo fluxo do upload (`RespostaUploadEdital`, com os cargos para escolher). Erros: 422 link inválido/proibido, 413 acima de 10 MB, 502 falha ao baixar. |
| `POST /edital/extrair` | `X-Usuario` | Extrai disciplinas e tópicos do `cargo` escolhido a partir do rascunho salvo no upload. |
| `POST /edital/confirmar` | `X-Usuario` | Confirma e persiste o `Edital` (HITL), removendo o rascunho. |
| `POST /edital/manual` | `X-Usuario` | Cadastra edital a partir de texto livre (`Nome (questões): tópico 1; tópico 2`). |

---

## Pendências conhecidas neste módulo

1. **Adicionar `response_model` Pydantic** nas rotas de `main.py` e `rotas_edital.py` (necessário para gerar o cliente TypeScript tipado a partir do `/openapi.json`).
2. **Validar `X-Usuario`** no servidor (regex `^[A-Za-z0-9_-]{1,64}$`) e checar cabeçalho `%PDF` no upload de `/material`.
