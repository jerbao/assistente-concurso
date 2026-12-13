# Chatbot geral: plano de implementação

> **Para agentes:** sub-skill obrigatória: superpowers:executing-plans. Os passos usam checkbox (`- [ ]`).

**Objetivo:** o chat vira o "Assistente" da plataforma. Tira dúvida com fonte e cria caderno de questões depois da confirmação; o card leva ao caderno.

**Arquitetura:**
- A ferramenta MCP nova `criarCaderno` fica sob a aprovação já existente (`interrupt`).
- `Resposta.cartoes` é preenchido a partir do resultado da ferramenta.
- Workflow, agente e multiagente passam a ter acesso a ela.
- O frontend troca Dúvidas pela tela Assistente.

**Stack:** FastAPI, LangGraph, FastMCP, React, Vite, TS, openapi-fetch, vitest, pytest.

**Spec:** `docs/superpowers/specs/2026-12-13-chat-geral-design.md`

## Restrições globais
- Quantidade por pedido: 1 a `questoes.QUANTIDADE_MAXIMA` (30).
- `usuarioId`, `arquivos` e `usarEdital` nunca aparecem no esquema visto pelo modelo.
- `criarCaderno` sempre passa por aprovação (`FERRAMENTAS_COM_APROVACAO`).
- Não editar `agentes/revisor.py`, o README da raiz, `resultados/` nem o worktree de comparação.
- Sem commit: o usuário pede quando quiser.
- Formato do cartão: `{"tipo": "caderno", "id": str, "titulo": str, "total": int}`.

## Foco de revisão
1. Pedido com a palavra "questões" mas sem material sobre o assunto: a ferramenta devolve a mensagem amigável do `ErroQuestoes` e não sai card. Coberto no teste da Task 1.
2. Estudante recusa a geração: nenhum caderno é criado e a resposta diz isso. Teste do workflow na Task 3.
3. Pedido de caderno no agente sem chamar `buscarNoMaterial`: a guarda de questão não deve forçar uma busca. Teste `ehPedidoDeCaderno` na Task 2.
4. Resultado da ferramenta em formato inesperado (texto de erro, JSON quebrado): `extrairCartoes` ignora e não quebra. Teste na Task 1.
5. Conversa antiga em localStorage sem `cartoes`: renderiza normalmente. Teste na Task 4.

---

### Task 1: Ferramenta `criarCaderno` e cartões

**Arquivos:**
- Criar `backend/src/assistente/ferramentas/grupos/cadernos.py`.
- Alterar `mcp_servidor.py`, `ferramentas/cliente.py` (`FERRAMENTAS_COM_APROVACAO`), `estudo/escopo.py`, `agentes/base.py` e `api/schemas.py`.
- Teste novo em `backend/tests/test_ferramenta_caderno.py`; atualizar `tests/test_mcp_servidor.py`.

**Interfaces que esta task entrega:**
- `async criarCaderno(usuarioId: str, assunto: str, quantidade: int, tipo: TipoQuestao = "multiplaEscolha", dificuldade: Dificuldade = "medio", arquivos: list[str] | None = None, usarEdital: bool = True) -> str`
  - Em caso de sucesso, devolve o JSON `{"caderno": {"id", "nome", "total"}}`.
  - Em caso de falha, devolve texto em português.
- `base.cartaoDoResultado(texto: str) -> dict | None`
- `base.extrairCartoes(mensagens: list[BaseMessage]) -> list[dict]`: lê as `ToolMessage` cujo `name == "criarCaderno"`.
- `Resposta.cartoes: list[dict]`
- `schemas.Cartao` e `RespostaChat.cartoes: list[Cartao]`
- `Escopo.argumentosFixos("criarCaderno")`:
  - devolve `{"arquivos": [...]}` quando há arquivos;
  - devolve `{"usarEdital": False}` quando o edital está desligado.

- [ ] Testes (devem falhar primeiro):
  - `test_cria_caderno_e_devolve_cartao`: com `gerarQuestoes` falso e banco temporário, o JSON tem `id` e `total == 2` e o caderno existe em `cadernos.carregarCaderno`.
  - `test_quantidade_fora_do_limite_nao_gera`: 0 e 31 devolvem texto com "1 a 30", e o gerador não é chamado.
  - `test_erro_de_geracao_vira_texto`: `ErroQuestoes("Não achei")` devolve esse texto.
  - `test_escopo_injeta_base_no_caderno`
  - `test_extrair_cartoes_le_so_criarCaderno_valido`: JSON válido vira um cartão; texto de erro e JSON quebrado são ignorados.
  - `test_criarCaderno_exige_aprovacao`
  - `test_servidor_expoe_as_ferramentas`, com `criarCaderno` no conjunto.
