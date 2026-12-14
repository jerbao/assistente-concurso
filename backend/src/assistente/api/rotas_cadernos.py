"""Cadernos de questões: criar (já com as primeiras questões), listar, abrir, gerar mais, responder e apagar."""

import asyncio
import logging
from datetime import date
from pathlib import PurePath
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Response
from pydantic import BaseModel, Field

from assistente.api.schemas import UsuarioId
from assistente.conhecimento import material
from assistente.estudo import cadernos, progresso, questoes

logger = logging.getLogger(__name__)
roteador = APIRouter(prefix="/cadernos", tags=["cadernos"])

IdHex = Annotated[str, Path(pattern=r"^[0-9a-f]{32}$")]


class PedidoCriarCaderno(cadernos.ConfiguracaoCaderno):
    nome: str = Field(default="", max_length=120)
    quantidade: int = Field(ge=1, le=questoes.QUANTIDADE_MAXIMA)
    materiais: list[str] | None = Field(default=None, max_length=200)


class PedidoCobertura(BaseModel):
    assunto: str = Field(min_length=1, max_length=cadernos.TAMANHO_MAXIMO_ASSUNTO)
    materiais: list[str] | None = Field(default=None, max_length=200)


class Cobertura(BaseModel):
    cobertos: list[str] = Field(description="Tópicos com trechos relacionados no material escolhido")
    semMaterial: list[str] = Field(description="Tópicos que o material não cobre: ficariam fora da prova")


class PedidoTopicos(BaseModel):
    materiais: list[str] = Field(min_length=1, max_length=200)


class TopicosDoMaterial(BaseModel):
    arquivo: str
    topicos: list[str] = Field(description="Títulos do PDF, já dentro dos limites do assunto de um caderno")


class PedidoMaisQuestoes(BaseModel):
    quantidade: int = Field(ge=1, le=questoes.QUANTIDADE_MAXIMA)


class PedidoResposta(BaseModel):
    alternativa: int = Field(ge=0, le=10)


class PedidoAvaliacao(BaseModel):
    avaliacao: cadernos.Avaliacao | None = None


class RespostaReporte(BaseModel):
    status: str


class TextoQuestao(BaseModel):
    texto: str


class PedidoRenomear(BaseModel):
    nome: str = Field(min_length=1, max_length=120)


