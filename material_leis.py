"""Divisão de textos de lei por artigo e leitura de referências a artigos nas perguntas."""

from bisect import bisect_right
from dataclasses import dataclass, field
import re
from typing import TypedDict

MINIMO_ARTIGOS = 10
TAMANHO_PARTE = 1500

PADRAO_ARTIGO = re.compile(
    r"^[ \t\xa0]*Art\.[\s\xa0]*(\d{1,4})(?:[º°o]|\.º)?(?:\s*-\s*([A-Z]))?[\s\xa0.]",
    re.MULTILINE,
)
PADRAO_REFERENCIA = re.compile(
    r"\bart(?:igo)?s?\.?\s*((?:\d{1,4}(?:\s*-\s*[A-Z])?\s*[º°o]?\s*(?:,|\be\b)?\s*)+)",
    re.IGNORECASE,
)
PADRAO_NUMERO_ARTIGO = re.compile(r"(\d{1,4})(?:\s*-\s*([A-Z]))?")
PADRAO_LEI = re.compile(r"\blei(?:\s+complementar)?\s*(?:n[º°o.]*\s*)?(\d{1,2}\.?\d{3})", re.IGNORECASE)
PADRAO_CONSTITUICAO = re.compile(r"\bconstitui[çc][ãa]o\b|\bCF(?:/88)?\b|\bCRFB\b", re.IGNORECASE)


class TrechoLei(TypedDict):
    pagina: int
    artigo: str
    parte: int
    texto: str


@dataclass(frozen=True)
class Referencia:
    artigos: list[str] = field(default_factory=list)
    lei: str | None = None


def nomeArtigo(numero: str, letra: str | None) -> str:
    return f"{int(numero)}-{letra.upper()}" if letra else str(int(numero))


def dividirEmPartes(texto: str) -> list[str]:
    partes: list[str] = []
    restante = texto.strip()
    while len(restante) > TAMANHO_PARTE:
        corte = restante.rfind("\n", 0, TAMANHO_PARTE)
        if corte < TAMANHO_PARTE // 2:
            corte = restante.rfind(" ", 0, TAMANHO_PARTE)
        if corte <= 0:
            corte = TAMANHO_PARTE
        partes.append(restante[:corte].strip())
        restante = restante[corte:].strip()
    if restante:
        partes.append(restante)
    return partes


def dividirPorArtigo(paginas: list[str]) -> list[TrechoLei] | None:
    """Divide o texto por artigo, guardando a página onde cada parte começa. None se não parecer lei."""
    inicios: list[int] = []
    partesTexto: list[str] = []
    posicao = 0
    for pagina in paginas:
        inicios.append(posicao)
        partesTexto.append(pagina)
        posicao += len(pagina) + 1
    texto = "\n".join(partesTexto)
    artigos = list(PADRAO_ARTIGO.finditer(texto))
    if len(artigos) < MINIMO_ARTIGOS:
        return None

    def paginaDe(posicaoTexto: int) -> int:
        return bisect_right(inicios, posicaoTexto)

    trechos: list[TrechoLei] = []
    preambulo = texto[: artigos[0].start()]
    for parte, pedaco in enumerate(dividirEmPartes(preambulo)):
        trechos.append({"pagina": paginaDe(texto.find(pedaco)), "artigo": "", "parte": parte, "texto": pedaco})
    for indice, correspondencia in enumerate(artigos):
        fim = artigos[indice + 1].start() if indice + 1 < len(artigos) else len(texto)
        artigo = nomeArtigo(correspondencia.group(1), correspondencia.group(2))
        corpo = " ".join(texto[correspondencia.start() : fim].replace("\xa0", " ").split(" "))
        deslocamento = correspondencia.start()
        for parte, pedaco in enumerate(dividirEmPartes(corpo)):
            textoParte = pedaco if parte == 0 else f"Art. {artigo} (continuação)\n{pedaco}"
            trechos.append(
                {"pagina": paginaDe(deslocamento), "artigo": artigo, "parte": parte, "texto": textoParte}
            )
            deslocamento += len(pedaco)
    return trechos


def extrairReferencias(consulta: str) -> Referencia:
    artigos: list[str] = []
    for grupo in PADRAO_REFERENCIA.finditer(consulta):
        for numero in PADRAO_NUMERO_ARTIGO.finditer(grupo.group(1)):
            artigo = nomeArtigo(numero.group(1), numero.group(2))
            if artigo not in artigos:
                artigos.append(artigo)
    lei = None
    if correspondencia := PADRAO_LEI.search(consulta):
        lei = correspondencia.group(1).replace(".", "")
    elif PADRAO_CONSTITUICAO.search(consulta):
        lei = "constituicao"
    return Referencia(artigos=artigos, lei=lei)


def arquivoDaLei(arquivo: str, lei: str | None) -> bool:
    if lei is None:
        return True
    return lei in re.sub(r"[^a-z0-9]", "", arquivo.lower())
