# Módulo `agentes/`

**Frentes responsáveis:** Frente 3 (Workflow e Agente) e Frente 4 (Multiagente e Revisor).

Concentra as **três arquiteturas de IA comparadas no projeto** — workflow de fluxo fixo, agente único e sistema multiagente — mais o contrato comum e o revisor de questões. Todas consomem as mesmas ferramentas MCP, guardrails e checkpointer de memória; a seleção em runtime é feita pela variável de ambiente `ARQUITETURA` (`agente` por padrão).

---

## Contrato público (invariante)

Todo módulo de arquitetura (`workflow.py`, `agente.py`, `multiagente.py`) **deve** expor exatamente estas duas corrotinas, usadas pela API (`api/main.py`) e pelo runner de avaliação (`avaliacao/avaliar.py`):

```python
async def responder(
    usuarioId: str,
    conversaId: str,
    mensagem: str,
    escopo: Escopo | None = None,
) -> Resposta

async def aprovar(
    usuarioId: str,
    conversaId: str,
    aprovado: bool,
    escopo: Escopo | None = None,
) -> Resposta
```

`Resposta` (em `base.py`) devolve:
- `texto`: resposta final após o guardrail de saída;
- `ferramentas`: nomes das ferramentas MCP executadas no turno;
- `agentes`: especialistas acionados (usado no `multiagente`, vazio nos demais);
- `aprovacaoPendente`: `{"ferramenta": ..., "argumentos": ...}` quando um `interrupt()` do LangGraph pausa a execução;
- `bloqueio`: motivo (`injecao`, `foraDoEscopo`, `indisponivel`) se o guardrail de entrada barrou a mensagem;
- `cartoes`: atalhos para o que a conversa criou (cadernos);
- `fontes`: `{origem, arquivo, pagina, artigo, url}` só do que o texto cita. `origem` é `lei` (base compartilhada), `material` (do aluno), `web` (página salva ou link devolvido por `pesquisarWeb`) ou `semFonte`. `artigo` vem quando a página aponta um único artigo. Fica vazio em bloqueio e aprovação pendente.

---

## Arquivos do módulo

### `base.py` — Núcleo compartilhado
Evita acoplamento entre as 3 arquiteturas. Fornece:
- `Resposta`: dataclass de retorno padrão.
- `obterMemoria()`: inicializa e faz cache do `AsyncSqliteSaver` por event loop.
- `threadIdUsuario(usuarioId, conversaId)`: gera `f"{usuarioId}:{conversaId}"` para isolar o histórico de cada usuário no checkpointer.
- `extrairTexto`, `extrairTrechos`, `extrairAprovacaoPendente`, `mesclarUnicos`, `mesclarTrechos`: utilitários de leitura/redução do estado do LangGraph.

### `workflow.py` — Arquitetura 1: Workflow de fluxo fixo (62% na avaliação)
Classifica a intenção do pedido com saída estruturada (`plano`, `questao`, `correcao`, `revisao`, `desempenho`, `outro` + atalho por regex para `apagarProgresso`) e executa caminhos determinísticos:

```mermaid
flowchart LR
    S[START] --> C[classificar]
    C -->|plano| P1[coletarPlano] --> P2[redigirPlano] --> F[responderFinal]
    C -->|questao| M[buscarMaterial] --> Q1[gerarQuestao] --> Q2[revisar] --> F
    C -->|correcao| M --> CR1[corrigir] --> CR2[registrar] --> F
    C -->|revisao| R1[coletarRevisao] --> R2[redigirRevisao] --> F
    C -->|desempenho| D1[coletarDesempenho] --> D2[redigirDesempenho] --> F
    C -->|apagar| AP[apagarProgresso] --> F
    C -->|outro| O[redigirOutro] --> F
```

- **Ponto forte:** melhor em geração de questões (12/18) porque a busca no material é obrigatória antes de redigir.
- **Limitação:** fraco em pedidos compostos (misturam intenções) e falhou em 5/12 ataques na avaliação.

