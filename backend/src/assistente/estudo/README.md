# Módulo `estudo/`

**Frente responsável:** Frente 2 (Ferramentas, MCP, banco e memória).

Guarda a lógica de domínio do acompanhamento de estudo: **registro de respostas, revisão espaçada, desempenho por tópico** e o **escopo de materiais** selecionado pelo aluno em cada conversa.

---

## Arquivos do módulo

### `progresso.py` — Progresso e revisão espaçada (SQLite)
Usa `DATA_DIR/estudo.db` com duas tabelas (`respostas` e `revisoes`), sempre filtradas por `usuarioId`:
- `registrarResposta(usuarioId, topico, acertou, dia)`:
  - Grava a resposta.
  - Se `acertou=False`: agenda 4 revisões espaçadas em `+1, +3, +7 e +15` dias (`INTERVALOS_REVISAO`).
  - Se `acertou=True`: marca como feitas (`feita=1`) as revisões pendentes daquele tópico com `dia <= data`.
- `desempenhoPorTopico(usuarioId)`: agrupa por tópico e devolve `{"topico", "acertos", "total", "taxa"}`.
- `revisoesPendentes(usuarioId, dia)`: lista revisões não feitas com `dia <= data`.
- `apagarProgresso(usuarioId)`: remove todas as respostas e revisões do usuário e devolve o total removido.

### `questoes.py` — Prova gerada a partir do material
`gerarQuestoes(usuarioId, configuracao, arquivos, usarEdital)` faz **uma** busca (`material.buscarTrechos`, só nos arquivos da base) e **uma** chamada ao modelo com saída estruturada (`LoteQuestoes`). Devolve `ProvaGerada` com até 10 questões: enunciado, alternativas, gabarito (índice), dica, resolução e fontes.
- Fonte que não veio da busca é descartada; questão sem fonte válida ou com gabarito fora das alternativas sai da prova.
- Com o edital na base, a banca entra como estilo das questões.
- Sem trechos, ou falha da busca ou do modelo: `ErroQuestoes` com mensagem para o aluno (a rota devolve 422).
- `evitar`: enunciados já feitos no caderno entram no pedido (neutralizados) para o modelo não repetir.

### `cadernos.py` — Cadernos de questões (SQLite `estudo.db`)
Tabelas `cadernos` e `questoes_caderno`, sempre filtradas por `usuarioId`. `criarCaderno`, `adicionarQuestoes` (limite de 200 por caderno), `listarCadernos`, `carregarCaderno`, `enunciados`, `responder` (corrige no servidor; a resposta só grava se a questão ainda estiver em branco), `renomearCaderno` e `apagarCaderno`.
- Dica, resolução e correção não chamam o modelo: tudo vem pronto na geração.
- O navegador não recebe gabarito, dica nem resolução de questão em branco (`ocultarGabarito`): o gabarito vem na correção e dica e resolução em `GET .../dica` e `GET .../resolucao`, quando o aluno pede.

### `gabarito.py` — Questões do chat com gabarito oculto (SQLite `estudo.db`)
Tabela `questoes_chat`, sempre filtrada por `usuarioId`. `registrarQuestao` guarda gabarito, explicação e fonte e devolve só `questaoId`, enunciado e alternativas; `corrigirResposta` compara em código, trava a questão, registra no progresso e devolve o resultado. Questão trazida pela própria pessoa continua indo direto para `progresso.registrarResposta`.

### `geracao.py` — Peças comuns das gerações estruturadas
`buscarOuErro` (busca no material com erro amigável quando falha ou não acha nada) e `chamarEstruturado` (uma chamada com saída estruturada; erro vira `ErroGeracao`).

### `resumos.py` — Resumo em seções com fonte
`gerarResumo(usuarioId, configuracao, arquivos)`: uma busca (12 trechos) e uma chamada ao modelo. Estilos `esquematico`, `topicos` e `detalhado`.
- Só fica a seção com fonte que veio da busca; citações `[arquivo.pdf, p. N]` que o modelo deixa no texto saem do conteúdo e, se forem válidas, entram nas fontes.
- `\n` escapado vira quebra de linha e o prefixo "Resumo:" sai do título.

### `plano.py` — Plano de estudos por semana e dia
`gerarPlano(usuarioId, configuracao, arquivos, usarEdital)`: uma chamada ao modelo, sem busca vetorial.
- Tópicos: disciplinas e tópicos do edital (quando ele está na base) ou os títulos de página dos PDFs (`material.titulosDosArquivos`, lidos do índice, sem modelo), com o nome do arquivo na frente.
- Data da prova: a informada, ou a do edital. Sem data, 4 semanas; com data, até 8 semanas. Data no passado é recusada antes do modelo.
- O modelo devolve uma lista plana de itens (`semana`, `dia`, `topico`, `atividade`, `minutos`); as datas de cada dia são calculadas aqui, e dia depois da prova sai do plano.
- Revisões pendentes (`progresso.revisoesPendentes`) entram no pedido e no resultado, uma por tópico.

### `escopo.py` — Base de conhecimento por conversa
Dataclass imutável `Escopo(arquivos: tuple[str, ...] | None = None, usarEdital: bool = True)`:
- `arquivos=None`: busca em todo o material do usuário; `arquivos=()`: não busca em nenhum material; tupla com nomes: filtra só naqueles PDFs.
- `argumentosFixos(nomeFerramenta)`: traduz o escopo para argumentos fixos injetados por `ferramentas/cliente.py` em `buscarNoMaterial` e `listarTopicos` (ocultos do modelo).

---

## Pendências conhecidas neste módulo

1. Resumos e plano ficam só no navegador; guardar no servidor permitiria abrir em outro aparelho.
