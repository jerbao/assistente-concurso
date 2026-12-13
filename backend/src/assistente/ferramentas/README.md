# Módulo `ferramentas/`

**Frente responsável:** Frente 2 (Ferramentas, MCP, banco e memória).

Expõe as ferramentas de estudo do sistema via **Model Context Protocol (MCP)** e faz a ponte segura entre os servidores MCP e os grafos LangGraph dos agentes.

---

## Arquivos do módulo

### `mcp_servidor.py` — Servidor MCP próprio (`FastMCP`)
Executado como subprocesso via `python -m assistente.ferramentas.mcp_servidor` (transporte `stdio`). Ele só cria o `FastMCP` e chama o `registrar(servidor)` de cada módulo em `grupos/` (`material.py`, `edital.py`, `progresso.py`, `web.py`). **Para adicionar ferramentas, crie um módulo novo em `grupos/` e inclua-o no laço de `mcp_servidor.py`**, sem editar os grupos existentes. Expõe 7 ferramentas:

| Ferramenta | Origem dos dados | O que faz |
|---|---|---|
| `buscarNoMaterial` | `conhecimento.material` | Busca híbrida (artigo exato + vetorial) e devolve trechos envelopados com `seguranca.material.envelopar`. |
| `listarTopicos` | `conhecimento.edital` | Devolve o JSON do edital envelopado com `<<<EDITAL ... EDITAL>>>` (respeita `usarEdital=False`). |
| `registrarResposta` | `estudo.progresso` | Grava acerto/erro de um tópico e atualiza/agenda revisões. |
| `consultarDesempenho` | `estudo.progresso` | Taxa de acerto acumulada por tópico. |
| `revisoesDoDia` | `estudo.progresso` | Lista revisões pendentes até a data informada. |
| `registrarQuestao` | `estudo.gabarito` | Guarda a questão do chat com gabarito, explicação e fonte; devolve `questaoId`, enunciado e alternativas, sem gabarito. |
| `corrigirResposta` | `estudo.gabarito` | Corrige em código, registra no progresso e só então devolve `acertou`, gabarito, explicação e fonte. Questão de outro usuário não é achada. |
| `apagarProgresso` | `estudo.progresso` | Apaga respostas e revisões do usuário (**exige aprovação humana**). |
| `pesquisarWeb` | `conhecimento.web` | Até 5 resultados de busca na web (título, link, trecho) envelopados como dado, com alerta de instrução escondida. Não abre os links. |

### `cliente.py` — Cliente MCP + isolamento de argumentos
`carregarFerramentas(usuarioId, escopo=None) -> list[BaseTool]`:
1. Conecta via `MultiServerMCPClient` a dois servidores MCP (`stdio`, repassando `os.environ` para que `DATA_DIR` e chaves funcionem no subprocesso):
   - `"estudo"`: `python -m assistente.ferramentas.mcp_servidor`
   - `"tempo"`: `python -m mcp_server_time` (MCP da comunidade: `get_current_time`, `convert_time`)
2. Aplica `vincularUsuario(ferramenta, usuarioId, escopo)`: **remove `usuarioId` e os campos fixos do `Escopo` (`arquivos`, `usarEdital`) do `args_schema` visível ao LLM** e os injeta no servidor na hora da chamada. O modelo nunca vê nem consegue alterar esses valores.
3. Embrulha toda ferramenta listada em `FERRAMENTAS_COM_APROVACAO` (`{"apagarProgresso"}`) com `seguranca.aprovacao.exigirAprovacao` (`interrupt()` do LangGraph).

---

## Pendências conhecidas neste módulo

1. **Reaproveitamento de conexão MCP:** hoje `carregarFerramentas` sobe 2 subprocessos Python a cada `/chat` e `/aprovar`. Se a latência/memória incomodar em produção, vale manter o cliente vivo no ciclo de vida da API ou migrar para transporte HTTP.
2. **Ferramentas previstas no plano ainda ausentes:** `salvar_plano`, `calcular_cronograma`.
