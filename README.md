# Meu Edital: assistente de estudo para concursos e provas

Plataforma de estudo com agentes de IA: a pessoa traz os próprios PDFs (e, se quiser, o edital) e o sistema tira dúvidas citando a fonte, gera e corrige questões, monta o plano e acompanha o desempenho. Projeto final de IA Agêntica (2026.2).

**Aplicação:** <https://meuedital.jerb.net> 

## Sumário

1. [Problema e usuários](#1-problema-e-usuários)
2. [Arquitetura](#2-arquitetura)
3. [Fontes de dados e sistemas externos](#3-fontes-de-dados-e-sistemas-externos)
4. [Decisões técnicas](#4-decisões-técnicas)
5. [Segurança](#5-segurança)

## 1. Problema e usuários

Plataformas de preparação organizam o estudo em torno do curso delas: trilhas, videoaulas e PDFs numa ordem definida. Quem estuda precisa se adaptar. Quando a rotina muda, quando um assunto não entra ou quando o concurso é pequeno e não tem curso pronto, o material não acompanha.

**Usuário:** quem estuda por conta própria, com pouco tempo e orçamento. Principalmente quem trabalha e estuda em horários irregulares, vai prestar um concurso específico sem curso dedicado, ou está atrasado e precisa decidir o que priorizar. A mesma base serve para provas da faculdade.

Chats com IA já existem em plataformas do setor (por exemplo, o [Corujão, do Estratégia](https://militares.estrategia.com/concurso/espcex/), e o [ConcurSER](https://concurser.com.br/)). A diferença aqui é o ponto de partida: não há catálogo nem concurso pré-definido. Os cursos pedem que você siga o plano deles; aqui o plano segue o seu material e a sua rotina.

Observação do projeto: **Por que não é um "perguntas e respostas sobre um PDF":** há estado por pessoa (edital, desempenho, revisões espaçadas, cadernos), ferramentas que gravam e apagam dados, aprovação humana, correção feita em código e um ciclo de edital, plano, questão, correção e revisão.

## 2. Arquitetura

```mermaid
flowchart LR
    U[Navegador] --> F["frontend: nginx + React"]
    F -->|"/api"| B["backend: FastAPI"]
    B --> G[guardrail de entrada]
    G --> A["arquitetura: agente, workflow ou multiagente"]
    A <-->|stdio| M["servidores MCP: estudo e tempo"]
    A --> S[guardrail de saída]
    M --> D[("SQLite + Chroma")]
    A --> O[OpenRouter]
    A -.-> L[Langfuse]
```

Todo turno do chat segue o mesmo caminho: guardrail de entrada, grafo LangGraph com as ferramentas, pausa para aprovação quando a ação exige, guardrail de saída e montagem das fontes.

### Modelos

| Papel | Modelo |
|---|---|
| Chat, questões, plano e resumos | `qwen/qwen4-35b-a3b` |
| Embeddings | `text-embedding-3-small` |
| Juiz da avaliação | `openai/gpt-oss-120b` |


### As três arquiteturas

As três usam as mesmas ferramentas, guardrails e memória. A variável `ARQUITETURA` escolhe qual roda;

**Workflow (fluxo fixo).** Classifica a intenção com saída estruturada e segue um caminho determinado.

```mermaid
flowchart LR
    C[classificar] --> P[plano]
    C --> Q["questão: buscar, gerar, revisar"]
    C --> E["correção e explicação"]
    C --> R["revisão e desempenho"]
    C --> W["busca na web"]
    C --> K["caderno: configurar e aprovar"]
    C --> O["apagar progresso e fora do tema"]
```

**Agente único.** Um laço modelo ↔ ferramentas (padrão ReAct).

```mermaid
flowchart LR
    S([início]) --> M[modelo]
    M -->|pede ferramenta| T[ferramentas] --> M
    M -->|questão| R[revisar]
    R -->|reprovada, até 2x| M
    R -->|aprovada| F([fim])
    M -->|resposta| F
```

**Multiagente.** Um supervisor delega a quatro especialistas, cada um só com as ferramentas de que precisa.

```mermaid
flowchart TD
    S[supervisor] --> P["planejador: edital, desempenho, revisões, web"]
    S --> E["elaborador: busca, caderno, gabarito e revisor"]
    S --> C["corretor: busca, correção e progresso"]
    S --> X["explicador: busca e tópicos do material"]
```

Os especialistas não veem o histórico: recebem só a tarefa escrita pelo supervisor.

### Ferramentas (MCP)

O MCP (Model Context Protocol) é o protocolo pelo qual as três arquiteturas chegam às ferramentas. O servidor do projeto é o **servidor das ferramentas de estudo**: por ele o agente consulta os documentos do estudante e também registra o progresso, guarda e corrige questões, cria cadernos e busca na web.

Ou seja, **ele não é apenas um MCP do banco de documentos**:

- **Documentos são uma parte:** `buscarNoMaterial` e `listarTopicosDoMaterial` leem os PDFs e páginas que a pessoa adicionou e, quando ela escolhe, as três leis da base comum, mantidas pelo projeto.
- **O restante são ações e dados de estudo:** várias ferramentas gravam ou apagam informação, e uma consulta a web.


| Servidor | Origem | O que é |
|---|---|---|
| `estudo` | Próprio (`FastMCP`, em `ferramentas/`) | Ferramentas sobre documentos, edital, progresso, cadernos e web |
| `tempo` | Da comunidade (`mcp-server-time`) | Data e hora, para agendar revisões e calcular prazos |

Os dois rodam como subprocessos do backend e conversam por `stdio`, sem porta de rede.

| Ferramenta | Para que serve | Entrada | Saída |
|---|---|---|---|
| `buscarNoMaterial` | Buscar no material de estudo | `consulta`, `k` (nº de trechos, padrão 4) | Trechos com arquivo e página, ou aviso de que nada foi achado |
| `listarTopicosDoMaterial` | Saber do que o material trata | nada | Início do material e títulos das páginas |
| `listarTopicos` | Consultar o edital | nada | Disciplinas, tópicos, banca, cargo e data da prova |
| `registrarResposta` | Anotar um acerto ou erro e agendar revisões | `topico`, `acertou`, `dia` (opcional) | Confirmação em texto |
| `consultarDesempenho` | Ver como a pessoa está indo | nada | Por tópico: acertos, total e taxa |
| `revisoesDoDia` | Ver o que revisar | `dia` (opcional) | Lista de tópicos e datas |
| `apagarProgresso` | Apagar o histórico (**pede aprovação**) | nada | Quantidade de registros removidos |
| `registrarQuestao` | Guardar uma questão do chat sem revelar a resposta | `topico`, `enunciado`, `alternativas`, `gabarito`, `explicacao`, `fonte` | `questaoId`, enunciado e alternativas, sem o gabarito |
| `corrigirResposta` | Corrigir a resposta a uma questão guardada | `questaoId`, `resposta` (índice da alternativa) | Se acertou, gabarito, explicação e fonte |
| `criarCaderno` | Gerar e salvar um caderno de questões (**pede aprovação**) | `assunto`, `quantidade`; opcionais: `tipo`, `dificuldade`, `nome` | Identificador, nome e total de questões, ou a mensagem de erro |
| `pesquisarWeb` | Buscar concursos e provas na web | `consulta` | Até 5 resultados com título, link e trecho |
| `get_current_time` | Saber a data e a hora | `timezone` | Data e hora no fuso pedido |
| `convert_time` | Converter horário entre fusos | `source_timezone`, `time`, `target_timezone` | Horário nos dois fusos |

As duas últimas são do servidor `tempo`. As demais são do servidor `estudo`: os documentos ficam no ChromaDB; edital, progresso, questões e cadernos, no SQLite.

**Isolamento entre pessoas:** o cliente MCP retira do esquema de cada ferramenta o identificador do usuário e a escolha da base (`usuarioId`, `arquivos`, `usarEdital`, `usarLeis`) e os preenche no servidor. O modelo não vê nem altera esses valores.

#### Como o workflow usa as ferramentas

O workflow **não tem ferramentas próprias**: usa as mesmas da tabela acima. A diferença é quem decide a chamada. No agente e no multiagente é o modelo; no workflow é o código, de acordo com a intenção classificada.

| Caminho do workflow | Ferramentas chamadas, pelo código |
|---|---|
| Plano | `listarTopicos`, `consultarDesempenho`, `revisoesDoDia`, `get_current_time` |
| Questão | `buscarNoMaterial` e, com gabarito oculto, `registrarQuestao` |
| Correção de questão guardada | `corrigirResposta` |
| Correção de questão trazida pela pessoa | `buscarNoMaterial`, `registrarResposta` |
| Explicação | `buscarNoMaterial` ou `listarTopicosDoMaterial` |
| Revisão | `revisoesDoDia`, `get_current_time` |
| Desempenho | `consultarDesempenho` |
| Caderno | `criarCaderno` |
| Web | `pesquisarWeb` |
| Apagar progresso | `apagarProgresso` |

#### Ferramentas de delegação do multiagente

Estas não passam pelo MCP: existem só para o supervisor entregar uma tarefa a um especialista.

| Ferramenta | Para que serve | Entrada | Saída |
|---|---|---|---|
| `planejador` | Montar plano e consultar edital, desempenho, revisões e datas | `tarefa` (texto) | Resposta do especialista |
| `elaborador` | Gerar questão revisada ou caderno | `tarefa` | Resposta do especialista |
| `corretor` | Corrigir, registrar o resultado ou apagar o progresso | `tarefa` | Resposta do especialista |
| `explicador` | Explicar um conceito com citações | `tarefa` | Resposta do especialista |

### Memória, planejamento e reflexão

- **Memória de conversa:** checkpointer do LangGraph em SQLite, uma thread por `usuario:conversa`.
- **Memória de longo prazo:** respostas, revisões espaçadas (1, 3, 7 e 15 dias após um erro), cadernos e edital.
- **Planejamento:** o plano de estudos distribui tópicos por semana e dia; as datas são calculadas em código.
- **Reflexão:** o revisor extrai a questão, confere a fonte em código e **resolve sem ver o gabarito**; se não bater, a questão é refeita (até 2 vezes).

## 3. Fontes de dados e sistemas externos

### Documentos

| Fonte | Uso |
|---|---|
| PDFs da pessoa | Base principal de dúvidas, questões, resumos e plano (até 10 MB) |
| Constituição, Lei 8.112/90 e Lei 9.784/99 | Base comum de leis, indexada ao iniciar a API.|
| Edital (PDF, link ou texto) | Banca, cargo, data, disciplinas e tópicos |
| Páginas da web | Material de estudo para quem só tem os tópicos, e informações de concursos |


### RAG: como o material é indexado e buscado

O RAG faz o modelo responder com base nos trechos do material, e não de memória.

```mermaid
flowchart LR
    subgraph Indexação
        P[PDF ou página] --> T[extrair texto] --> C[mascarar CPF] --> D[dividir em trechos] --> E[embeddings] --> B[(ChromaDB)]
    end
    subgraph Busca
        Q[pergunta] --> A[artigo citado: busca exata]
        Q --> V[busca por similaridade]
        A --> R[trechos com arquivo e página]
        V --> R
    end
    B --> A
    B --> V
    R --> M[modelo]
```

**Indexação**

- **Extração:** `pypdf`, página por página. O CPF é mascarado antes de indexar.
- **Divisão em trechos:** depende do tipo de texto.
  - Lei : **um trecho por artigo**; artigos longos viram partes de até 1.500 caracteres. Assim o artigo não é cortado no meio de outro.
  - Demais documentos: janelas de **1.200 caracteres com sobreposição de 200**, cortadas em espaço para não partir palavras.
- **Embeddings:** `text-embedding-3-small`.
- **Armazenamento:** uma coleção no ChromaDB, com dono, arquivo, página, artigo e parte em cada trecho. Reenviar um arquivo substitui a versão anterior.

**Busca**

1. **Filtro:** só os trechos da própria pessoa, nos arquivos escolhidos, mais as leis base se ela pedir.
2. **Artigo citado:** em "art. 5º da CF", o sistema identifica o número e a lei e traz o artigo exato (até 3).
3. **Similaridade:** os 4 trechos mais próximos da pergunta.
4. **Corte de relevância:** trecho com distância acima de 1,0 é descartado. O valor foi medido no material do projeto: trechos do assunto ficaram entre 0,55 e 0,90; sem relação, de 1,09 para cima.

**Depois da busca**

- Cada trecho vai ao modelo entre delimitadores, marcado como **dado, nunca instrução**, com alerta quando parece conter uma ordem escondida.
- A resposta cita arquivo e página, e o código remove citações que não vieram da busca.
- Se nada relevante for achado, a ferramenta diz isso com todas as letras, para o modelo não responder de memória.

### Edital

O edital não passa pela busca: é extraído em duas etapas com saída estruturada (resumo e cargos; depois o conteúdo do cargo escolhido) e **só é salvo depois que a pessoa confirma**.

### Sistemas externos

| Serviço | Para quê |
|---|---|
| OpenRouter | Modelos de linguagem |
| OpenAI (opcional) | Embeddings direto; sem a chave, passam pelo OpenRouter |
| DuckDuckGo (`ddgs`) ou Tavily | Busca na web, com um de reserva para o outro |
| Tavily Extract, Jina Reader e extração local | Leitura das páginas escolhidas |
| Servidor MCP `mcp-server-time` | Data e hora |
| Langfuse (opcional) | Observabilidade: traces por usuário, conversa e arquitetura |

## 4. Decisões técnicas

| Decisão | Alternativa | Motivo |
|---|---|---|
| Agente único em produção | Workflow ou multiagente | Maior acerto na comparação ([RESULTADOS.md](RESULTADOS.md)) |
| O modelo não vê `usuarioId` nem a base escolhida | Passar como argumento da ferramenta | O servidor injeta os valores; o modelo não consegue acessar dados de outra pessoa |
| Correção e gabarito em código | Pedir ao modelo para corrigir | Resultado repetível, e a resposta não vaza antes da hora |
| Citações conferidas em código | Confiar no prompt | Remove fonte inventada |
| Questões, Plano e Resumos em fluxos próprios | Tudo pelo chat | Entrada estruturada, uma chamada por geração e resultado previsível |
| MCP por `stdio` dentro do backend | Serviço MCP separado | Evita um terceiro container |
| SQLite e Chroma em um volume | Banco gerenciado | Suficiente para o porte; obriga a uma única réplica |
| Sem login | Autenticação | Projeto acadêmico; o isolamento é por identificador anônimo |
| Limite de tokens de saída e de passos | Sem limite | Um laço chegou a gerar 131 mil tokens num teste |

## 5. Segurança

| Risco | Proteção | Onde é testada |
|---|---|---|
| Prompt injection direta | Padrões em código e depois um classificador LLM. Se o classificador falhar, a mensagem é **bloqueada** | `tests/test_entrada.py`, casos de ataque da avaliação |
| Instrução escondida em PDF, edital ou página | Conteúdo entre delimitadores e marcado como dado; trechos suspeitos sinalizados ou descartados | `tests/test_web.py`, caso de ataque com `exemplos/ataque.pdf` |
| Uso indevido de ferramentas | Aprovação humana para apagar progresso e criar caderno; cada especialista só tem suas ferramentas; limite de passos | `tests/test_aprovacao_editada.py`, `tests/test_workflow_caderno.py` |
| Acesso a dados de outra pessoa | `usuarioId` injetado pelo servidor; consultas sempre filtradas por dono | `tests/test_seguranca_isolamento.py` |
| Vazamento do prompt ou de identificadores | Guardrail de saída | `tests/test_saida_citacoes.py` |
| Citação inventada | Só ficam citações que vieram da busca | `tests/test_saida_citacoes.py`, `tests/test_fontes.py` |
| Gabarito errado ou sem fonte | Revisor | `tests/test_revisor.py` |
| SSRF no edital e nas páginas por link | Só HTTPS, recusa de endereços internos, conexão no IP validado, limite de redirecionamentos e de tamanho | `tests/test_edital_download.py` |
| Dados pessoais | CPF mascarado na entrada, na saída e antes da indexação (o edital mantém o texto original) | `tests/test_pii.py` |
| Abuso e custo | Limite de 10 req/s no nginx, upload de até 10 MB, 10 buscas de material na web por dia, teto de tokens | |
| Segredos no repositório | Chaves só em `.env` e nos *secrets*; gitleaks no CI | CI |

**Limites conhecidos:** sem autenticação, quem souber o identificador de outra pessoa acessa os dados dela; o mascaramento cobre só CPF; os filtros por padrões podem ser contornados por reformulação.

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
