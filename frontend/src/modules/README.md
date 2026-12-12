# Camada `modules/`

Cada pasta representa **uma funcionalidade ou tela isolada** do aplicativo. Para adicionar uma nova tela, crie uma nova pasta aqui e registre a rota em `src/app/App.tsx` (e o item de menu em `src/app/Layout.tsx`).

---

## Módulos atuais

| Módulo | Rota | O que faz |
|---|---|---|
| `inicio/` | `/` | `TelaInicio.tsx`: apresentação do projeto, status ao vivo da API/edital/materiais, passo a passo de uso em 4 etapas e resumo do que está implementado. |
| `materiais/` | `/materiais` | `TelaMateriais.tsx` + `CartaoEdital.tsx`: upload de PDF do edital → escolha de cargo → revisão e confirmação (HITL) ou cadastro manual; upload e listagem de PDFs de estudo; cartão de provas anteriores (em breve). |
| `chat/` | *(componente)* | `PainelChat.tsx` + `DialogoBase.tsx` + `MensagemChat.tsx`: motor de conversa em balões, usado em Dúvidas. Renderiza Markdown com `react-markdown`, mostra etiquetas de ferramentas/agentes/bloqueios, gerencia a base de materiais da conversa e exibe a caixa de aprovação humana (`POST /api/aprovar`). |
| `duvidas/` | `/duvidas` | `TelaDuvidas.tsx`: chat livre sobre o material enviado e o edital. |
| `plano/` | `/plano` | `TelaPlano.tsx` mostra o plano guardado (`VistaPlano.tsx`: semanas, dias, itens marcáveis, revisões e dicas) ou o fluxo `NovoPlano.tsx` (base → ritmo → gerando, `POST /api/plano`). Plano e itens feitos ficam no navegador (`plano.ts`). |
| `resumos/` | `/resumos/*` | Lista (`ListaResumos.tsx`), fluxo `NovoResumo.tsx` (base → assunto e estilo → gerando, `POST /api/resumos`) e `VistaResumo.tsx` (seções com fontes, copiar, apagar). Até 30 resumos no navegador (`resumos.ts`). |
| `questoes/` | `/questoes/*` | Cadernos de questões: lista, fluxo `NovoCaderno.tsx` (base → configurar → gerando) e `TelaCaderno.tsx` (prova, desempenho, gerar mais). |
