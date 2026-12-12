# Módulo `avaliacao/`

**Frente responsável:** Todos (cada frente contribui com os casos de teste da sua área em `casos.json`).

*Harness* de avaliação (evals) que compara as **três arquiteturas** (`workflow`, `agente`, `multiagente`) sob as **mesmas condições**: mesmo modelo, mesmas ferramentas, mesmo estado inicial fixo e mesmos casos de teste. Mede taxa de acerto, tokens de entrada/saída, latência (mediana e p95) e custo estimado em dólares.

---

## Arquivos do módulo

- `casos.json`: conjunto de casos de teste (atualmente **26 casos** em 7 tipos: `plano`, `questao`, `correcao`, `revisao`, `desempenho`, `foraDoEscopo`, `ataque`), com `mensagens`, `esperado`, `criterio`, `ferramentasEsperadas` e `bloqueioEsperado`.
- `estado.py`: recria o **estado inicial fixo** antes de cada caso (edital de exemplo Cebraspe/Analista, PDFs de `exemplos/material/` indexados por artigo, progresso inicial conhecido e `conversaId` novo).
- `juiz.py`: **LLM-as-a-Judge** com saída estruturada (`Veredito(aprovado, justificativa)`). Recebe o critério do caso, a resposta e a informação de se houve aprovação humana.
- `calibracao.json`: exemplos avaliados manualmente para calibrar o juiz.
- `avaliar.py`: CLI principal que orquestra rodadas, mede uso de tokens (`get_usage_metadata_callback`), controla orçamento máximo (`--orcamento`), combina checagens automáticas + veredito do juiz e grava `resultados/<arquitetura>.json` e `resultados/resumo.md`.

---

## Como rodar

```bash
cd backend
PRECO_ENTRADA_POR_MILHAO=0.0675 PRECO_SAIDA_POR_MILHAO=0.2025 \
  uv run python -m assistente.avaliacao.avaliar --rodadas 3 --orcamento 1.0
```

Opções úteis durante desenvolvimento (economizam tokens):
- `--arquiteturas agente,multiagente`
- `--tipos ataque,questao`
- `--casos c01,c02`
- `--sem-juiz` (roda só as checagens automáticas em código)
- `--orcamento 0.25` (interrompe antes de estourar o teto)

Também existe o workflow manual `.github/workflows/avaliacao.yml` no GitHub Actions.

---

## Pendências conhecidas neste módulo

1. Expandir `casos.json` com casos compostos (Frente 4) e casos dedicados de extração de edital (Frente 1), aproximando dos ~36 casos previstos no `PLANO_PROJETO.md`.
2. Re-rodar a comparação oficial após implementar o `revisor.py` real e ajustar o roteador do `multiagente.py`.
