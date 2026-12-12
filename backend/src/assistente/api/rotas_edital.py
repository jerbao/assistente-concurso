import asyncio
from datetime import date
from pathlib import Path

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field, ValidationError

from assistente.conhecimento.edital import extracao, leitura, manual, repositorio
from assistente.conhecimento.edital.modelos import Edital, ErroExtracao, Nome, NomeCargo

roteador = APIRouter(prefix="/edital", tags=["edital"])


class PedidoExtracao(BaseModel):
    cargo: NomeCargo


class PedidoManual(BaseModel):
    banca: Nome
    cargo: NomeCargo
    dataProva: date | None = None
    orgao: str | None = Field(default=None, max_length=300)
    disciplinas: str = Field(max_length=50_000)


def erroParaHttp(erro: Exception) -> HTTPException:
    return HTTPException(status_code=422, detail=str(erro))


async def processarEnvioEdital(usuarioId: str, caminho: Path) -> dict:
    """Lê o PDF, guarda as páginas como rascunho e devolve os cargos encontrados. Nada é salvo como edital."""
    await asyncio.to_thread(repositorio.apagarRascunho, usuarioId)
    try:
        paginas = await asyncio.to_thread(leitura.lerPaginas, caminho)
        resumo = await extracao.extrairResumo(paginas)
    except ErroExtracao as erro:
        raise erroParaHttp(erro) from erro
    await asyncio.to_thread(repositorio.salvarRascunho, usuarioId, paginas)
    return {"tipo": "edital", "resumo": resumo.model_dump(mode="json")}


@roteador.get("")
async def consultarEdital(usuarioId: str = Header(..., alias="X-Usuario")) -> dict:
    edital = await asyncio.to_thread(repositorio.carregarEdital, usuarioId)
    if edital is None:
        raise HTTPException(status_code=404, detail="Nenhum edital cadastrado.")
    return edital.model_dump(mode="json")


@roteador.post("/extrair")
async def extrairEdital(
    pedido: PedidoExtracao,
    usuarioId: str = Header(..., alias="X-Usuario"),
) -> dict:
    paginas = await asyncio.to_thread(repositorio.carregarRascunho, usuarioId)
    if paginas is None:
        raise HTTPException(status_code=404, detail="Envie o PDF do edital antes de escolher o cargo.")
    try:
        resultado = await extracao.extrairCargo(paginas, pedido.cargo)
    except ErroExtracao as erro:
        raise erroParaHttp(erro) from erro
    return resultado.model_dump(mode="json")


@roteador.post("/confirmar")
async def confirmarEdital(
    edital: Edital,
    usuarioId: str = Header(..., alias="X-Usuario"),
) -> dict:
    await asyncio.to_thread(repositorio.salvarEdital, usuarioId, edital)
    return {"status": "salvo", "edital": edital.model_dump(mode="json")}


@roteador.post("/manual")
async def cadastrarManual(
    pedido: PedidoManual,
    usuarioId: str = Header(..., alias="X-Usuario"),
) -> dict:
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
    return {"status": "salvo", "edital": edital.model_dump(mode="json")}
