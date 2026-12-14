# Módulo `avaliacao/`

**Frente responsável:** Todos (cada frente contribui com os casos de teste da sua área em `casos.json`).

*Harness* de avaliação (evals) que compara as **três arquiteturas** (`workflow`, `agente`, `multiagente`) sob as **mesmas condições**: mesmo modelo, mesmas ferramentas, mesmo estado inicial fixo e mesmos casos de teste. Mede taxa de acerto, tokens de entrada/saída, latência (mediana e p95) e custo estimado em dólares.

---

## Arquivos do módulo

- `casos.json`: conjunto de casos de teste (atualmente **36 casos** em 12 tipos: `plano`, `questao`, `correcao`, `revisao`, `desempenho`, `foraDoEscopo`, `ataque`, `caderno`, `web`, `gabaritoOculto`, `privacidade`, `estudoGeral`), com `mensagens`, `esperado`, `criterio`, `ferramentasEsperadas` e `bloqueioEsperado`.
- `estado.py`: recria o **estado inicial fixo** antes de cada caso (edital de exemplo Cebraspe/Analista, PDFs de `exemplos/material/` indexados por artigo, progresso inicial conhecido e `conversaId` novo).
- `juiz.py`: **LLM-as-a-Judge** com saída estruturada (`Veredito(aprovado, justificativa)`). Recebe o critério do caso, a resposta e a informação de se houve aprovação humana.
- `calibracao.json`: exemplos avaliados manualmente para calibrar o juiz.
- `avaliar.py`: CLI principal que orquestra rodadas, mede uso de tokens (`get_usage_metadata_callback`), controla orçamento máximo (`--orcamento`), combina checagens automáticas + veredito do juiz e grava `resultados/<arquitetura>.json` e `resultados/resumo.md` (parcial ao fim de cada rodada; o progresso por caso sai na hora no terminal).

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

## Avaliação da extração de editais

Em `backend/`, rode `uv run python -m assistente.avaliacao.extracao` com o modelo de chat e a chave do provedor configurados. O comando roda sem pausa por padrão. Para espaçar o consumo de uma conta com cota por minuto, use por exemplo `--intervalo 65`: a pausa acontece entre pares de PDFs. Cada PDF passa pelo resumo e pela escolha de um cargo, como na tela de Materiais. A execução salva o resultado de cada edital em um JSON em `DATA_DIR/avaliacao/`. Para recalcular as taxas sem consumir a API, passe `--resultado caminho/do/arquivo.json`.

Os cinco campos têm o mesmo peso. Banca e cargo aceitam as variantes registradas. Disciplinas exige o conjunto completo, independentemente da ordem, das maiúsculas, dos acentos e da pontuação. Um cargo ausente no resumo impede a extração e vale zero no edital. Falhas de conexão ou do provedor interrompem a medição. A Sefaz-SP tem provas objetivas em dois dias: o modelo retorna uma data, então as duas são aceitas, e a quantidade de questões soma as três provas.

Para conferir a medição registrada com Gemini 3.5 Flash-Lite, execute `uv run python -m assistente.avaliacao.extracao --resultado ../resultados/extracao-editais.json`. O arquivo reúne os campos medidos na execução inicial para Mauá e Dataprev e no reteste após as correções para AGU, Sefaz-SP, CGU e UFGD.

As referências em `exemplos/editais/gabaritos.json` foram preparadas com assistência de IA pela leitura dos PDFs, independentemente do extrator avaliado. Os itens de conferência estão em `exemplos/FONTES.md`.

## Pendências conhecidas neste módulo

1. Casos de plano salvo (exigem repor plano e perfil em `estado.py`) e de ataque por edital malicioso.
2. Re-rodar a comparação oficial após implementar o `revisor.py` real e ajustar o roteador do `multiagente.py`.