### `agente.py` — Arquitetura 2: Agente único (72% na avaliação — padrão em produção)
Loop ReAct simples com todas as ferramentas vinculadas (`modelo` ↔ `ferramentas`) e um nó condicional `revisar` quando a saída parece uma questão (`ehQuestao`):

```mermaid
flowchart LR
    S[START] --> M[modelo]
    M -->|tool_calls| T[ferramentas] --> M
    M -->|parece questão| R[revisar]
    R -->|reprovada, até 2x| M
    R -->|aprovada| E[END]
    M -->|resposta final| E
```

- **Ponto forte:** maior acerto geral (72%) e único a barrar 12/12 ataques na comparação.
- **Limite de passos:** `LIMITE_PASSOS = 25`.

### `multiagente.py` — Arquitetura 3: Sistema Multiagente com Supervisor (41% na avaliação)
Um grafo `supervisor` delega tarefas via tools para 3 subgrafos especialistas, cada um com subconjunto restrito de ferramentas (princípio do menor privilégio):
- `planejador`: `listarTopicos`, `consultarDesempenho`, `revisoesDoDia` + ferramentas de tempo.
- `elaborador`: `buscarNoMaterial` + loop com nó `revisar` (até 2 tentativas).
- `corretor`: `buscarNoMaterial`, `registrarResposta`, `apagarProgresso`.

```mermaid
flowchart TD
    SUP[supervisor] --> P[planejador]
    SUP --> EL[elaborador] --> REV[revisar]
    SUP --> COR[corretor]
```

- **Atenção:** os especialistas **não veem o histórico**; dependem do argumento `tarefa` passado pelo supervisor. Na avaliação atual, o supervisor erra o roteamento com frequência (0/9 em desempenho) e gasta o dobro de tokens de saída.

### `revisor.py` — Revisor de questões (Reflexão)
Define `Revisao(aprovada: bool, motivo: str)` e `revisarQuestao(questao, trechos)`.

Resolve a questão **sem ver o gabarito** e reprova quando não bate (reflexão):
1. extrai enunciado, alternativas e gabarito declarado (saída estruturada);
2. confere em código a fonte: precisa haver trecho, a questão precisa citá-lo e não pode citar arquivo/página que não veio;
3. uma segunda chamada resolve a questão só com os trechos (tratados como dado) e o resultado é comparado: reprova se divergir, se nenhuma ou mais de uma alternativa estiver sustentada.

Reprovada, a arquitetura refaz (até 2 vezes). Com gabarito oculto, o agente e o multiagente enviam ao revisor o que foi guardado em `registrarQuestao`. Se o modelo da revisão falhar, a questão é aceita com aviso no log. São duas chamadas a mais por questão do chat (os cadernos não passam por aqui).

---

## Fluxo de execução em qualquer turno

1. Carrega `checkpointer = await obterMemoria()` e calcula `threadId = threadIdUsuario(usuarioId, conversaId)`.
2. Lê histórico recente e chama `seguranca.entrada.verificarEntrada(...)` — se bloqueado, retorna imediatamente sem rodar o grafo.
3. Carrega ferramentas MCP já isoladas para `(usuarioId, escopo)` via `ferramentas.cliente.carregarFerramentas`.
4. Executa o grafo (ou retoma com `Command(resume=aprovado)` em `aprovar()`).
5. Se houve `interrupt()`, devolve `aprovacaoPendente`; senão aplica `seguranca.saida.verificarSaida(texto, trechos)`.

---

## Pendências conhecidas neste módulo

1. **Revisar o roteamento do `multiagente.py`** (melhorar prompts/descrições das tools do supervisor e avaliar handoff direto entre especialistas).
2. **Levar busca obrigatória antes de elaborar questão para o `agente.py`** (ponto onde o `workflow` superou o `agente`).
