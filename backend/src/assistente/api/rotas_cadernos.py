"""Cadernos de questões: criar (já com as primeiras questões), listar, abrir, gerar mais, responder e apagar."""

import asyncio
import logging
from datetime import date
from pathlib import PurePath
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Response
from pydantic import BaseModel, Field

from assistente.api.schemas import UsuarioId
from assistente.estudo import cadernos, progresso, questoes

logger = logging.getLogger(__name__)
roteador = APIRouter(prefix="/cadernos", tags=["cadernos"])

IdHex = Annotated[str, Path(pattern=r"^[0-9a-f]{32}$")]


class PedidoCriarCaderno(cadernos.ConfiguracaoCaderno):
    nome: str = Field(default="", max_length=120)
    quantidade: int = Field(ge=1, le=questoes.QUANTIDADE_MAXIMA)
    materiais: list[str] | None = Field(default=None, max_length=200)


class PedidoMaisQuestoes(BaseModel):
    quantidade: int = Field(ge=1, le=questoes.QUANTIDADE_MAXIMA)


class PedidoResposta(BaseModel):
    alternativa: int = Field(ge=0, le=10)


class PedidoRenomear(BaseModel):
    nome: str = Field(min_length=1, max_length=120)


def configuracaoLimpa(pedido: PedidoCriarCaderno) -> cadernos.ConfiguracaoCaderno:
    # Mesmo cuidado do PedidoEscopo: só o nome do arquivo, nunca um caminho.
    materiais = None if pedido.materiais is None else [PurePath(nome).name for nome in pedido.materiais]
    return cadernos.ConfiguracaoCaderno(
        assunto=" ".join(pedido.assunto.split()),
        dificuldade=pedido.dificuldade,
        tipo=pedido.tipo,
        materiais=materiais,
        usarEdital=pedido.usarEdital,
    )


async def gerar(usuarioId: str, configuracao: cadernos.ConfiguracaoCaderno, quantidade: int, evitar: list[str]):
    pedido = questoes.ConfiguracaoQuestoes(
        assunto=configuracao.assunto,
        quantidade=quantidade,
        dificuldade=configuracao.dificuldade,
        tipo=configuracao.tipo,
    )
    try:
        return await questoes.gerarQuestoes(
            usuarioId, pedido, configuracao.materiais, configuracao.usarEdital, evitar=evitar
        )
    except questoes.ErroQuestoes as erro:
        raise HTTPException(status_code=422, detail=str(erro)) from erro


def abrirOu404(usuarioId: str, cadernoId: str) -> cadernos.Caderno:
    caderno = cadernos.carregarCaderno(usuarioId, cadernoId)
    if caderno is None:
        raise HTTPException(status_code=404, detail="Caderno não encontrado.")
    return caderno


@roteador.get("", response_model=list[cadernos.ResumoCaderno])
async def listarCadernos(usuarioId: UsuarioId) -> list[cadernos.ResumoCaderno]:
    return await asyncio.to_thread(cadernos.listarCadernos, usuarioId)


@roteador.post("", response_model=cadernos.Caderno)
async def criarCaderno(pedido: PedidoCriarCaderno, usuarioId: UsuarioId) -> cadernos.Caderno:
    """Gera as primeiras questões e só então salva o caderno: falha na geração não deixa caderno vazio."""
    configuracao = configuracaoLimpa(pedido)
    prova = await gerar(usuarioId, configuracao, pedido.quantidade, evitar=[])
    return await asyncio.to_thread(
        cadernos.criarCaderno, usuarioId, configuracao, prova.questoes, prova.banca, pedido.nome
    )


@roteador.get("/{cadernoId}", response_model=cadernos.Caderno)
async def abrirCaderno(cadernoId: IdHex, usuarioId: UsuarioId) -> cadernos.Caderno:
    return await asyncio.to_thread(abrirOu404, usuarioId, cadernoId)


@roteador.post("/{cadernoId}/questoes", response_model=cadernos.Caderno)
async def gerarMaisQuestoes(cadernoId: IdHex, pedido: PedidoMaisQuestoes, usuarioId: UsuarioId) -> cadernos.Caderno:
    caderno = await asyncio.to_thread(abrirOu404, usuarioId, cadernoId)
    if caderno.total >= cadernos.LIMITE_QUESTOES_CADERNO:
        raise HTTPException(
            status_code=422,
            detail=f"Este caderno já tem {cadernos.LIMITE_QUESTOES_CADERNO} questões. Crie outro caderno.",
        )
    evitar = [q.enunciado for q in caderno.questoes]
    prova = await gerar(usuarioId, caderno.configuracao, pedido.quantidade, evitar)
    try:
        return await asyncio.to_thread(cadernos.adicionarQuestoes, usuarioId, cadernoId, prova.questoes, prova.banca)
    except LookupError as erro:
        raise HTTPException(status_code=404, detail="Caderno não encontrado.") from erro
    except cadernos.ErroCaderno as erro:
        raise HTTPException(status_code=422, detail=str(erro)) from erro


@roteador.post("/{cadernoId}/questoes/{questaoId}/resposta", response_model=cadernos.Correcao)
async def responderQuestao(
    cadernoId: IdHex, questaoId: IdHex, pedido: PedidoResposta, usuarioId: UsuarioId
) -> cadernos.Correcao:
    """Corrige no servidor, trava a questão e registra no desempenho (tópico = assunto do caderno)."""
    caderno = await asyncio.to_thread(abrirOu404, usuarioId, cadernoId)
    try:
        correcao = await asyncio.to_thread(cadernos.responder, usuarioId, cadernoId, questaoId, pedido.alternativa)
    except LookupError as erro:
        raise HTTPException(status_code=404, detail="Questão não encontrada.") from erro
    except cadernos.ErroCaderno as erro:
        raise HTTPException(status_code=409, detail=str(erro)) from erro
    # A questão já está travada; se o registro no desempenho falhar, a correção ainda volta para o aluno.
    try:
        await asyncio.to_thread(
            progresso.registrarResposta, usuarioId, caderno.configuracao.assunto, correcao.acertou, date.today()
        )
    except Exception:
        logger.exception("Falha ao registrar resposta do caderno %s no desempenho", cadernoId)
    return correcao


@roteador.patch("/{cadernoId}", response_model=cadernos.ResumoCaderno)
async def renomearCaderno(cadernoId: IdHex, pedido: PedidoRenomear, usuarioId: UsuarioId) -> cadernos.ResumoCaderno:
    try:
        achou = await asyncio.to_thread(cadernos.renomearCaderno, usuarioId, cadernoId, pedido.nome)
    except cadernos.ErroCaderno as erro:
        raise HTTPException(status_code=422, detail=str(erro)) from erro
    if not achou:
        raise HTTPException(status_code=404, detail="Caderno não encontrado.")
    return await asyncio.to_thread(abrirOu404, usuarioId, cadernoId)


@roteador.delete("/{cadernoId}", status_code=204)
async def apagarCaderno(cadernoId: IdHex, usuarioId: UsuarioId) -> Response:
    if not await asyncio.to_thread(cadernos.apagarCaderno, usuarioId, cadernoId):
        raise HTTPException(status_code=404, detail="Caderno não encontrado.")
    return Response(status_code=204)
