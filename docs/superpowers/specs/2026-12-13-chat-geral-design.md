# Chatbot geral da plataforma (issue #71)

## Por quê
Hoje o chat só tira dúvidas. O estudante quer um assistente único que tire dúvida com fonte e também acione funcionalidades da plataforma, começando por "gere um caderno com N questões".

## Objetivos
- Tela **Assistente** (`/assistente`) no lugar de Dúvidas. `/duvidas` redireciona para lá, preservando `?pergunta=`.
- Escolher a base (materiais/edital) como hoje.
- Tirar dúvida com fonte (comportamento atual).
- Pedir um caderno: o chat pergunta o que falta (assunto/tópicos, quantidade, tipo, dificuldade), pede confirmação e então gera. Ao terminar, mostra um card que abre `/questoes/:id`.

## Fora do escopo
Gaveta global; resumo e plano pelo chat; edição de caderno pelo chat.

## Anti-objetivos
- Gerar sem confirmação explícita, porque gasta crédito.
- Expor `usuarioId` ou o escopo ao modelo.
- Ferramentas diferentes entre as três arquiteturas.

## Abordagens
1. **Confirmação só no prompt**: barata, mas depende do modelo.
2. **Confirmação em código (escolhida)**: `criarCaderno` entra em `FERRAMENTAS_COM_APROVACAO`. O grafo pausa e a caixa Aprovar/Recusar mostra o resumo da configuração. O prompt pede os campos que faltam.
3. Formulário embutido no chat: mais UI e menos conversa. Fica para depois.

## Desenho
- **MCP**: `ferramentas/grupos/cadernos.py` com `criarCaderno(usuarioId, assunto, quantidade, tipo, dificuldade, arquivos, usarEdital)`.
  - Reaproveita `questoes.gerarQuestoes` e `cadernos.criarCaderno`.
  - `quantidade` vai de 1 a 30 (`QUANTIDADE_MAXIMA`); a divisão em lotes de 10 já existe.
  - `arquivos` e `usarEdital` são injetados por `Escopo.argumentosFixos`.
  - Devolve JSON `{"caderno": {id, nome, total}}` ou uma mensagem de erro.
- **Resposta**: `cartoes: list[dict]`, extraídos das `ToolMessage` de `criarCaderno` do turno (`base.extrairCartoes`). Entram também em `RespostaChat` (`Cartao{tipo: "caderno", id, titulo, total}`).
- **Agente**: o prompt ganha a regra de perguntar o que falta, sugerir tópicos do edital (`listarTopicos`) e chamar `criarCaderno` só com tudo definido. A aprovação fica com o código.
- **Multiagente**: `criarCaderno` vai para o elaborador; o prompt do supervisor menciona cadernos.
- **Workflow**: nova categoria `caderno`. Uma extração estruturada da configuração a partir das mensagens recentes; se faltar algo, pergunta; se estiver completo, chama a ferramenta sob aprovação.
- **Frontend**:
  - `TelaAssistente` substitui `TelaDuvidas`; modo `duvidas` reaproveitado para não perder conversas.
  - `MensagemChat` renderiza `CartaoCaderno` com link.
  - A caixa de aprovação mostra o resumo legível para `criarCaderno`.
  - `TIMEOUT_CHAT_MS` passa para 300 s; o nginx já está em 330 s.

## Deixado ao implementador
Textos, estilo do card (segue `chat.css`), nomes internos.

## Mudanças depois dos testes com o usuário
- **Tela renomeada para "Assistente"** (`/assistente`; `/duvidas` redireciona mantendo a query).
- **Confirmação por formulário:** o assistente não pergunta a configuração em texto. Ele chama `criarCaderno` com o que o estudante disse (padrões: 10 questões, múltipla escolha, médio) e o chat abre, dentro da conversa, o formulário da tela Questões já preenchido. `/aprovar` aceita `argumentos` editados; só os campos visíveis da ferramenta valem (`seguranca/aprovacao.argumentosAprovados`).
- **Assunto descritivo:** prompts e descrição da ferramenta pedem frase com os termos do material; o workflow extrai a configuração vendo também a última resposta do assistente ("sobre esse assunto").
- **Busca por termo:** sem trecho semântico e com consulta de 1 a 3 palavras, a busca usa os trechos que contêm os termos (`material.buscarPorTermo`). Embedding de palavra solta ficava na faixa de assunto sem relação.
- **Texto pós-aprovação vem do card** (`concluirAprovacao`), não do modelo, que não conhece a configuração ajustada.
- **Tópicos do material:** nova ferramenta `listarTopicosDoMaterial` (início da 1ª página + títulos de página), nas três arquiteturas.
- **Citações de PDF com espaço no nome** deixaram de ser removidas pelo guarda de saída.
- **Tabelas em Markdown** renderizam no chat (`remark-gfm`).
- **Raciocínio desligado em plano e resumo** (`RACIOCINIO_PLANO_RESUMO=false`): o Qwen gastava toda a cota de saída pensando e não devolvia nada.
