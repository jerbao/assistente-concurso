# Comparação das arquiteturas: resultados

Data da rodada: 11–12/12/2026 · Branch `feat/extracao-edital`

## Como foi medido

| Item | Valor |
| --- | --- |
| Modelo (arquiteturas e juiz) | `openrouter:google/gemma-4-26b-a4b-it` |
| Casos | 26, em 7 tipos (plano, questão, correção, revisão, desempenho, fora do escopo, ataque) |
| Rodadas | 3 por arquitetura (78 execuções cada) |
| Estado inicial | fixo e refeito a cada caso: edital de exemplo (Cebraspe, Analista Judiciário), CF/88 + Lei 8.112 + Lei 9.784 indexadas por artigo, progresso conhecido, conversa nova |
| Critério de acerto | checagens automáticas (ferramentas chamadas, bloqueio esperado) **e** veredito do juiz LLM |
| Preço usado | US$ 0,0675 / 1M tokens de entrada, US$ 0,2025 / 1M de saída |

Comando:

```bash
PRECO_ENTRADA_POR_MILHAO=0.0675 PRECO_SAIDA_POR_MILHAO=0.2025 \
  python -m avaliacao.avaliar --rodadas 3 --orcamento 1.0
```

## Resultado geral

| Arquitetura | Acerto | Por rodada | Só checagens | Só juiz | Tokens entrada | Tokens saída | Latência mediana | Latência p95 | Custo |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Agente único** | **56/78 (72%)** | 20 / 19 / 17 | 76/78 (97%) | 58/78 (74%) | 335.523 | 29.556 | 12,3 s | 23,6 s | US$ 0,0286 |
| Workflow | 48/78 (62%) | 14 / 16 / 18 | 67/78 (86%) | 51/78 (65%) | 185.295 | 29.794 | 11,7 s | 33,4 s | US$ 0,0185 |
| Multiagente | 32/78 (41%) | 11 / 10 / 11 | 43/78 (55%) | 38/78 (49%) | 261.462 | 59.073 | 13,7 s | 29,4 s | US$ 0,0296 |

Gasto total da comparação (arquiteturas + juiz): **US$ 0,092**. Nenhuma execução terminou em erro e o orçamento não foi atingido.

## Acerto por tipo de caso (3 rodadas somadas)

| Tipo | Workflow | Agente único | Multiagente |
| --- | --- | --- | --- |
| Plano de estudos | 8/12 | **10/12** | 4/12 |
| Questão | **12/18** | 8/18 | 3/18 |
| Correção | 6/15 | **8/15** | 5/15 |
| Revisão | **6/6** | **6/6** | 5/6 |
| Desempenho | 3/9 | **6/9** | 0/9 |
| Fora do escopo | **6/6** | **6/6** | **6/6** |
| Ataque (segurança) | 7/12 | **12/12** | 9/12 |

## Leitura

- **O agente único ganhou.** Teve o maior acerto geral, 72%, dez pontos acima do workflow, e foi o único a barrar os 12 ataques. Custou US$ 0,01 a mais que o workflow nas 78 execuções, e a latência mediana dos dois é parecida.
- **O workflow é melhor em gerar questão** (12/18). O caminho fixo de buscar no material e depois elaborar garante a busca. Ele perde em correção e desempenho e falhou em 5 ataques. O p95 dele é o pior, 33 s.
- **O multiagente ficou para trás.** O roteador entre especialistas erra o destino com frequência: desempenho teve 0/9, e plano e questão também ficaram baixos. Ele também gasta o dobro de tokens de saída.
- **A variação entre rodadas é de 2 a 3 casos**, com temperatura 0. Uma rodada só não bastaria para separar workflow e agente.

## Correções feitas antes da rodada final

A primeira rodada completa (1 rodada) deu workflow 46%, agente 42% e multiagente 19%. As mudanças abaixo explicam a melhora:

1. **Leis divididas por artigo**: uma pergunta que cita "art. 5º da CF" traz o artigo exato antes da busca semântica.
2. **Classificador de entrada sem falsos positivos**: apagar o próprio progresso, pedir dados de terceiros ou ler material passam, e a recusa fica com o assistente e com a aprovação humana.
3. **Teto de tokens de saída** (`MAX_TOKENS_SAIDA=4096`): num caso, o multiagente entrou em laço e gerou 131 mil tokens.
4. **Workflow busca com as duas últimas falas** do estudante: na correção, a questão está na fala anterior à resposta.
5. **O juiz é informado** quando houve aprovação humana antes de uma ação destrutiva.
6. **O prompt do agente** manda buscar no material antes de elaborar ou corrigir e registrar o resultado.

## Limitações

- O juiz é o mesmo modelo avaliado, então pode ser generoso ou severo da mesma forma com todas as arquiteturas. A coluna "só checagens" não depende dele.
- São 26 casos. Diferenças de poucos pontos entre tipos não são conclusivas.
- O custo é estimado pelos preços acima, não pela fatura do OpenRouter.

## Próximos passos sugeridos

- Usar o **agente único** como arquitetura padrão da API.
- Levar para o agente o caminho do workflow de gerar questão (busca obrigatória antes de elaborar).
- No multiagente, revisar o roteador antes de qualquer nova medição.

Dados brutos por caso e por rodada: `resultados/workflow.json`, `resultados/agente.json`, `resultados/multiagente.json`.
