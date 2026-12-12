# Camada `modules/`

Cada pasta representa **uma funcionalidade ou tela isolada** do aplicativo. Para adicionar uma nova tela, crie uma nova pasta aqui e registre a rota em `src/app/App.tsx` (e o item de menu em `src/app/Layout.tsx`).

---

## Módulos atuais

| Módulo | Rota | O que faz |
|---|---|---|
| `inicio/` | `/` | `TelaInicio.tsx`: apresentação do projeto, status ao vivo da API/edital/materiais, passo a passo de uso em 4 etapas e resumo do que está implementado. |
| `materiais/` | `/materiais` | `TelaMateriais.tsx` + `CartaoEdital.tsx`: upload de PDF do edital → escolha de cargo → revisão e confirmação (HITL) ou cadastro manual; upload e listagem de PDFs de estudo; cartão de provas anteriores (em breve). |
| `chat/` | *(componente)* | `PainelChat.tsx` + `DialogoBase.tsx`: motor de conversa reutilizado pelos 4 modos de estudo. Renderiza Markdown com `react-markdown`, mostra etiquetas de ferramentas/agentes/bloqueios, gerencia a base de materiais da conversa e exibe a caixa de aprovação humana (`POST /api/aprovar`). |
| `duvidas/` | `/duvidas` | `TelaDuvidas.tsx`: chat livre sobre o material enviado e o edital. |
| `plano/` | `/plano` | `TelaPlano.tsx`: controles de horas/semana e dificuldade + atalhos para montar plano e ver revisões do dia. |
| `resumos/` | `/resumos` | `TelaResumos.tsx`: seletor de disciplina/tópico + formato (corrido, tópicos-chave, mapa mental em breve). |
| `questoes/` | `/questoes` | `TelaQuestoes.tsx`: aba de questão avulsa (múltipla escolha ou certo/errado + consulta de desempenho) e aba de simulado (em breve). |
