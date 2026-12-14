import math
from collections import Counter
from pathlib import Path
from typing import TypedDict

import chromadb
from pypdf import PdfReader

from assistente.conhecimento import leis as material_leis
from assistente.infra import config
from assistente.seguranca.pii import mascararPII

LIMITE_SEM_AMOSTRA = 100_000  # todos os títulos; a amostra é feita por arquivo
USUARIO_BASE = "__base__"
PASTA_LEIS = Path(__file__).with_name("leis_base")

TAMANHO_TRECHO = 1200
SOBREPOSICAO = 200
NOME_COLECAO = "material"
TAMANHO_MAXIMO_METADADO = 300
PASTA_CHROMA = config.PASTA_DADOS / "chroma"


class Trecho(TypedDict):
    arquivo: str
    pagina: int
    texto: str


def obterColecao():
    cliente = chromadb.PersistentClient(path=str(PASTA_CHROMA))
    return cliente.get_or_create_collection(name=NOME_COLECAO, embedding_function=None)


def dividirTexto(texto: str) -> list[str]:
    textoLimpo = texto.strip()
    if not textoLimpo:
        return []
    tamanho = len(textoLimpo)
    if tamanho <= TAMANHO_TRECHO:
        return [textoLimpo]
    trechos: list[str] = []
    inicio = 0
    while inicio < tamanho:
        fim = min(inicio + TAMANHO_TRECHO, tamanho)
        corte = fim
        if fim < tamanho and not textoLimpo[fim].isspace() and not textoLimpo[fim - 1].isspace():
            for indice in range(fim - 1, inicio, -1):
                if textoLimpo[indice].isspace():
                    corte = indice
                    break
        parte = textoLimpo[inicio:corte].strip()
        if parte:
            trechos.append(parte)
        if corte >= tamanho:
            break
        proximo = corte - SOBREPOSICAO
        if proximo <= inicio:
            proximo = corte
        elif not textoLimpo[proximo - 1].isspace() and not textoLimpo[proximo].isspace():
            for indice in range(proximo, corte):
                if textoLimpo[indice].isspace():
                    proximo = indice + 1
                    break
        while proximo < tamanho and textoLimpo[proximo].isspace():
            proximo += 1
        inicio = proximo
    return trechos


LIMITE_ARTIGOS_EXATOS = 3
# Distância (L2 ao quadrado, embeddings normalizados) acima da qual o trecho não tem relação com a consulta.
# Medido no material real: trechos do assunto ficam entre 0,55 e 0,90; assuntos sem relação, de 1,09 para cima.
DISTANCIA_MAXIMA_RELEVANTE = 1.0


def lerPaginasPdf(caminho: Path) -> list[str]:
    return [pagina.extract_text() or "" for pagina in PdfReader(str(caminho)).pages]


def trechosDoPdf(paginas: list[str]) -> list[dict]:
    """Lei: um trecho por artigo (partes se for longo). Outro texto: janelas de tamanho fixo por página."""
    trechosLei = material_leis.dividirPorArtigo(paginas)
    if trechosLei is not None:
        return list(trechosLei)
    return [
        {"pagina": numeroPagina, "artigo": "", "parte": posicao, "texto": trecho}
        for numeroPagina, textoPagina in enumerate(paginas, start=1)
        for posicao, trecho in enumerate(dividirTexto(textoPagina))
    ]


def listarArquivos(usuarioId: str, usarLeis: bool = False) -> list[dict]:
    """Arquivos de material do usuário, com quantos trechos cada um tem no índice."""
    filtro = filtroBusca(usuarioId, None, usarLeis)
    metadados = obterColecao().get(where=filtro, include=["metadatas"])["metadatas"]
    contagem = Counter(metadado["arquivo"] for metadado in metadados)
    # Páginas da web levam link, título e o assunto buscado; PDFs não têm esses campos.
    web = {m["arquivo"]: m for m in metadados if m.get("url")}
    itens = []
    for arquivo, total in sorted(contagem.items()):
        item = {"arquivo": arquivo, "trechos": total}
        if arquivo in web:
            origem = web[arquivo]
            item["url"] = origem["url"]
            item["titulo"] = origem.get("titulo") or None
            item["assunto"] = origem.get("assunto") or None
        itens.append(item)
    return itens


