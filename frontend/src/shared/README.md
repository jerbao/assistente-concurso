# Camada `shared/`

Código **reutilizado por múltiplos módulos** do frontend. Nada aqui deve importar de `modules/` (dependência sempre de sentido único: `modules/ → shared/`).

---

## Pastas

### `api/` — Contrato HTTP tipado com o backend
- `schema.d.ts`: **gerado automaticamente** a partir do `/openapi.json` do FastAPI via `make gen-api`. Não edite à mão.
- `tipos.ts`: aliases legíveis dos schemas (`Edital`, `Disciplina`, `ItemMaterial`, `RespostaChat`, `AprovacaoPendente`, etc.).
- `cliente.ts`: instância `openapi-fetch` (`clienteApi`) apontando para `/api`, função `enviarPdf` (multipart/form-data), timeouts (`TIMEOUT_CONSULTA_MS`, `TIMEOUT_CHAT_MS`, `TIMEOUT_EXTRACAO_MS`) e header `X-Usuario`.
- `hooks.ts`: hooks **TanStack Query** (`useEdital`, `useMateriais`) com cache por usuário.

### `components/` — Componentes visuais genéricos
- `Icone.tsx`: 29 ícones SVG inline (`NomeIcone`).
- `UI.tsx`: `Botao` (com estado `ocupado`), `Alerta`, `CabecalhoTela`, `TopoCartao`, `Segmentado` e `SeletorArquivos` (drag-and-drop de PDFs).
- `SeletorTopico.tsx`: seletor de disciplina/tópico do edital (ou campo livre quando ainda não há edital) + helper `textoAssunto`.

### `lib/` — Utilitários e persistência local
- `usuario.ts`: leitura e gravação do usuário de teste no `localStorage` (`meuEdital:usuario`).
- `conversas.ts`: tipos (`ModoId`, `BaseConversa`, `MensagemChat`, `FioConversa`), persistência de conversas no `localStorage` (até 200 mensagens por modo/usuário) e `resumoBase`.
- `datas.ts`: `diasAte` (contagem regressiva para a prova) e `formatarData` (ISO → `dd/mm/aaaa`).

### `styles/`
- `estilo.css`: folha de estilos global compartilhada por todas as telas.
