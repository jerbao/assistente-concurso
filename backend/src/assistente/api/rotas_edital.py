import asyncio
import tempfile
import threading
from datetime import date
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, StringConstraints, ValidationError

from assistente.api import tarefas
from assistente.api.schemas import RespostaConfirmacaoEdital, RespostaUploadEdital, UsuarioId
from assistente.conhecimento import web
from assistente.conhecimento.edital import download, extracao, leitura, manual, repositorio
from assistente.conhecimento.edital.modelos import Edital, ErroExtracao, Nome, NomeCargo, ResultadoExtracao

roteador = APIRouter(prefix="/edital", tags=["edital"])


class PedidoExtracao(BaseModel):
    cargo: NomeCargo


class PedidoBusca(BaseModel):
    descricao: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=web.TAMANHO_MAXIMO_CONSULTA)
    ]


class LinkEncontrado(BaseModel):
    titulo: str
    url: str


class PedidoUrl(BaseModel):
    url: str = Field(min_length=1, max_length=download.TAMANHO_MAXIMO_URL)


class PedidoManual(BaseModel):
    banca: Nome
    cargo: NomeCargo
    dataProva: date | None = None
    orgao: str | None = Field(default=None, max_length=300)
    disciplinas: str = Field(max_length=50_000)


def erroParaHttp(erro: Exception) -> HTTPException:
    return HTTPException(status_code=422, detail=str(erro))


def _lerPdf(conteudo: bytes, parar: threading.Event) -> list[str]:
    with tempfile.NamedTemporaryFile(suffix=".pdf") as temporario:
        temporario.write(conteudo)
        temporario.flush()
        return leitura.lerPaginas(Path(temporario.name), parar)


async def _lerPdfCancelavel(conteudo: bytes) -> list[str]:
    parar = threading.Event()
    try:
        return await asyncio.to_thread(_lerPdf, conteudo, parar)
    finally:
        parar.set()


async def resumirEdital(usuarioId: str, conteudo: bytes) -> RespostaUploadEdital:
    try:
        paginas = await _lerPdfCancelavel(conteudo)
        resumo = await extracao.extrairResumo(paginas)
    except ErroExtracao as erro:
        raise erroParaHttp(erro) from erro
    await asyncio.to_thread(repositorio.salvarRascunho, usuarioId, paginas)
    return RespostaUploadEdital(tipo="edital", resumo=resumo)


async def processarEnvioEdital(usuarioId: str, conteudo: bytes) -> tarefas.RespostaTarefa:
    """Responde na hora; ler o PDF e achar os cargos fica na tarefa. Nada é salvo como edital."""
    tarefas.exigirLivre(usuarioId)
    await asyncio.to_thread(repositorio.apagarRascunho, usuarioId)
    return tarefas.iniciar(usuarioId, resumirEdital(usuarioId, conteudo))


@roteador.post("/url", response_model=tarefas.RespostaTarefa, status_code=202)
async def enviarEditalPorLink(pedido: PedidoUrl, usuarioId: UsuarioId) -> tarefas.RespostaTarefa:
    """Baixa o PDF do link (só ação do usuário, nunca do agente) e segue o mesmo fluxo do upload."""
    tarefas.exigirLivre(usuarioId)
    try:
        conteudo = await download.baixarPdf(pedido.url)
    except download.ErroDownload as erro:
        raise HTTPException(status_code=erro.status, detail=str(erro)) from erro
    return await processarEnvioEdital(usuarioId, conteudo)


@roteador.post("/buscar", response_model=list[LinkEncontrado])
async def buscarEdital(pedido: PedidoBusca, usuarioId: UsuarioId) -> list[LinkEncontrado]:
    """Procura o edital na web e devolve só título e link; o PDF só é baixado se o usuário enviar o link em /edital/url."""
    consulta = pedido.descricao if "edital" in pedido.descricao.lower() else f"{pedido.descricao} edital"
    try:
        resultados = await asyncio.to_thread(web.pesquisar, consulta)
    except web.ErroBuscaWeb as erro:
        raise HTTPException(status_code=503, detail=str(erro)) from erro
    return [LinkEncontrado(titulo=r["titulo"], url=r["url"]) for r in resultados]


@roteador.get("", response_model=Edital)
async def consultarEdital(usuarioId: UsuarioId) -> Edital:
    edital = await asyncio.to_thread(repositorio.carregarEdital, usuarioId)
    if edital is None:
        raise HTTPException(status_code=404, detail="Nenhum edital cadastrado.")
    return edital


class RespostaRemocaoEdital(BaseModel):
    status: str


@roteador.delete("", response_model=RespostaRemocaoEdital)
async def removerEdital(usuarioId: UsuarioId) -> RespostaRemocaoEdital:
    """Apaga o edital confirmado e o PDF lido ainda sem confirmar; o material de estudo continua."""
    removido = await asyncio.to_thread(repositorio.apagarEdital, usuarioId)
    await asyncio.to_thread(repositorio.apagarRascunho, usuarioId)
    if not removido:
        raise HTTPException(status_code=404, detail="Nenhum edital cadastrado.")
    return RespostaRemocaoEdital(status="removido")


async def extrairCargo(paginas: list[str], cargo: str) -> ResultadoExtracao:
    try:
        return await extracao.extrairCargo(paginas, cargo)
    except ErroExtracao as erro:
        raise erroParaHttp(erro) from erro


@roteador.post("/extrair", response_model=tarefas.RespostaTarefa, status_code=202)
async def extrairEdital(
    pedido: PedidoExtracao,
    usuarioId: UsuarioId,
) -> tarefas.RespostaTarefa:
    """A extração do cargo passa de minuto; o resultado sai em GET /tarefas/{id} (ResultadoExtracao)."""
    paginas = await asyncio.to_thread(repositorio.carregarRascunho, usuarioId)
    if paginas is None:
        raise HTTPException(status_code=404, detail="Envie o PDF do edital antes de escolher o cargo.")
    return tarefas.iniciar(usuarioId, extrairCargo(paginas, pedido.cargo))


@roteador.post("/confirmar", response_model=RespostaConfirmacaoEdital)
async def confirmarEdital(
    edital: Edital,
    usuarioId: UsuarioId,
) -> RespostaConfirmacaoEdital:
    await asyncio.to_thread(repositorio.salvarEdital, usuarioId, edital)
    return RespostaConfirmacaoEdital(status="salvo", edital=edital)


@roteador.post("/manual", response_model=RespostaConfirmacaoEdital)
async def cadastrarManual(
    pedido: PedidoManual,
    usuarioId: UsuarioId,
) -> RespostaConfirmacaoEdital:
    try:
        disciplinas = manual.lerDisciplinas(pedido.disciplinas)
        edital = Edital(
            banca=pedido.banca,
            cargo=pedido.cargo,
            dataProva=pedido.dataProva,
            orgao=pedido.orgao,
            disciplinas=disciplinas,
        )
    except ValidationError as erro:
        raise HTTPException(status_code=422, detail="Disciplinas inválidas: confira nomes e tópicos.") from erro
    except ValueError as erro:
        raise erroParaHttp(erro) from erro
    await asyncio.to_thread(repositorio.salvarEdital, usuarioId, edital)
    return RespostaConfirmacaoEdital(status="salvo", edital=edital)
