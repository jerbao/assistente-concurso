"""Cria o plano de estudos a partir do chat. Troca o plano atual: fica atrás da aprovação do estudante."""

import asyncio
import json
import logging
from pathlib import PurePath

from mcp.server.fastmcp import FastMCP
from pydantic import ValidationError

from assistente.estudo import perfil, plano
from assistente.estudo.geracao import ErroGeracao

logger = logging.getLogger(__name__)

PRIORIDADES_NO_CARTAO = 3
VALORES_INVALIDOS = "Confira os valores do plano: horas por semana de 1 a 60 e data da prova no formato AAAA-MM-DD."


def perfilDoPedido(
    atual: perfil.Perfil, horasSemana: int, dataProva: str, dificuldades: str, observacoes: str
) -> perfil.Perfil:
    """O perfil salvo, com o que o estudante disse no chat por cima; campo vazio mantém o salvo."""
    mudancas: dict = {}
    if horasSemana:
        mudancas["horasSemana"] = horasSemana
    if dataProva.strip():
        mudancas["dataProva"] = dataProva.strip()
    if dificuldades.strip():
        mudancas["dificuldades"] = dificuldades
    if observacoes.strip():
        mudancas["observacoes"] = observacoes
    return perfil.Perfil.model_validate({**atual.model_dump(), **mudancas})


async def criarPlano(
    usuarioId: str,
    horasSemana: int = 0,
    dataProva: str = "",
    dificuldades: str = "",
    observacoes: str = "",
    arquivos: list[str] | None = None,
    usarEdital: bool = True,
) -> str:
    atual = await asyncio.to_thread(perfil.carregarPerfil, usuarioId)
    try:
        novo = perfilDoPedido(atual, horasSemana, dataProva, dificuldades, observacoes)
    except ValidationError:
        return VALORES_INVALIDOS
    nomes = None if arquivos is None else [PurePath(nome).name for nome in arquivos]
    try:
        gerado = await plano.gerarPlano(usuarioId, novo, nomes, usarEdital)
    except ErroGeracao as erro:
        return str(erro)
    except Exception:
        logger.exception("Falha ao gerar o plano pelo chat")
        return "Não consegui montar o plano agora. Tente de novo em instantes."
    # Só depois do plano pronto: um pedido que falhou não troca o perfil salvo.
    await asyncio.to_thread(perfil.salvarPerfil, usuarioId, novo)
    diasDeEstudo = [dia for dia in gerado.dias if not dia.folga and dia.blocos]
    resumo = {
        "id": gerado.id,
        "dias": len(diasDeEstudo),
        "horasSemana": gerado.horasSemana,
        "dataProva": gerado.dataProva.isoformat() if gerado.dataProva else None,
        "prioridades": [a.nome for a in gerado.assuntos[:PRIORIDADES_NO_CARTAO]],
    }
    return json.dumps({"plano": resumo}, ensure_ascii=False)


DESCRICAO = (
    "Monta e salva o plano de estudos do estudante na tela Plano, no lugar do plano atual. Passe só o que o "
    "estudante disse: horasSemana (1 a 60), dataProva (AAAA-MM-DD), dificuldades (assuntos em que tem "
    "dificuldade) e observacoes (como quer o plano). O que não foi dito fica vazio e vem do perfil salvo. "
    "O estudante confirma antes de gerar."
)


def registrar(servidor: FastMCP) -> None:
    servidor.tool(description=DESCRICAO)(criarPlano)
