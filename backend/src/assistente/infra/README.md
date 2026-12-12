# Módulo `infra/`

**Frente responsável:** Frente 2 (Ferramentas, MCP, banco e memória).

Concentra a infraestrutura compartilhada pelo backend: **configuração e fábricas de LLM/embeddings**, **memória persistente das conversas** (checkpointer LangGraph) e **observabilidade** (callbacks de rastreamento).

---

## Arquivos do módulo

### `config.py` — Única fonte de configuração (`pydantic-settings`)
Centraliza todas as variáveis de ambiente na classe imutável `Settings(BaseSettings)` (`frozen=True`, `env_ignore_empty=True`, acessada via `get_settings()` / `settings`), validando tipos no boot:
- `OPENROUTER_API_KEY` / `OPENAI_API_KEY` (`SecretStr | None`): chaves dos provedores (mascaradas em logs/`repr`).
- `MODELO`: padrão `openrouter:google/gemma-4-26b-a4b-it`.
- `MODELO_EMBEDDING`: padrão `openai:openai/text-embedding-3-small`.
- `ARQUITETURA`: `agente | workflow | multiagente` (padrão `agente`).
- `DATA_DIR` (`PASTA_DADOS`): padrão `ROOT_DIR / "dados"` (no Docker: `/data`).
- `MAX_TOKENS_SAIDA`: padrão `4096` (`> 0`; corta laços infinitos do modelo).
- `PRECO_ENTRADA_POR_MILHAO` / `PRECO_SAIDA_POR_MILHAO`: usados pela avaliação.
- `LANGFUSE_PUBLIC_KEY` (`str | None`) / `LANGFUSE_SECRET_KEY` (`SecretStr | None`) / `LANGFUSE_BASE_URL` (`str | None`): opcionais para observabilidade.
- `criarModelo(maxTokens)`: instancia `BaseChatModel` com `temperature=0`, passando a `api_key` explicitamente.
- `criarEmbeddings()`: instancia `Embeddings`; se só houver `OPENROUTER_API_KEY` (sem `OPENAI_API_KEY`), redireciona embeddings `openai:` automaticamente para `https://openrouter.ai/api/v1`.

### `memoria.py` — Checkpointer de conversas (SQLite async)
Usa `DATA_DIR/conversas.db` com `aiosqlite` + `AsyncSqliteSaver` do LangGraph:
- `abrirMemoria()`: cria conexão daemon e inicializa as tabelas do `AsyncSqliteSaver`.
- `lerHistorico(checkpointer, threadId)`: lê o último checkpoint da thread para alimentar o contexto do guardrail de entrada.
- `registrarConversa` / `listarConversas`: auxiliares prontos para listar conversas por usuário (ainda não usados pela API).

### `observabilidade.py` — Rastreamento (Langfuse)
- `callbacks(usuarioId, conversaId, arquitetura) -> list`: devolve o `CallbackHandler` do Langfuse quando `LANGFUSE_PUBLIC_KEY` e `LANGFUSE_SECRET_KEY` existem; senão devolve `[]` e nada é enviado. Se o Langfuse falhar ao iniciar, registra um aviso e segue sem rastrear.
- `metadados(...)`: vai em `config["metadata"]` nas três arquiteturas e agrupa o trace por usuário (`langfuse_user_id`), conversa (`langfuse_session_id` = `usuario:conversa`) e arquitetura (tag `arquitetura:<nome>`).
- `descarregar()`: envia o que sobrou em memória; a API chama ao encerrar.
- `LANGFUSE_BASE_URL` é opcional; vazio usa a nuvem da UE. Conta dos EUA: `https://us.cloud.langfuse.com`.

> [!NOTE]
> O trace contém as mensagens do usuário e as respostas do modelo. Não use chaves do Langfuse de produção em desenvolvimento.

---

## Pendências conhecidas neste módulo

1. Expor ou remover `registrarConversa`/`listarConversas` em `memoria.py` se não forem usados pela API.
