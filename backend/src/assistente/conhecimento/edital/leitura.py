import re
import threading
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader

from assistente.conhecimento.edital.modelos import ErroExtracao

MAX_PAGINAS = 400
LIMITE_CARACTERES = 100_000
LIMITE_GERAIS = 30_000
PAGINAS_INICIAIS = 3
MINIMO_CARACTERES_TEXTO = 200

TITULO_CONTEUDO = (
    r"ANEXO\s+(?P<numero>[IVXL\d]+)\s*[–—:-]?\s*(?:D[OA]S?\s+)?"
    r"CONTE[ÚU]DOS?\s+PROGRAM[ÁA]TICOS?"
)
PADRAO_INICIO_CONTEUDO = re.compile(r"^\s*" + TITULO_CONTEUDO, re.IGNORECASE | re.MULTILINE)
PADRAO_INICIO_CONTEUDO_SOLTO = re.compile(TITULO_CONTEUDO, re.IGNORECASE)
PADRAO_ANEXO = re.compile(r"^\s*ANEXO\s+(?P<numero>[IVXL\d]+)\b", re.IGNORECASE | re.MULTILINE)
PADRAO_OBJETOS = re.compile(r"^[ \t]*(?P<numero>\d+)\.?\s+DOS OBJETOS DE AVALIAÇÃO\b", re.MULTILINE | re.IGNORECASE)
PADRAO_CAPITULO = re.compile(r"^[ \t]*\d+\.?[ \t]+(?:DO|DA|DOS|DAS)[ \t]+[A-ZÀ-Ý ]{3,}\s*$", re.MULTILINE)
PADRAO_QUADRO_OU_DATA = re.compile(
    r"número\s+de\s+(?:questões|itens)|aplicação\s+das?\s+provas?\s+objetivas?[^\n]{0,70}\s+\d{1,2}/\d{1,2}/\d{4}",
    re.IGNORECASE,
)
DISTANCIA_SUMARIO = 300
PADROES_PAGINA_GERAL = (
    re.compile(r"quest[õo]es", re.IGNORECASE),
    re.compile(r"ser[ãa]o\s+realizad", re.IGNORECASE),
    re.compile(r"data\s+d[ae]\s+(?:aplica|realiza)", re.IGNORECASE),
    re.compile(r"cronograma", re.IGNORECASE),
    # "A Prova Objetiva [...] será realizada no dia 11 de outubro": a data da prova pode estar sozinha na página.
    re.compile(r"prova\s+objetiva[^.]{0,250}realizad", re.IGNORECASE),
)


class LeituraCancelada(Exception):
    pass


def lerPaginas(caminho: Path, parar: threading.Event | None = None) -> list[str]:
    try:
        leitor = PdfReader(str(caminho))
        if len(leitor.pages) > MAX_PAGINAS:
            raise ErroExtracao(f"O PDF tem mais de {MAX_PAGINAS} páginas.")
        paginas = []
        for pagina in leitor.pages:
            # a thread de to_thread não é interrompida pelo timeout da tarefa: ela mesma desiste entre páginas
            if parar is not None and parar.is_set():
                raise LeituraCancelada
            paginas.append(pagina.extract_text() or "")
    except (ErroExtracao, LeituraCancelada):
        raise
    except Exception as erro:
        raise ErroExtracao("Não consegui abrir o PDF. Confira se o arquivo não está corrompido.") from erro
    if sum(len(pagina.strip()) for pagina in paginas) < MINIMO_CARACTERES_TEXTO:
        raise ErroExtracao("O PDF quase não tem texto (talvez seja escaneado). Cadastre as disciplinas manualmente.")
    return paginas


@dataclass(frozen=True)
class Secao:
    paginaInicio: int
    posicaoInicio: int
    paginaFim: int
    posicaoFim: int | None
    numero: str


def juntarPaginas(trechos: list[tuple[int, str]], limite: int) -> str:
    blocos = [f"[página {indice + 1}]\n{texto.strip()}" for indice, texto in trechos if texto.strip()]
    return "\n\n".join(blocos)[:limite]


