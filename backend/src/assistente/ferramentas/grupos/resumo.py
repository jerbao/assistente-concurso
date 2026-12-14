"""Cria um resumo a partir do chat: uma chamada ao modelo, salvo na tela Resumos pelo cartão da resposta."""

import json
import logging
from pathlib import PurePath

from mcp.server.fastmcp import FastMCP
from pydantic import ValidationError

from assistente.estudo import resumos
from assistente.estudo.geracao import ErroGeracao
from assistente.estudo.resumos import EstiloResumo

logger = logging.getLogger(__name__)

SEM_PDF_ESCOLHIDO = (
    "Para resumir o PDF inteiro, escolha na base da conversa só o PDF que você quer resumir e peça de novo."
)


def nomeDosArquivos(arquivos: list[str]) -> str:
    return " e ".join(PurePath(nome).stem for nome in arquivos)[:300]


async def criarResumo(
    usuarioId: str,
    assunto: str = "",
    estilo: EstiloResumo = "topicos",
    pdfInteiro: bool = False,
    arquivos: list[str] | None = None,
) -> str:
    nomes = None if arquivos is None else [PurePath(nome).name for nome in arquivos]
    if pdfInteiro and not nomes:
        return SEM_PDF_ESCOLHIDO
    rotulo = nomeDosArquivos(nomes) if pdfInteiro and nomes else " ".join(assunto.split())
    if not rotulo:
        return "Diga o assunto do resumo."
    try:
        configuracao = resumos.ConfiguracaoResumo(assunto=rotulo, estilo=estilo, pdfInteiro=pdfInteiro)
    except ValidationError:
        return "O assunto ficou grande demais. Resuma o pedido em uma frase."
    try:
        resumo = await resumos.gerarResumo(usuarioId, configuracao, nomes)
    except ErroGeracao as erro:
        return str(erro)
    except Exception:
        logger.exception("Falha ao gerar o resumo pelo chat")
        return "Não consegui gerar o resumo agora. Tente de novo em instantes."
    return json.dumps({"resumo": resumo.model_dump(mode="json")}, ensure_ascii=False)


DESCRICAO = (
    "Cria um resumo do material do estudante, salvo na tela Resumos. Recebe assunto (uma frase descritiva "
    "com os termos do material, nunca uma palavra solta), estilo (esquematico, topicos ou detalhado; padrão "
    "topicos) e pdfInteiro (true quando o estudante pede o PDF, a aula ou o material inteiro; aí o assunto "
    "pode ir vazio). Use só quando o estudante pedir um resumo; para explicar uma dúvida, use buscarNoMaterial."
)


def registrar(servidor: FastMCP) -> None:
    servidor.tool(description=DESCRICAO)(criarResumo)
