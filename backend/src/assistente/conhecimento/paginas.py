"""Texto completo de páginas da web, com reservas: Tavily Extract -> Jina Reader -> extração local.

Só é chamado por ação do usuário (botão "Buscar conteúdo na web"), nunca por ferramenta do agente.
Nas duas primeiras opções quem baixa a página é o serviço externo; na local, o download passa
pelas mesmas proteções contra SSRF do edital (`edital.download`).
"""

import asyncio
import io
import logging
import time
from collections.abc import Callable

import httpx
import trafilatura
from pypdf import PdfReader

from assistente.conhecimento.edital import download
from assistente.conhecimento.web import chaveTavily

URL_TAVILY_EXTRACT = "https://api.tavily.com/extract"
URL_JINA = "https://r.jina.ai/"
MARCA_JINA = "Markdown Content:"
AVISO_ERRO_JINA = "Target URL returned error"
TEMPO_LIMITE_SEGUNDOS = 15
# Não começa outro extrator depois disso; o frontend espera até 120 s pela rota inteira.
PRAZO_TOTAL_SEGUNDOS = 60
TAMANHO_MAXIMO_TEXTO = 50_000
TAMANHO_MINIMO_TEXTO = 400
LIMITE_PAGINAS_PDF = 50

logger = logging.getLogger(__name__)

# Recebe links e devolve {link: texto} só dos que conseguiu ler.
Extrator = Callable[[list[str]], dict[str, str]]


def criarExtratorTavily(chave: str) -> Extrator:
    def extrairTavily(urls: list[str]) -> dict[str, str]:
        resposta = httpx.post(
            URL_TAVILY_EXTRACT,
            json={"urls": urls, "extract_depth": "basic"},
            headers={"Authorization": f"Bearer {chave}"},
            timeout=TEMPO_LIMITE_SEGUNDOS,
        )
        resposta.raise_for_status()
        # A Tavily pode devolver o link normalizado (barra final); casa pelo link sem a barra.
        pedidos = {url.rstrip("/"): url for url in urls}
        textos: dict[str, str] = {}
        for item in resposta.json().get("results", []):
            original = pedidos.get(str(item.get("url", "")).rstrip("/")) if isinstance(item, dict) else None
            if original:
                textos[original] = item.get("raw_content") or ""
        return textos

    return extrairTavily


def textoDoJina(bruto: str) -> str:
    """O Jina devolve cabeçalhos (Title, URL Source) antes do conteúdo; fica só o conteúdo.

    Se o cabeçalho avisa que o site respondeu com erro, o "conteúdo" é a página de erro: descarta.
    """
    cabecalho, marca, conteudo = bruto.partition(MARCA_JINA)
    if not marca:
        return bruto
    return "" if AVISO_ERRO_JINA in cabecalho else conteudo


def extrairJina(urls: list[str]) -> dict[str, str]:
    textos: dict[str, str] = {}
    for url in urls:
        try:
            resposta = httpx.get(URL_JINA + url, timeout=TEMPO_LIMITE_SEGUNDOS, headers={"Accept": "text/plain"})
            resposta.raise_for_status()
        except httpx.HTTPError as erro:
            logger.warning("Jina não leu a página: %s", type(erro).__name__)
            continue
        textos[url] = textoDoJina(resposta.text)
    return textos


def textoDoPdf(conteudo: bytes) -> str:
    """Lê no máximo LIMITE_PAGINAS_PDF páginas e para ao juntar texto suficiente (PDF enorme não trava a thread)."""
    partes: list[str] = []
    total = 0
    for pagina in PdfReader(io.BytesIO(conteudo)).pages[:LIMITE_PAGINAS_PDF]:
        texto = pagina.extract_text() or ""
        partes.append(texto)
        total += len(texto)
        if total >= TAMANHO_MAXIMO_TEXTO:
            break
    return "\n".join(partes)


def textoDoConteudo(conteudo: bytes) -> str:
    if conteudo.startswith(b"%PDF"):
        return textoDoPdf(conteudo)
    return trafilatura.extract(conteudo, include_comments=False, include_tables=True) or ""


def extrairLocal(urls: list[str]) -> dict[str, str]:
    textos: dict[str, str] = {}
    for url in urls:
        try:
            conteudo = asyncio.run(download.baixarPagina(url))
            textos[url] = textoDoConteudo(conteudo)
        except Exception as erro:
            logger.warning("Extração local falhou: %s", type(erro).__name__)
    return textos


def extratores() -> list[Extrator]:
    chave = chaveTavily()
    tavily = [criarExtratorTavily(chave)] if chave else []
    return [*tavily, extrairJina, extrairLocal]


def limpar(texto: str) -> str:
    linhas = (" ".join(linha.split()) for linha in texto.splitlines())
    return "\n".join(linha for linha in linhas if linha)[:TAMANHO_MAXIMO_TEXTO]


def extrair(urls: list[str], opcoes: list[Extrator] | None = None) -> dict[str, str]:
    """Tenta cada extrator só com os links que ainda faltam; texto curto demais conta como falha."""
    obtidos: dict[str, str] = {}
    inicio = time.monotonic()
    for extrator in opcoes if opcoes is not None else extratores():
        pendentes = [url for url in urls if url not in obtidos]
        if not pendentes:
            break
        if time.monotonic() - inicio > PRAZO_TOTAL_SEGUNDOS:
            logger.warning("Prazo da extração esgotado; seguindo com %d de %d páginas", len(obtidos), len(urls))
            break
        try:
            textos = extrator(pendentes)
        except Exception as erro:
            logger.warning("Extrator de páginas falhou: %s", type(erro).__name__)
            continue
        for url in pendentes:
            texto = limpar(textos.get(url) or "")
            if len(texto) >= TAMANHO_MINIMO_TEXTO:
                obtidos[url] = texto
    return obtidos