def origensDosArquivos(usuarioId: str, arquivos: list[str]) -> dict[str, tuple[str, str | None]]:
    """(origem, url) de cada arquivo: `lei` (base), `material` (do usuário) ou `web`. O do usuário prevalece."""
    if not arquivos:
        return {}
    filtro = {"$and": [{"usuarioId": {"$in": [usuarioId, USUARIO_BASE]}}, {"arquivo": {"$in": arquivos}}]}
    origens: dict[str, tuple[str, str | None]] = {}
    for metadado in obterColecao().get(where=filtro, include=["metadatas"])["metadatas"]:
        arquivo = metadado["arquivo"]
        if metadado["usuarioId"] == USUARIO_BASE:
            origens.setdefault(arquivo, ("lei", None))
        elif metadado.get("url"):
            origens[arquivo] = ("web", metadado["url"])
        else:
            origens[arquivo] = ("material", None)
    return origens


def prepararLeisBase() -> int:
    colecao = obterColecao()
    total = 0
    for caminho in sorted(PASTA_LEIS.glob("*.pdf")):
        if not colecao.get(where={"$and": [filtroLeis(), {"arquivo": caminho.name}]}, limit=1, include=[])["ids"]:
            total += indexarPdf(USUARIO_BASE, caminho)
    return total


def filtroLeis() -> dict:
    return {"$and": [{"usuarioId": USUARIO_BASE}, {"leiBase": True}]}


def normalizarLinha(linha: str) -> str:
    """Linha sem números e espaços extras, para achar cabeçalhos que se repetem em toda página."""
    return " ".join("".join(c for c in linha if not c.isdigit()).split()).casefold()


def pareceTitulo(linha: str) -> bool:
    palavras = linha.split()
    if not 4 <= len(linha) <= 80 or not palavras or "://" in linha:
        return False
    if sum(len(p) == 1 for p in palavras) > len(palavras) / 2:  # "I N T RO D U Ç Ã O" (texto espaçado)
        return False
    letras = sum(c.isalpha() for c in linha)
    return linha[0].isalpha() and letras >= 0.6 * len(linha.replace(" ", "")) and linha[-1] not in ".,;:"


def tituloDoTrecho(texto: str, repetidas: frozenset[str] = frozenset()) -> str | None:
    """Primeira linha com cara de título, pulando cabeçalhos repetidos (slides e apostilas abrem a página com ele)."""
    for linha in texto.splitlines()[:6]:
        limpa = " ".join(linha.split()).strip(" •●-–—·:")
        if not limpa or normalizarLinha(limpa) in repetidas:
            continue
        if pareceTitulo(limpa):
            return limpa
    return None


def titulosDosArquivos(usuarioId: str, arquivos: list[str] | None, limite: int = 80) -> list[dict]:
    """Títulos de página dos PDFs escolhidos, em ordem e sem repetir: um sumário barato, sem chamar o modelo.

    Só o primeiro trecho de cada página conta (os outros começam no meio do texto), e linhas que aparecem
    em três ou mais páginas do mesmo arquivo são tratadas como cabeçalho.
    """
    resultado = obterColecao().get(
        where=filtroUsuario(usuarioId, arquivos, {"parte": 0}), include=["documents", "metadatas"]
    )
    paginas: dict[str, list[tuple[int, str]]] = {}
    for metadado, texto in zip(resultado["metadatas"], resultado["documents"], strict=True):
        if metadado.get("parte", 0) == 0:
            paginas.setdefault(metadado["arquivo"], []).append((metadado["pagina"], texto))
    titulos: list[dict] = []
    for arquivo in sorted(paginas):
        repetidas = frozenset(linha for linha, vezes in contarLinhas(paginas[arquivo]).items() if vezes >= 3)
        vistos: set[str] = set()
        for pagina, texto in sorted(paginas[arquivo]):
            titulo = tituloDoTrecho(texto, repetidas)
            if titulo and titulo.casefold() not in vistos:
                vistos.add(titulo.casefold())
                titulos.append({"arquivo": arquivo, "pagina": pagina, "titulo": titulo})
    if len(titulos) <= limite:
        return titulos
    passo = len(titulos) / limite
    return [titulos[int(i * passo)] for i in range(limite)]