- [ ] Implementar as interfaces acima.
- [ ] Rodar `uv run pytest tests/test_ferramenta_caderno.py tests/test_mcp_servidor.py tests/test_escopo.py -q`: passa.

### Task 2: Agente e multiagente

**Arquivos:**
- Alterar `agentes/agente.py` (prompt, `ehPedidoDeCaderno`, `avisoDoTurno`, `montarResposta.cartoes`).
- Alterar `agentes/multiagente.py`:
  - `FERRAMENTAS_ELABORADOR` passa a incluir `criarCaderno`;
  - ajustar o prompt do elaborador e o do supervisor;
  - criar o campo de estado `cartoes`;
  - passar os cartões em `executarEspecialista` e em `montarResposta`.
- Testes em `tests/test_agente.py` e `tests/test_multiagente.py`.

**Comportamento:**
- `PADRAO_PEDIDO_CADERNO = r"\bcaderno\b|\bsimulado\b"`.
- Com pedido de caderno, ou com `criarCaderno` usada no turno, `avisoDoTurno` devolve `None`.
- O prompt ganha uma regra para caderno:
  - perguntar, de uma vez, o que faltar entre assunto/tópicos, quantidade, tipo e dificuldade;
  - com edital, oferecer tópicos de `listarTopicos`;
  - chamar `criarCaderno` uma única vez, com tudo definido;
  - não escrever as questões no texto;
  - a confirmação é feita pelo sistema.

- [ ] Testes:
  - `test_pedido_de_caderno_nao_exige_busca`
  - `test_montar_resposta_traz_cartao_do_caderno`
  - `test_elaborador_recebe_criarCaderno`
- [ ] Implementar e rodar `uv run pytest tests/test_agente.py tests/test_multiagente.py -q`.

### Task 3: Workflow

**Arquivo:** `agentes/workflow.py`.
- `Classificacao.tipo` ganha `"caderno"`.
- Campos de estado novos: `cartoes`, `configCaderno: dict` e `aguardandoCaderno: bool` (este persiste entre turnos).
- Classe `PedidoCaderno(BaseModel)` com campos `assunto: str = ""`, `quantidade: int = 0`, `tipo: TipoQuestao | None`, `dificuldade: Dificuldade | None`.
- `faltasDoCaderno(p: PedidoCaderno) -> list[str]` devolve os nomes legíveis do que falta.
- Nós novos:
  - `configurarCaderno`: extrai das últimas 3 falas do estudante. Se faltar algo, monta a pergunta e marca `aguardandoCaderno=True`. Se estiver completo, segue para `gerarCaderno`.
  - `gerarCaderno`: chama a ferramenta (com interrupção), monta o cartão e a mensagem de sucesso, ou a de recusa.
- Com `aguardandoCaderno`, o classificador recebe uma linha de contexto.

- [ ] Testes:
  - `test_faltas_do_caderno`
  - `test_workflow_caderno_recusado_nao_cria`: ferramenta falsa, retomada com `False`.
- [ ] Implementar e rodar `uv run pytest tests/test_workflow*.py -q` (ou o teste em que estiver).

### Task 4: Frontend

**Arquivos:**
- Criar `modules/assistente/TelaAssistente.tsx` (no lugar de `duvidas/TelaDuvidas.tsx`) e `modules/chat/CartaoCaderno.tsx`.
- Alterar `App.tsx`: `/assistente`, e `/duvidas` redireciona preservando `?pergunta`.
- Alterar `Layout.tsx`, `TelaInicio.tsx` e `plano.ts` (links); `conversas.ts` (`cartoes?: Cartao[]`); `MensagemChat.tsx`; `PainelChat.tsx` (grava `cartoes`, aprovação legível para `criarCaderno`, invalida `['cadernos']`); `cliente.ts` (`TIMEOUT_CHAT_MS = 300_000`); `chat.css`.
- Gerar `openapi.json` e `schema.d.ts` com `make gen-api`.
- Teste em `frontend/tests/chat.test.tsx`.

- [ ] Testes:
  - `mostra card do caderno com link`: `href` igual a `/questoes/abc` e o texto do total.
  - `mensagem antiga sem cartoes renderiza`
  - `aprovação de criarCaderno mostra resumo`
- [ ] Rodar `npx tsc -b && npx vitest run`.

### Task 5: Verificação e preview
- [ ] Rodar `cd backend && uv run pytest -q && uv run ruff check . && uv run ruff format --check .`.
- [ ] Revisar o código com um subagente.
- [ ] Preview com API na porta 8002 e front na 5175. Fluxo: base, dúvida, pedido de caderno, perguntas, aprovar, card, abrir caderno. Usar quantidade pequena (2) para gastar pouco.
- [ ] Mostrar o diff resumido e parar.
