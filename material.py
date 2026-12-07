from pathlib import Path
from typing import TypedDict

import chromadb
from pypdf import PdfReader

import config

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


def indexarPdf(usuarioId: str, caminho: Path) -> int:
    caminhoArquivo = Path(caminho)
    arquivo = caminhoArquivo.name
    leitor = PdfReader(str(caminhoArquivo))
    ids: list[str] = []
    documentos: list[str] = []
    metadados: list[dict] = []
    for numeroPagina, pagina in enumerate(leitor.pages, start=1):
        textoPagina = pagina.extract_text() or ""
        for posicao, trecho in enumerate(dividirTexto(textoPagina)):
            ids.append(f"{usuarioId}-{arquivo}-{numeroPagina}-{posicao}")
            documentos.append(trecho)
            metadados.append(
                {
                    "usuarioId": usuarioId,
                    "arquivo": arquivo,
                    "pagina": numeroPagina,
                }
            )
    colecao = obterColecao()
    colecao.delete(where={"$and": [{"usuarioId": usuarioId}, {"arquivo": arquivo}]})
    if not ids:
        return 0
    vetores = config.criarEmbeddings().embed_documents(documentos)
    colecao.upsert(ids=ids, documents=documentos, embeddings=vetores, metadatas=metadados)
    return len(ids)


def buscarTrechos(usuarioId: str, consulta: str, k: int = 4) -> list[Trecho]:
    if k <= 0:
        return []
    colecao = obterColecao()
    if not colecao.get(where={"usuarioId": usuarioId}, limit=1, include=[])["ids"]:
        return []
    vetor = config.criarEmbeddings().embed_query(consulta)
    resultado = colecao.query(
        query_embeddings=[vetor],
        n_results=k,
        where={"usuarioId": usuarioId},
        include=["documents", "metadatas"],
    )
    documentos = (resultado.get("documents") or [[]])[0]
    metadados = (resultado.get("metadatas") or [[]])[0]
    return [
        {
            "arquivo": str(metadado["arquivo"]),
            "pagina": int(metadado["pagina"]),
            "texto": texto,
        }
        for texto, metadado in zip(documentos, metadados)
    ]