def amostraQueCabe(titulos: list[str], maximo: int, tamanhoMaximo: int) -> list[str]:
    """Títulos espalhados pelo PDF, do começo ao fim, sem passar de `maximo` nem de `tamanhoMaximo` letras juntos."""
    for quantidade in range(min(len(titulos), maximo), 0, -1):
        passo = len(titulos) / quantidade
        amostra = [titulos[int(i * passo)] for i in range(quantidade)]
        if len("\n".join(amostra)) <= tamanhoMaximo:
            return amostra
    return []


def titulosAgrupados(usuarioId: str, arquivos: list[str]) -> dict[str, list[str]]:
    """Todos os títulos de página de cada PDF escolhido, em ordem, sem amostra."""
    porArquivo: dict[str, list[str]] = {}
    for item in titulosDosArquivos(usuarioId, arquivos, limite=LIMITE_SEM_AMOSTRA):
        porArquivo.setdefault(item["arquivo"], []).append(item["titulo"])
    return porArquivo


def trechosEmOrdem(usuarioId: str, arquivos: list[str], limiteCaracteres: int) -> list[Trecho]:
    """Todos os trechos dos PDFs escolhidos, em ordem de arquivo, página e parte, para resumir o material inteiro.

    Se passarem de `limiteCaracteres`, fica uma amostra espalhada do começo ao fim, ainda em ordem.
    """
    resultado = obterColecao().get(where=filtroUsuario(usuarioId, arquivos), include=["documents", "metadatas"])
    pares = sorted(
        zip(resultado["metadatas"], resultado["documents"], strict=True),
        key=lambda par: (par[0]["arquivo"], par[0]["pagina"], par[0].get("parte", 0)),
    )
    trechos: list[Trecho] = [{"arquivo": m["arquivo"], "pagina": m["pagina"], "texto": texto} for m, texto in pares]
    total = sum(len(t["texto"]) for t in trechos)
    if total <= limiteCaracteres:
        return trechos
    quantidade = max(1, len(trechos) * limiteCaracteres // total)
    while quantidade > 1:
        passo = len(trechos) / quantidade
        amostra = [trechos[int(i * passo)] for i in range(quantidade)]
        if sum(len(t["texto"]) for t in amostra) <= limiteCaracteres:
            return amostra
        quantidade -= 1
    return trechos[:1]


def inicioDosArquivos(usuarioId: str, arquivos: list[str] | None, partesPorArquivo: int = 2) -> list[Trecho]:
    """Começo da primeira página de cada PDF: onde apostilas e guias costumam trazer o sumário."""
    resultado = obterColecao().get(
        where=filtroUsuario(usuarioId, arquivos, {"pagina": 1}), include=["documents", "metadatas"]
    )
    pares = sorted(
        zip(resultado["metadatas"], resultado["documents"], strict=True),
        key=lambda par: (par[0]["arquivo"], par[0].get("parte", 0)),
    )
    trechos: list[Trecho] = []
    porArquivo: Counter = Counter()
    for metadado, texto in pares:
        if porArquivo[metadado["arquivo"]] < partesPorArquivo:
            porArquivo[metadado["arquivo"]] += 1
            trechos.append(paraTrecho(texto, metadado))
    return trechos


def contarLinhas(paginas: list[tuple[int, str]]) -> Counter:
    contagem: Counter = Counter()
    for _, texto in paginas:
        contagem.update({normalizarLinha(linha) for linha in texto.splitlines()[:6] if linha.strip()})
    return contagem


def apagarArquivo(usuarioId: str, arquivo: str) -> int:
    """Remove do índice todos os trechos de um arquivo do usuário. Devolve quantos saíram (0 se não existia)."""
    colecao = obterColecao()
    filtro = {"$and": [{"usuarioId": usuarioId}, {"arquivo": arquivo}]}
    total = len(colecao.get(where=filtro, include=[])["ids"])
    if total:
        colecao.delete(where=filtro)
    return total


def indexarPdf(usuarioId: str, caminho: Path, nome: str | None = None) -> int:
    caminhoArquivo = Path(caminho)
    # O upload chega num arquivo temporário; o nome original é o que aparece nas citações.
    arquivo = nome or caminhoArquivo.name
    ids: list[str] = []
    documentos: list[str] = []
    metadados: list[dict] = []
    paginas = [mascararPII(pagina) for pagina in lerPaginasPdf(caminhoArquivo)]
    for indice, trecho in enumerate(trechosDoPdf(paginas)):
        ids.append(f"base:{arquivo}:{indice}" if usuarioId == USUARIO_BASE else f"{usuarioId}-{arquivo}-{indice}")
        documentos.append(trecho["texto"])
        metadados.append(
            {
                "usuarioId": usuarioId,
                "leiBase": usuarioId == USUARIO_BASE,
                "arquivo": arquivo,
                "pagina": trecho["pagina"],
                "artigo": trecho["artigo"],
                "parte": trecho["parte"],
            }
        )
    colecao = obterColecao()
    if usuarioId != USUARIO_BASE:
        colecao.delete(where={"$and": [{"usuarioId": usuarioId}, {"arquivo": arquivo}]})
    if not ids:
        return 0
    vetores = config.criarEmbeddings().embed_documents(documentos)
    colecao.upsert(ids=ids, documents=documentos, embeddings=vetores, metadatas=metadados)
    return len(ids)


def indexarTexto(
    usuarioId: str, arquivo: str, trechos: list[str], url: str, titulo: str = "", assunto: str = ""
) -> int:
    """Indexa texto já dividido (página da web) como um material do usuário; link, título e assunto ficam nos metadados."""
    ids = [f"{usuarioId}-{arquivo}-{indice}" for indice in range(len(trechos))]
    documentos = [mascararPII(trecho) for trecho in trechos]
    metadados = [
        {
            "usuarioId": usuarioId,
            "leiBase": False,
            "arquivo": arquivo,
            "pagina": 1,
            "artigo": "",
            "parte": indice,
            "url": url,
            "titulo": titulo[:TAMANHO_MAXIMO_METADADO],
            "assunto": assunto[:TAMANHO_MAXIMO_METADADO],
        }
        for indice in range(len(trechos))
    ]
    if not ids:
        return 0
    # Embeddings antes de apagar: se falharem, a versão anterior da página continua no índice.
    vetores = config.criarEmbeddings().embed_documents(documentos)
    colecao = obterColecao()
    colecao.delete(where={"$and": [{"usuarioId": usuarioId}, {"arquivo": arquivo}]})
    colecao.upsert(ids=ids, documents=documentos, embeddings=vetores, metadatas=metadados)
    return len(ids)


def paraTrecho(texto: str, metadado: dict) -> Trecho:
    return {
        "arquivo": mascararPII(str(metadado["arquivo"])),
        "pagina": int(metadado["pagina"]),
        "texto": mascararPII(texto),
    }


def filtroUsuario(usuarioId: str, arquivos: list[str] | None, *extras: dict) -> dict:
    condicoes = [{"usuarioId": usuarioId}]
    if arquivos is not None:
        condicoes.append({"arquivo": {"$in": list(arquivos)}})
    condicoes.extend(extras)
    return condicoes[0] if len(condicoes) == 1 else {"$and": condicoes}


def filtroBusca(usuarioId: str, arquivos: list[str] | None, usarLeis: bool) -> dict:
    if usarLeis and arquivos == []:
        return filtroLeis()
    pessoal = filtroUsuario(usuarioId, arquivos)
    return {"$or": [pessoal, filtroLeis()]} if usarLeis else pessoal


def buscarArtigosCitados(colecao, filtro: dict, consulta: str) -> list[Trecho]:
    """Busca exata pelos artigos citados na pergunta (ex.: 'art. 5º da CF'), antes da busca semântica."""
    referencia = material_leis.extrairReferencias(consulta)
    encontrados: list[Trecho] = []
    for artigo in referencia.artigos[:LIMITE_ARTIGOS_EXATOS]:
        resultado = colecao.get(
            where={"$and": [filtro, {"artigo": artigo}, {"parte": 0}]},
            include=["documents", "metadatas"],
        )
        for texto, metadado in zip(resultado["documents"], resultado["metadatas"]):
            if material_leis.arquivoDaLei(str(metadado["arquivo"]), referencia.lei):
                encontrados.append(paraTrecho(texto, metadado))
    return encontrados[:LIMITE_ARTIGOS_EXATOS]


# Busca por termo: só para assunto curto (1 a 3 palavras), cujo embedding é fraco demais para a distância.
MAXIMO_TERMOS_LITERAIS = 3
LIMITE_TRECHOS_VARRIDOS = 5000
BM25_K1 = 1.5
BM25_B = 0.75
PALAVRAS_VAZIAS = frozenset(
    "a o as os de da do das dos e em no na nos nas um uma para por com sobre que se ao aos sem ou".split()
)


def termosDaConsulta(consulta: str) -> list[str]:
    """Palavras com conteúdo, sem o plural ("Transformers" acha "Transformer" e "Transformers")."""
    palavras = ["".join(c for c in palavra if c.isalnum() or c == "-").casefold() for palavra in consulta.split()]
    termos = [p for p in palavras if len(p) >= 3 and p not in PALAVRAS_VAZIAS]
    return [t[:-1] if len(t) > 4 and t.endswith("s") else t for t in termos]


def buscarPorTermo(colecao, filtro: dict, consulta: str, k: int) -> list[Trecho]:
    """Trechos que contêm todos os termos, ordenados por BM25; vazio se a consulta não é curta."""
    termos = termosDaConsulta(consulta)
    if not termos or len(termos) > MAXIMO_TERMOS_LITERAIS:
        return []
    resultado = colecao.get(where=filtro, limit=LIMITE_TRECHOS_VARRIDOS, include=["documents", "metadatas"])
    minusculos = [texto.casefold() for texto in resultado["documents"]]
    tamanhos = [len(texto.split()) for texto in minusculos]
    tamanhoMedio = max(sum(tamanhos) / max(len(tamanhos), 1), 1)
    idf = {}
    for termo in termos:
        comTermo = sum(termo in texto for texto in minusculos)
        idf[termo] = math.log(1 + (len(minusculos) - comTermo + 0.5) / (comTermo + 0.5))
    pontuados = []
    for minusculo, tamanho, texto, metadado in zip(
        minusculos, tamanhos, resultado["documents"], resultado["metadatas"], strict=True
    ):
        if all(termo in minusculo for termo in termos):
            normalizacao = BM25_K1 * (1 - BM25_B + BM25_B * tamanho / tamanhoMedio)
            nota = 0.0
            for termo in termos:
                frequencia = minusculo.count(termo)
                nota += idf[termo] * frequencia * (BM25_K1 + 1) / (frequencia + normalizacao)
            pontuados.append((nota, texto, metadado))
    pontuados.sort(key=lambda item: (-item[0], str(item[2]["arquivo"]), int(item[2]["pagina"])))
    return [paraTrecho(texto, metadado) for _, texto, metadado in pontuados[:k]]


def buscarTrechos(
    usuarioId: str,
    consulta: str,
    k: int = 4,
    arquivos: list[str] | None = None,
    usarLeis: bool = False,
    distanciaMaxima: float | None = DISTANCIA_MAXIMA_RELEVANTE,
) -> list[Trecho]:
    """Sem `arquivos`, busca em todo o material do usuário; com lista, só nesses arquivos.

    Trechos sem relação com a consulta (acima de `distanciaMaxima`) ficam de fora: sem eles, resumo e
    resposta citavam uma fonte que não fala do assunto. Artigo citado pelo número entra sempre.
    """
    if k <= 0 or (arquivos == [] and not usarLeis):
        return []
    colecao = obterColecao()
    filtro = filtroBusca(usuarioId, arquivos, usarLeis)
    if not colecao.get(where=filtro, limit=1, include=[])["ids"]:
        return []
    consulta = mascararPII(consulta)
    exatos = buscarArtigosCitados(colecao, filtro, consulta)
    vetor = config.criarEmbeddings().embed_query(consulta)
    resultado = colecao.query(
        query_embeddings=[vetor],
        n_results=k,
        where=filtro,
        include=["documents", "metadatas", "distances"],
    )
    documentos = (resultado.get("documents") or [[]])[0]
    metadados = (resultado.get("metadatas") or [[]])[0]
    distancias = (resultado.get("distances") or [[]])[0] or [0.0] * len(documentos)
    semanticos = [
        paraTrecho(texto, metadado)
        for texto, metadado, distancia in zip(documentos, metadados, distancias)
        if distanciaMaxima is None or distancia <= distanciaMaxima
    ]
    vistos = {(t["arquivo"], t["pagina"], t["texto"]) for t in exatos}
    juntos = exatos + [t for t in semanticos if (t["arquivo"], t["pagina"], t["texto"]) not in vistos]
    if not juntos:
        juntos = buscarPorTermo(colecao, filtro, consulta, k)
    return juntos[: max(k, len(exatos))]


def buscarVarios(
    usuarioId: str,
    consultas: list[str],
    k: int,
    arquivos: list[str] | None = None,
    distanciaMaxima: float | None = DISTANCIA_MAXIMA_RELEVANTE,
) -> list[list[Trecho]]:
    """Uma lista de trechos por consulta, com um só pedido de embeddings e uma só busca no índice.

    Trechos mais distantes que `distanciaMaxima` ficam de fora: lista vazia quer dizer que o material
    não fala daquela consulta. Artigos citados pelo número (ex.: "art. 5º da CF") entram sempre.
    """
    if not consultas or k <= 0 or arquivos == []:
        return [[] for _ in consultas]
    colecao = obterColecao()
    filtro = filtroBusca(usuarioId, arquivos, False)
    if not colecao.get(where=filtro, limit=1, include=[])["ids"]:
        return [[] for _ in consultas]
    limpas = [mascararPII(consulta) for consulta in consultas]
    vetores = config.criarEmbeddings().embed_documents(limpas)
    resultado = colecao.query(
        query_embeddings=vetores, n_results=k, where=filtro, include=["documents", "metadatas", "distances"]
    )
    listas = []
    for indice, consulta in enumerate(limpas):
        exatos = buscarArtigosCitados(colecao, filtro, consulta)
        vistos = {(t["arquivo"], t["pagina"], t["texto"]) for t in exatos}
        semanticos = [
            paraTrecho(texto, metadado)
            for texto, metadado, distancia in zip(
                resultado["documents"][indice], resultado["metadatas"][indice], resultado["distances"][indice]
            )
            if distanciaMaxima is None or distancia <= distanciaMaxima
        ]
        juntos = exatos + [t for t in semanticos if (t["arquivo"], t["pagina"], t["texto"]) not in vistos]
        listas.append(juntos or buscarPorTermo(colecao, filtro, consulta, k))
    return listas