def ehSumario(pagina: str, posicao: int) -> bool:
    """Um título de anexo seguido logo de outro título de anexo é linha de sumário, não o anexo."""
    proximo = PADRAO_ANEXO.search(pagina, posicao + 1)
    return proximo is not None and proximo.start() - posicao < DISTANCIA_SUMARIO


def acharInicioConteudo(paginas: list[str]) -> tuple[int, re.Match] | None:
    for padrao in (PADRAO_INICIO_CONTEUDO, PADRAO_INICIO_CONTEUDO_SOLTO, PADRAO_OBJETOS):
        for indice, pagina in enumerate(paginas):
            for correspondencia in padrao.finditer(pagina):
                if not ehSumario(pagina, correspondencia.start()):
                    return indice, correspondencia
    return None


def acharSecaoConteudo(paginas: list[str]) -> Secao | None:
    inicio = acharInicioConteudo(paginas)
    if inicio is None:
        return None
    paginaInicio, correspondencia = inicio
    numero = correspondencia.group("numero").upper()
    for indice in range(paginaInicio, len(paginas)):
        desde = correspondencia.end() if indice == paginaInicio else 0
        if correspondencia.re is PADRAO_OBJETOS:
            finais = [
                m.start() for padrao in (PADRAO_ANEXO, PADRAO_CAPITULO) if (m := padrao.search(paginas[indice], desde))
            ]
            if finais:
                return Secao(paginaInicio, correspondencia.start(), indice, min(finais), numero)
        for anexo in PADRAO_ANEXO.finditer(paginas[indice], desde):
            if anexo.group("numero").upper() != numero:
                return Secao(paginaInicio, correspondencia.start(), indice, anexo.start(), numero)
    return Secao(paginaInicio, correspondencia.start(), len(paginas) - 1, None, numero)


def trechosDaSecao(paginas: list[str], secao: Secao) -> list[tuple[int, str]]:
    trechos = []
    for indice in range(secao.paginaInicio, secao.paginaFim + 1):
        inicio = secao.posicaoInicio if indice == secao.paginaInicio else 0
        fim = secao.posicaoFim if indice == secao.paginaFim else None
        trechos.append((indice, paginas[indice][inicio:fim]))
    return trechos


def trechosForaDaSecao(paginas: list[str], secao: Secao | None) -> list[tuple[int, str]]:
    if secao is None:
        return list(enumerate(paginas))
    trechos = []
    for indice, pagina in enumerate(paginas):
        if indice < secao.paginaInicio or indice > secao.paginaFim:
            trechos.append((indice, pagina))
            continue
        antes = pagina[: secao.posicaoInicio] if indice == secao.paginaInicio else ""
        depois = pagina[secao.posicaoFim :] if indice == secao.paginaFim and secao.posicaoFim is not None else ""
        if antes.strip() or depois.strip():
            trechos.append((indice, f"{antes}\n{depois}"))
    return trechos


def localizarConteudoProgramatico(paginas: list[str]) -> str:
    secao = acharSecaoConteudo(paginas)
    trechos = list(enumerate(paginas)) if secao is None else trechosDaSecao(paginas, secao)
    return juntarPaginas(trechos, LIMITE_CARACTERES)


def selecionarPaginasGerais(paginas: list[str]) -> str:
    trechos = [
        (indice, texto)
        for indice, texto in trechosForaDaSecao(paginas, acharSecaoConteudo(paginas))
        if indice < PAGINAS_INICIAIS
        or PADRAO_QUADRO_OU_DATA.search(texto)
        or any(padrao.search(texto) for padrao in PADROES_PAGINA_GERAL)
    ]
    if sum(len(texto) for _, texto in trechos) > LIMITE_GERAIS:
        trechos.sort(key=lambda item: item[0] >= PAGINAS_INICIAIS and not PADRAO_QUADRO_OU_DATA.search(item[1]))
    return juntarPaginas(trechos, LIMITE_GERAIS)
