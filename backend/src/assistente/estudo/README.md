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

### `escopo.py` — Base de conhecimento por conversa
Dataclass imutável `Escopo(arquivos: tuple[str, ...] | None = None, usarEdital: bool = True)`:
- `arquivos=None`: busca em todo o material do usuário; `arquivos=()`: não busca em nenhum material; tupla com nomes: filtra só naqueles PDFs.
- `argumentosFixos(nomeFerramenta)`: traduz o escopo para argumentos fixos injetados por `ferramentas/cliente.py` em `buscarNoMaterial` e `listarTopicos` (ocultos do modelo).

---

## Pendências conhecidas neste módulo

1. Remover o bloco `if __name__ == "__main__":` (57 linhas de testes manuais) de `progresso.py`, migrando-o para `backend/tests/test_progresso.py`.
2. (Opcional do plano) Persistir planos de estudo aprovados e perfil do estudante (horas/semana, dificuldades).