def configuracaoLimpa(pedido: cadernos.ConfiguracaoCaderno) -> cadernos.ConfiguracaoCaderno:
    # Mesmo cuidado do PedidoEscopo: só o nome do arquivo, nunca um caminho.
    materiais = None if pedido.materiais is None else [PurePath(nome).name for nome in pedido.materiais]
    return cadernos.ConfiguracaoCaderno(
        # Espaços repetidos saem, mas a quebra de linha separa os tópicos.
        assunto="\n".join(" ".join(linha.split()) for linha in pedido.assunto.splitlines() if linha.strip()),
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


async def textoOu404(usuarioId: str, cadernoId: str, questaoId: str, campo) -> TextoQuestao:
    try:
        texto = await asyncio.to_thread(cadernos.textoDaQuestao, usuarioId, cadernoId, questaoId, campo)
    except LookupError as erro:
        raise HTTPException(status_code=404, detail="Questão não encontrada.") from erro
    return TextoQuestao(texto=texto)


@roteador.get("", response_model=list[cadernos.ResumoCaderno])
async def listarCadernos(usuarioId: UsuarioId) -> list[cadernos.ResumoCaderno]:
    return await asyncio.to_thread(cadernos.listarCadernos, usuarioId)


@roteador.post("/cobertura", response_model=Cobertura)
async def conferirCobertura(pedido: PedidoCobertura, usuarioId: UsuarioId) -> Cobertura:
    """Antes de gerar: quais tópicos do assunto o material escolhido cobre. Só embeddings, sem chamar o modelo."""
    limpa = configuracaoLimpa(cadernos.ConfiguracaoCaderno(assunto=pedido.assunto, materiais=pedido.materiais))
    try:
        busca = await asyncio.to_thread(questoes.buscarPorTopicos, usuarioId, limpa.assunto, 1, limpa.materiais)
    except Exception as erro:
        logger.exception("Falha ao conferir a cobertura do material")
        raise HTTPException(status_code=503, detail="Não consegui consultar seu material agora.") from erro
    return Cobertura(cobertos=busca.cobertos, semMaterial=busca.semMaterial)


@roteador.post("/topicos", response_model=list[TopicosDoMaterial])
async def topicosDoMaterial(pedido: PedidoTopicos, usuarioId: UsuarioId) -> list[TopicosDoMaterial]:
    """Títulos de página de cada PDF escolhido, para marcar tópicos (ou o PDF inteiro) no novo caderno."""
    arquivos = [PurePath(nome).name for nome in pedido.materiais]
    try:
        grupos = await asyncio.to_thread(
            material.topicosPorArquivo,
            usuarioId,
            arquivos,
            questoes.MAX_TOPICOS_ASSUNTO,
            questoes.TAMANHO_MAXIMO_ASSUNTO,
        )
    except Exception as erro:
        logger.exception("Falha ao listar os tópicos do material")
        raise HTTPException(status_code=503, detail="Não consegui consultar seu material agora.") from erro
    return [TopicosDoMaterial(**grupo) for grupo in grupos]


@roteador.post("", response_model=cadernos.Caderno)
async def criarCaderno(pedido: PedidoCriarCaderno, usuarioId: UsuarioId) -> cadernos.Caderno:
    """Gera as primeiras questões e só então salva o caderno: falha na geração não deixa caderno vazio."""
    configuracao = configuracaoLimpa(pedido)
    prova = await gerar(usuarioId, configuracao, pedido.quantidade, evitar=[])
    caderno = await asyncio.to_thread(
        cadernos.criarCaderno, usuarioId, configuracao, prova.questoes, prova.banca, pedido.nome
    )
    return cadernos.ocultarGabarito(caderno)


@roteador.get("/{cadernoId}", response_model=cadernos.Caderno)
async def abrirCaderno(cadernoId: IdHex, usuarioId: UsuarioId) -> cadernos.Caderno:
    return cadernos.ocultarGabarito(await asyncio.to_thread(abrirOu404, usuarioId, cadernoId))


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
        caderno = await asyncio.to_thread(cadernos.adicionarQuestoes, usuarioId, cadernoId, prova.questoes, prova.banca)
    except LookupError as erro:
        raise HTTPException(status_code=404, detail="Caderno não encontrado.") from erro
    except cadernos.ErroCaderno as erro:
        raise HTTPException(status_code=422, detail=str(erro)) from erro
    return cadernos.ocultarGabarito(caderno)


@roteador.get("/{cadernoId}/questoes/{questaoId}/dica", response_model=TextoQuestao)
async def verDica(cadernoId: IdHex, questaoId: IdHex, usuarioId: UsuarioId) -> TextoQuestao:
    return await textoOu404(usuarioId, cadernoId, questaoId, "dica")


@roteador.get("/{cadernoId}/questoes/{questaoId}/resolucao", response_model=TextoQuestao)
async def verResolucao(cadernoId: IdHex, questaoId: IdHex, usuarioId: UsuarioId) -> TextoQuestao:
    """Pedir a resolução antes de responder revela a resposta: é escolha do aluno, como na prova impressa."""
    return await textoOu404(usuarioId, cadernoId, questaoId, "resolucao")


@roteador.post("/{cadernoId}/questoes/{questaoId}/resposta", response_model=cadernos.Correcao)
async def responderQuestao(
    cadernoId: IdHex, questaoId: IdHex, pedido: PedidoResposta, usuarioId: UsuarioId
) -> cadernos.Correcao:
    """Corrige no servidor, trava a questão e registra no desempenho (tópico da questão ou do caderno)."""
    caderno = await asyncio.to_thread(abrirOu404, usuarioId, cadernoId)
    try:
        correcao = await asyncio.to_thread(cadernos.responder, usuarioId, cadernoId, questaoId, pedido.alternativa)
    except LookupError as erro:
        raise HTTPException(status_code=404, detail="Questão não encontrada.") from erro
    except cadernos.ErroCaderno as erro:
        raise HTTPException(status_code=409, detail=str(erro)) from erro
    questao = next((q for q in caderno.questoes if q.id == questaoId), None)
    topico = (questao.topico if questao else None) or questoes.resumoAssunto(caderno.configuracao.assunto)
    # A questão já está travada; se o registro no desempenho falhar, a correção ainda volta para o aluno.
    try:
        await asyncio.to_thread(progresso.registrarResposta, usuarioId, topico, correcao.acertou, date.today())
    except Exception:
        logger.exception("Falha ao registrar resposta do caderno %s no desempenho", cadernoId)
    return correcao


@roteador.put("/{cadernoId}/questoes/{questaoId}/avaliacao", response_model=PedidoAvaliacao)
async def avaliarQuestao(
    cadernoId: IdHex, questaoId: IdHex, pedido: PedidoAvaliacao, usuarioId: UsuarioId
) -> PedidoAvaliacao:
    """Gostei / não gostei da questão; `null` desfaz."""
    if not await asyncio.to_thread(cadernos.avaliar, usuarioId, cadernoId, questaoId, pedido.avaliacao):
        raise HTTPException(status_code=404, detail="Questão não encontrada.")
    return pedido


@roteador.post("/{cadernoId}/questoes/{questaoId}/reporte", response_model=RespostaReporte)
async def reportarQuestao(
    cadernoId: IdHex, questaoId: IdHex, pedido: cadernos.Reporte, usuarioId: UsuarioId
) -> RespostaReporte:
    try:
        await asyncio.to_thread(cadernos.reportar, usuarioId, cadernoId, questaoId, pedido)
    except LookupError as erro:
        raise HTTPException(status_code=404, detail="Questão não encontrada.") from erro
    except cadernos.ErroCaderno as erro:
        raise HTTPException(status_code=409, detail=str(erro)) from erro
    return RespostaReporte(status="reportado")


@roteador.patch("/{cadernoId}", response_model=cadernos.ResumoCaderno)
async def renomearCaderno(cadernoId: IdHex, pedido: PedidoRenomear, usuarioId: UsuarioId) -> cadernos.ResumoCaderno:
    try:
        achou = await asyncio.to_thread(cadernos.renomearCaderno, usuarioId, cadernoId, pedido.nome)
    except cadernos.ErroCaderno as erro:
        raise HTTPException(status_code=422, detail=str(erro)) from erro
    if not achou:
        raise HTTPException(status_code=404, detail="Caderno não encontrado.")
    return cadernos.ocultarGabarito(await asyncio.to_thread(abrirOu404, usuarioId, cadernoId))


@roteador.delete("/{cadernoId}", status_code=204)
async def apagarCaderno(cadernoId: IdHex, usuarioId: UsuarioId) -> Response:
    if not await asyncio.to_thread(cadernos.apagarCaderno, usuarioId, cadernoId):
        raise HTTPException(status_code=404, detail="Caderno não encontrado.")
    return Response(status_code=204)
