# Módulo `conhecimento/`

**Frente responsável:** Frente 1 (Ingestão e RAG).

Cuida de toda a entrada, estruturação, indexação e busca de documentos: **editais** (PDF → extração estruturada em 2 etapas + confirmação humana + cadastro manual) e **materiais de estudo** (PDFs de leis divididos por artigo ou apostilas em janelas fixas, indexados no ChromaDB).

---

## Arquivos do módulo

### `material.py` — Indexação e busca híbrida de PDFs (RAG)
- `indexarPdf(usuarioId, caminho, nome)`: lê o PDF com `pypdf`, decide automaticamente entre corte por artigo (`leis.dividirPorArtigo`) ou janelas de `1200` caracteres (`SOBREPOSICAO = 200`), gera embeddings via `infra.config.criarEmbeddings()` e faz `upsert` no ChromaDB (`DATA_DIR/chroma`, coleção `material`). Reenvios do mesmo arquivo substituem a versão anterior.
- `listarArquivos(usuarioId)`: retorna lista de `{"arquivo", "trechos"}` do usuário.
- `buscarTrechos(usuarioId, consulta, k=4, arquivos=None)`:
  1. Filtra sempre por `usuarioId` (e pelos `arquivos` do escopo, se informados).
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
- `download.py`: `baixarPdf(url)` baixa o PDF de um link do usuário com proteção contra SSRF: só `https` na porta 443, sem credenciais, recusa endereços locais/privados/reservados (inclusive `169.254.169.254`) e **conecta no IP já validado** (com `Host` e SNI originais, contra DNS rebinding). No máximo 3 redirecionamentos (cada destino é revalidado), 15 s no total, 10 MB lidos em pedaços e conteúdo começando com `%PDF`. Erros viram `ErroDownload` com o status HTTP. Chamado só pela rota `POST /edital/url`, nunca por uma ferramenta do agente.
- `manual.py`: plano B — interpreta texto livre (`Nome (questões): tópico 1; tópico 2`, uma disciplina por linha).
- `exemplo.py`: `EDITAL_EXEMPLO` usado nos testes e no estado fixo da avaliação.

---

## Pendências conhecidas neste módulo

1. **Ingestão base compartilhada:** os PDFs em `exemplos/material/` (CF/88, Lei 8.112, Lei 9.784) só são pré-carregados na avaliação, ainda não para usuários novos na API.
2. **Busca web / selos de fonte:** ainda não há busca externa (`procurar_edital`/`pesquisar_web`) nem selo de origem por resposta (Lei oficial / Seu material / Web / Sem fonte).
