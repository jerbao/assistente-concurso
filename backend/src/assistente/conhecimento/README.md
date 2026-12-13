# Módulo `conhecimento/`

**Frente responsável:** Frente 1 (Ingestão e RAG).

Cuida de toda a entrada, estruturação, indexação e busca de documentos: **editais** (PDF → extração estruturada em 2 etapas + confirmação humana + cadastro manual) e **materiais de estudo** (PDFs de leis divididos por artigo ou apostilas em janelas fixas, indexados no ChromaDB).

---

## Arquivos do módulo

### `material.py` — Indexação e busca híbrida de PDFs (RAG)
- `indexarPdf(usuarioId, caminho, nome)`: lê o PDF com `pypdf`, decide automaticamente entre corte por artigo (`leis.dividirPorArtigo`) ou janelas de `1200` caracteres (`SOBREPOSICAO = 200`), gera embeddings via `infra.config.criarEmbeddings()` e faz `upsert` no ChromaDB (`DATA_DIR/chroma`, coleção `material`). Reenvios do mesmo arquivo substituem a versão anterior.
- `listarArquivos(usuarioId)`: retorna lista de `{"arquivo", "trechos"}` do usuário.
- `buscarTrechos(usuarioId, consulta, k=4, arquivos=None)`:
  1. Busca nos PDFs do usuário selecionados. Com `usarLeis=true`, inclui as três leis oficiais, indexadas em segundo plano no início da API.
  2. Faz **busca exata por artigo citado** (`buscarArtigosCitados`, até 3 artigos) antes da busca vetorial.
  3. Complementa com busca semântica no ChromaDB e deduplica preservando os exatos no topo.

### `leis.py` — Parser de leis brasileiras
- `dividirPorArtigo(paginas)`: detecta se o PDF parece lei (`>= 10` ocorrências de `Art.`). Divide um trecho por artigo (quebrando artigos longos em partes de até `1500` chars) preservando o número da página de início.
- `extrairReferencias(consulta)`: extrai números de artigos (`art. 5º`, `arts. 10 e 11`) e identifica a lei (`Lei 8.112`, `CF/88`, `CRFB`).
- `arquivoDaLei(arquivo, lei)`: cruza a lei citada com o nome do arquivo indexado.

### `edital/` — Pacote de extração e persistência de editais
- `modelos.py`: schemas Pydantic (`Edital`, `Disciplina`, `Modulo`, `ResumoEdital`, `ResultadoExtracao`, `ErroExtracao`).
- `leitura.py`: lê PDF, ignora sumário e localiza páginas gerais + anexo de conteúdo programático.
- `extracao.py`: extração em 2 etapas com saída estruturada (`extrairResumo` → cargos/banca/data; `extrairCargo` → disciplinas e tópicos do cargo escolhido). Delimita o texto com `<<<EDITAL ... EDITAL>>>` e descarta tópicos que disparem `seguranca.material.contemInjecao`.
- `repositorio.py`: salva/carrega `editais` e `rascunhos_edital` em `DATA_DIR/estudo.db` (SQLite), indexados por `usuarioId`. Confirmar o edital apaga o rascunho.
- `download.py`: `baixarPdf(url)` baixa o PDF de um link do usuário com proteção contra SSRF: só `https` na porta 443, sem credenciais, recusa endereços locais/privados/reservados (inclusive `169.254.169.254`) e **conecta no IP já validado** (com `Host` e SNI originais, contra DNS rebinding). No máximo 3 redirecionamentos (cada destino é revalidado), 15 s no total, 10 MB lidos em pedaços e conteúdo começando com `%PDF`. Erros viram `ErroDownload` com o status HTTP. `baixarPagina(url)` usa as mesmas regras para HTML (reserva local de `paginas.py`). Chamados só pelas rotas `POST /edital/url` e `POST /material/web`, nunca por uma ferramenta do agente.
- `manual.py`: plano B — interpreta texto livre (`Nome (questões): tópico 1; tópico 2`, uma disciplina por linha).
- `exemplo.py`: `EDITAL_EXEMPLO` usado nos testes e no estado fixo da avaliação.

### `web.py` — Busca na web (edital e informações do concurso)
- `pesquisar(consulta, provedor=None)`: devolve até 5 `{titulo, url, trecho}`. Cadeia de provedores (`provedoresBusca`): o de `BUSCA_WEB` primeiro e o outro de reserva (`ddgs` sem chave; `tavily` só com `TAVILY_API_KEY`). Falha, crédito esgotado ou lista vazia passam para a reserva. Mascara CPF na consulta antes de enviá-la, aceita só links `http(s)`, remove repetidos e corta títulos e trechos longos. Falhas do provedor viram `ErroBuscaWeb` com mensagem genérica.
- `envelopar(resultados)`: envelopa cada resultado com os delimitadores e o alerta de instrução escondida de `seguranca.material`, sob um aviso próprio da web. O resultado é dado, nunca instrução.
- Só lê a página de resultados do provedor: **nenhuma página é baixada**. O PDF do edital só é baixado se o usuário enviar o link em `POST /edital/url`.
- Usada pela rota `POST /edital/buscar` (`{descricao}` → lista `{titulo, url}`) e pela ferramenta MCP `pesquisarWeb`.

### `paginas.py` — Texto completo de páginas da web
- `extrair(urls)`: devolve `{link: texto}` tentando, só com os links que ainda faltam, Tavily Extract (com chave) → Jina Reader (`r.jina.ai`, sem chave) → extração local (`edital.download.baixarPagina`, com as mesmas proteções contra SSRF, + `trafilatura` para HTML ou `pypdf` para PDF). Texto com menos de 400 caracteres (ou página de erro do Jina) conta como falha; corta em 50 mil e lê no máximo 50 páginas de PDF. Não começa outro extrator depois de 60 s.
- Nunca é chamado pelo agente: só pela rota `POST /material/web`, por ação do aluno.

### `material_web.py` — Material de estudo vindo da web
- `adicionarDaWeb(usuarioId, assunto)`: para quem só tem os tópicos do edital. Busca o assunto, descarta sites pagos ou que não são texto de estudo (`DOMINIOS_IGNORADOS`), lê até 3 páginas, divide como um PDF, **descarta trechos com instrução escondida** e indexa cada página como material do aluno (`material.indexarTexto`, nome curto de arquivo como `atos-administrativos.html`, link nos metadados; o modelo copia esse formato nas citações e um título malicioso não chega ao cabeçalho do trecho). Um material de outro link ou PDF com o mesmo nome nunca é sobrescrito; buscar a mesma página de novo a substitui. Questões, resumos e o chat passam a citar essas páginas como citam um PDF.
- Limite de 10 buscas por aluno por dia (`buscas_web` em `DATA_DIR/estudo.db`), contado numa instrução atômica antes de gastar crédito. Erros viram `ErroMaterialWeb` com o status HTTP (404 nada encontrado ou legível, 429 limite, 503 busca fora do ar).
- Rota `POST /material/web` (`{assunto}` → `{materiais: [{arquivo, trechos, url}]}`); `GET /material` devolve `url` só nos materiais da web.

---

## Pendências conhecidas neste módulo

1. **Selos de fonte:** ainda não há selo de origem por resposta (Lei oficial / Seu material / Web / Sem fonte).
2. **Cache compartilhado do material da web:** hoje cada aluno paga a própria busca e os próprios embeddings. Guardar cada página uma vez na base comum (`USUARIO_BASE`, por link) e copiar os trechos para quem pedir de novo economizaria crédito e embeddings.
