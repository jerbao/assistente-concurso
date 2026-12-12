"""Gerações estruturadas fora do chat: resumo em seções com fonte e plano de estudos por semana e dia."""

from pathlib import PurePath

from fastapi import APIRouter, HTTPException
from pydantic import Field

from assistente.api.schemas import UsuarioId
from assistente.estudo import plano, resumos
from assistente.estudo.geracao import ErroGeracao

roteador = APIRouter(tags=["estudo"])


def nomesDeArquivo(materiais: list[str] | None) -> list[str] | None:
    # Só o nome: o índice guarda o nome original do PDF, nunca um caminho.
    return None if materiais is None else [PurePath(nome).name for nome in materiais]


class PedidoResumo(resumos.ConfiguracaoResumo):
    materiais: list[str] | None = Field(default=None, max_length=200)


class PedidoPlano(plano.ConfiguracaoPlano):
    materiais: list[str] | None = Field(default=None, max_length=200)
    usarEdital: bool = False


@roteador.post("/resumos", response_model=resumos.Resumo)
async def gerarResumo(pedido: PedidoResumo, usuarioId: UsuarioId) -> resumos.Resumo:
    configuracao = resumos.ConfiguracaoResumo(assunto=pedido.assunto, estilo=pedido.estilo)
    try:
        return await resumos.gerarResumo(usuarioId, configuracao, nomesDeArquivo(pedido.materiais))
    except ErroGeracao as erro:
        raise HTTPException(status_code=422, detail=str(erro)) from erro


@roteador.post("/plano", response_model=plano.Plano)
async def gerarPlano(pedido: PedidoPlano, usuarioId: UsuarioId) -> plano.Plano:
    configuracao = plano.ConfiguracaoPlano(
        horasSemana=pedido.horasSemana, dataProva=pedido.dataProva, dificuldades=pedido.dificuldades
    )
    try:
        return await plano.gerarPlano(usuarioId, configuracao, nomesDeArquivo(pedido.materiais), pedido.usarEdital)
    except ErroGeracao as erro:
        raise HTTPException(status_code=422, detail=str(erro)) from erro
