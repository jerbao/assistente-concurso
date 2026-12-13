"""Peças comuns das gerações estruturadas (resumos, plano): busca no material e chamada única ao modelo.

Toda falha vira `ErroGeracao` com mensagem que o estudante entende; a rota devolve 422.
"""

import asyncio
import logging
from typing import TypeVar

from pydantic import BaseModel

from assistente.conhecimento import material
from assistente.infra import config
from assistente.seguranca.material import neutralizarDelimitadores

LIMITE_LINHA_PROMPT = 300

logger = logging.getLogger(__name__)

Esquema = TypeVar("Esquema", bound=BaseModel)


class ErroGeracao(ValueError):
    """Falha que o estudante pode entender e resolver (sem material, modelo fora do ar...)."""


def linhaSegura(texto: str, delimitadores: tuple[str, ...] = ()) -> str:
    """Texto vindo do aluno ou do material, numa linha só, curto e sem fechar a cerca do prompt."""
    limpo = neutralizarDelimitadores(" ".join(texto.split()))
    for delimitador in delimitadores:
        limpo = limpo.replace(delimitador, "")
    return " ".join(limpo.split())[:LIMITE_LINHA_PROMPT]


async def buscarOuErro(usuarioId: str, consulta: str, k: int, arquivos: list[str] | None) -> list[material.Trecho]:
    try:
        trechos = await asyncio.to_thread(material.buscarTrechos, usuarioId, consulta, k, arquivos)
    except Exception as erro:
        logger.exception("Falha na busca do material")
        raise ErroGeracao("Não consegui consultar seu material agora. Tente de novo em instantes.") from erro
    if not trechos:
        raise ErroGeracao(
            f'Não achei nada sobre "{consulta}" no material escolhido. '
            "Envie um PDF sobre o assunto em Materiais ou escolha outro assunto."
        )
    return trechos


async def chamarEstruturado(modelo, esquema: type[Esquema], mensagens: list, maxTokens: int) -> Esquema:
    """Uma chamada com saída estruturada; `modelo` é injetado nos testes."""
    # Raciocínio desligado por padrão: ele saía da mesma cota de tokens e o modelo terminava sem responder.
    raciocinio = None if config.get_settings().RACIOCINIO_PLANO_RESUMO else False
    modeloUsado = modelo or config.criarModelo(maxTokens=maxTokens, raciocinio=raciocinio)
    try:
        resultado = await modeloUsado.with_structured_output(esquema).ainvoke(mensagens)
        if isinstance(resultado, dict):
            resultado = esquema.model_validate(resultado)
    except Exception as erro:
        logger.exception("Falha na geração estruturada (%s)", esquema.__name__)
        raise ErroGeracao("Não consegui gerar agora. Tente de novo em instantes.") from erro
    if resultado is None:
        raise ErroGeracao("O modelo não devolveu nada. Tente de novo em instantes.")
    return resultado
