"""Material de estudo vindo da web: busca o assunto, lê as melhores páginas e indexa como material do aluno.

Serve para quem só tem os tópicos do edital. Depois de indexadas, as páginas funcionam como um PDF:
questões e resumos citam o trecho, e o aluno pode remover a página em Materiais.
"""

import logging
import re
import sqlite3
import unicodedata
from contextlib import closing
from datetime import date
from pathlib import Path
from typing import TypedDict
from urllib.parse import urlsplit

from assistente.conhecimento import material, paginas, web
from assistente.infra import config
from assistente.seguranca.material import contemInjecao

ARQUIVO_BANCO = config.PASTA_DADOS / "estudo.db"
logger = logging.getLogger(__name__)

PAGINAS_POR_BUSCA = 3
LIMITE_DIARIO = 10
TAMANHO_LISTA_DE_CONTEUDO = 4000
MINIMO_ITENS_LISTA = 8
TAMANHO_MAXIMO_NOME = 60
EXTENSAO_ARQUIVO = ".html"

# Sites com conteúdo pago, de terceiros sem fonte ou que não são texto de estudo.
DOMINIOS_IGNORADOS = (
    "studocu.com",
    "passeidireto.com",
    "scribd.com",
    "brainly.com.br",
    "youtube.com",
    "facebook.com",
    "instagram.com",
    "tiktok.com",
    "x.com",
    "twitter.com",
    "linkedin.com",
)


class MaterialWeb(TypedDict):
    arquivo: str
    trechos: int
    url: str
    titulo: str
    assunto: str


class ErroMaterialWeb(Exception):
    """Falha que o aluno entende; `status` é o código HTTP que a API devolve."""

    def __init__(self, mensagem: str, status: int):
        super().__init__(mensagem)
        self.status = status


def abrirBanco() -> sqlite3.Connection:
    caminho = Path(ARQUIVO_BANCO)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    conexao = sqlite3.connect(caminho)
    conexao.execute(
        """
        CREATE TABLE IF NOT EXISTS buscas_web (
            usuarioId TEXT NOT NULL,
            dia TEXT NOT NULL,
            total INTEGER NOT NULL,
            PRIMARY KEY (usuarioId, dia)
        )
        """
    )
    return conexao


def registrarUso(usuarioId: str, hoje: date | None = None) -> None:
    """Conta a busca do dia; acima do limite recusa antes de gastar crédito do provedor."""
    dia = (hoje or date.today()).isoformat()
    # Uma instrução só: duas requisições ao mesmo tempo não passam juntas do limite.
    with closing(abrirBanco()) as conexao, conexao:
        cursor = conexao.execute(
            "INSERT INTO buscas_web (usuarioId, dia, total) VALUES (?, ?, 1) "
            "ON CONFLICT(usuarioId, dia) DO UPDATE SET total = total + 1 WHERE total < ?",
            (usuarioId, dia, LIMITE_DIARIO),
        )
        if cursor.rowcount == 0:
            raise ErroMaterialWeb(
                f"Você já fez {LIMITE_DIARIO} buscas de conteúdo na web hoje. Tente de novo amanhã.", 429
            )


def dominioIgnorado(url: str) -> bool:
    host = (urlsplit(url).hostname or "").lower()
    return any(host == dominio or host.endswith("." + dominio) for dominio in DOMINIOS_IGNORADOS)


def nomeArquivo(titulo: str, url: str, usados: set[str]) -> str:
    """Nome curto com cara de arquivo (`atos-administrativos.html`).

    O modelo copia nomes assim nas citações como copia `aula.pdf`; títulos longos com traços e vírgulas
    voltavam com a página grudada e a fonte era descartada. Só letras, números e hífen: um título
    malicioso não leva delimitador nem instrução para o cabeçalho do trecho.
    """
    semAcento = unicodedata.normalize("NFKD", titulo).encode("ascii", "ignore").decode().lower()
    palavras = re.findall(r"[a-z0-9]+", semAcento)
    base = "-".join(palavras)[:TAMANHO_MAXIMO_NOME].strip("-")
    if not base or contemInjecao(titulo):
        base = "-".join(re.findall(r"[a-z0-9]+", (urlsplit(url).hostname or "pagina").lower()))
    candidato, numero = f"{base}{EXTENSAO_ARQUIVO}", 2
    while candidato in usados:
        candidato, numero = f"{base}-{numero}{EXTENSAO_ARQUIVO}", numero + 1
    usados.add(candidato)
    return candidato


def nomesOcupados(usuarioId: str, urlsNovas: set[str]) -> set[str]:
    """Nomes que não podem ser sobrescritos: PDFs e páginas de outros links. A mesma página é substituída."""
    return {item["arquivo"] for item in material.listarArquivos(usuarioId) if item.get("url") not in urlsNovas}


def trechosSeguros(texto: str) -> list[str]:
    """Divide como um PDF e descarta trechos com cara de instrução escondida."""
    return [trecho for trecho in material.dividirTexto(texto) if not contemInjecao(trecho)]


def soListaDeConteudo(texto: str) -> bool:
    """Página que só repete a lista de tópicos (conteúdo programático): não ensina nada e vira questão sobre a lista."""
    curta = len(texto) < TAMANHO_LISTA_DE_CONTEUDO
    return curta and (texto.count(";") >= MINIMO_ITENS_LISTA or "conteúdo programático" in texto.casefold())


def adicionarDaWeb(usuarioId: str, assunto: str) -> list[MaterialWeb]:
    registrarUso(usuarioId)
    try:
        resultados = web.pesquisar(assunto)
    except web.ErroBuscaWeb as erro:
        raise ErroMaterialWeb(str(erro), 503) from erro
    # Lê uma página a mais: a que for só lista de conteúdo é descartada e a reserva entra no lugar.
    escolhidos = [r for r in resultados if not dominioIgnorado(r["url"])][: PAGINAS_POR_BUSCA + 1]
    if not escolhidos:
        raise ErroMaterialWeb(f'Não encontrei páginas sobre "{assunto}" na web. Tente outras palavras.', 404)
    textos = paginas.extrair([r["url"] for r in escolhidos])
    usados = nomesOcupados(usuarioId, {r["url"] for r in escolhidos})
    adicionados: list[MaterialWeb] = []
    for resultado in escolhidos:
        if len(adicionados) >= PAGINAS_POR_BUSCA:
            break
        texto = textos.get(resultado["url"], "")
        if soListaDeConteudo(texto):
            logger.info("Página só com lista de conteúdo descartada: %s", resultado["url"])
            continue
        trechos = trechosSeguros(texto)
        if not trechos:
            continue
        arquivo = nomeArquivo(resultado["titulo"], resultado["url"], usados)
        total = material.indexarTexto(
            usuarioId, arquivo, trechos, resultado["url"], titulo=resultado["titulo"], assunto=assunto
        )
        adicionados.append(
            MaterialWeb(
                arquivo=arquivo, trechos=total, url=resultado["url"], titulo=resultado["titulo"], assunto=assunto
            )
        )
    if not adicionados:
        raise ErroMaterialWeb(
            "Achei páginas sobre o assunto, mas não consegui ler o conteúdo delas. Tente outras palavras.", 404
        )
    return adicionados
