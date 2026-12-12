from collections import Counter
from pathlib import Path
from typing import TypedDict

import chromadb
from pypdf import PdfReader

from assistente.conhecimento import leis as material_leis
from assistente.infra import config
from assistente.seguranca.pii import mascararPII

USUARIO_BASE = "__base__"
PASTA_LEIS = Path(__file__).with_name("leis_base")

TAMANHO_TRECHO = 1200
SOBREPOSICAO = 200
NOME_COLECAO = "material"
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
    return [{"arquivo": arquivo, "trechos": total} for arquivo, total in sorted(contagem.items())]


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


def buscarTrechos(
    usuarioId: str, consulta: str, k: int = 4, arquivos: list[str] | None = None, usarLeis: bool = False
) -> list[Trecho]:
    """Sem `arquivos`, busca em todo o material do usuário; com lista, só nesses arquivos."""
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
        include=["documents", "metadatas"],
    )
    documentos = (resultado.get("documents") or [[]])[0]
    metadados = (resultado.get("metadatas") or [[]])[0]
    semanticos = [paraTrecho(texto, metadado) for texto, metadado in zip(documentos, metadados)]
    vistos = {(t["arquivo"], t["pagina"], t["texto"]) for t in exatos}
    juntos = exatos + [t for t in semanticos if (t["arquivo"], t["pagina"], t["texto"]) not in vistos]
    return juntos[: max(k, len(exatos))]
