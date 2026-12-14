"""Gerações estruturadas fora do chat: resumo em seções com fonte, perfil e plano de estudos diário."""

from datetime import date
from pathlib import PurePath

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from assistente.api.schemas import UsuarioId
from assistente.estudo import perfil, plano, resumos
from assistente.estudo.cronograma import Avaliacao
from assistente.estudo.geracao import ErroGeracao
from assistente.estudo.preferencias import Preferencias

roteador = APIRouter(tags=["estudo"])


def nomesDeArquivo(materiais: list[str] | None) -> list[str] | None:
    # Só o nome: o índice guarda o nome original do PDF, nunca um caminho.
    return None if materiais is None else [PurePath(nome).name for nome in materiais]


class PedidoResumo(resumos.ConfiguracaoResumo):
    materiais: list[str] | None = Field(default=None, max_length=200)


class PedidoPlano(perfil.Perfil):
    materiais: list[str] | None = Field(default=None, max_length=200)
    usarEdital: bool = False


class PedidoTempoHoje(BaseModel):
    minutos: int | None = Field(default=None, ge=0, le=720)


class PedidoFixar(BaseModel):
    fixado: bool


class PedidoFolga(BaseModel):
    folga: bool


class PedidoBloco(BaseModel):
    feito: bool
    avaliacao: Avaliacao | None = None


def erro422(erro: ErroGeracao) -> HTTPException:
    return HTTPException(status_code=422, detail=str(erro))


@roteador.post("/resumos", response_model=resumos.Resumo)
async def gerarResumo(pedido: PedidoResumo, usuarioId: UsuarioId) -> resumos.Resumo:
    configuracao = resumos.ConfiguracaoResumo(
        assunto=pedido.assunto, estilo=pedido.estilo, pdfInteiro=pedido.pdfInteiro
    )
    try:
        return await resumos.gerarResumo(usuarioId, configuracao, nomesDeArquivo(pedido.materiais))
    except ErroGeracao as erro:
        raise erro422(erro) from erro


@roteador.get("/perfil", response_model=perfil.Perfil)
def lerPerfil(usuarioId: UsuarioId) -> perfil.Perfil:
    return perfil.carregarPerfil(usuarioId)


@roteador.put("/perfil", response_model=perfil.Perfil)
def salvarPerfil(dados: perfil.Perfil, usuarioId: UsuarioId) -> perfil.Perfil:
    return perfil.salvarPerfil(usuarioId, dados)


@roteador.post("/plano", response_model=plano.Plano)
async def gerarPlano(pedido: PedidoPlano, usuarioId: UsuarioId) -> plano.Plano:
    perfilEstudo = perfil.Perfil.model_validate(pedido.model_dump(include=set(perfil.Perfil.model_fields)))
    perfil.salvarPerfil(usuarioId, perfilEstudo)
    try:
        return await plano.gerarPlano(usuarioId, perfilEstudo, nomesDeArquivo(pedido.materiais), pedido.usarEdital)
    except ErroGeracao as erro:
        raise erro422(erro) from erro


@roteador.get("/plano", response_model=plano.Plano | None)
def lerPlano(usuarioId: UsuarioId) -> plano.Plano | None:
    return plano.carregar(usuarioId)


@roteador.put("/plano/hoje", response_model=plano.Plano)
def definirTempoHoje(pedido: PedidoTempoHoje, usuarioId: UsuarioId) -> plano.Plano:
    try:
        return plano.definirTempoHoje(usuarioId, pedido.minutos)
    except ErroGeracao as erro:
        raise erro422(erro) from erro


@roteador.put("/plano/assuntos/{assuntoId}", response_model=plano.Plano)
def fixarAssunto(assuntoId: str, pedido: PedidoFixar, usuarioId: UsuarioId) -> plano.Plano:
    try:
        return plano.fixarAssunto(usuarioId, assuntoId, pedido.fixado)
    except ErroGeracao as erro:
        raise erro422(erro) from erro


@roteador.put("/plano/blocos/{blocoId}", response_model=plano.Plano)
def marcarBloco(blocoId: str, pedido: PedidoBloco, usuarioId: UsuarioId) -> plano.Plano:
    try:
        return plano.marcarBloco(usuarioId, blocoId, pedido.feito, pedido.avaliacao)
    except ErroGeracao as erro:
        raise erro422(erro) from erro


@roteador.put("/plano/folgas/{data}", response_model=plano.Plano)
def definirFolga(data: date, pedido: PedidoFolga, usuarioId: UsuarioId) -> plano.Plano:
    try:
        return plano.definirFolga(usuarioId, data, pedido.folga)
    except ErroGeracao as erro:
        raise erro422(erro) from erro


@roteador.put("/plano/preferencias", response_model=plano.Plano)
def definirPreferencias(pedido: Preferencias, usuarioId: UsuarioId) -> plano.Plano:
    try:
        return plano.definirPreferencias(usuarioId, pedido)
    except ErroGeracao as erro:
        raise erro422(erro) from erro
