"""Cria um caderno de questões a partir do chat. Gasta modelo: fica atrás da aprovação do estudante."""

import asyncio
import json
import logging
from pathlib import PurePath

from mcp.server.fastmcp import FastMCP

from assistente.estudo import cadernos, questoes
from assistente.estudo.questoes import Dificuldade, TipoQuestao

logger = logging.getLogger(__name__)

QUANTIDADE_MAXIMA = questoes.QUANTIDADE_MAXIMA


def configuracaoDoPedido(
    assunto: str, tipo: TipoQuestao, dificuldade: Dificuldade, arquivos: list[str] | None, usarEdital: bool
) -> cadernos.ConfiguracaoCaderno:
    # Mesmo cuidado da rota /cadernos: só o nome do arquivo e tópicos aparados, um por linha.
    return cadernos.ConfiguracaoCaderno(
        assunto="\n".join(" ".join(linha.split()) for linha in assunto.splitlines() if linha.strip()),
        dificuldade=dificuldade,
        tipo=tipo,
        materiais=None if arquivos is None else [PurePath(nome).name for nome in arquivos],
        usarEdital=usarEdital,
    )


async def criarCaderno(
    usuarioId: str,
    assunto: str,
    quantidade: int,
    tipo: TipoQuestao = "multiplaEscolha",
    dificuldade: Dificuldade = "medio",
    arquivos: list[str] | None = None,
    usarEdital: bool = True,
    nome: str = "",
) -> str:
    if not 1 <= quantidade <= QUANTIDADE_MAXIMA:
        return f"A quantidade de questões vai de 1 a {QUANTIDADE_MAXIMA} por caderno."
    if not assunto.strip():
        return "Diga o assunto ou os tópicos do caderno."
    try:
        configuracao = configuracaoDoPedido(assunto, tipo, dificuldade, arquivos, usarEdital)
    except ValueError:
        return "O assunto ficou grande demais. Escolha menos tópicos."
    pedido = questoes.ConfiguracaoQuestoes(
        assunto=configuracao.assunto, quantidade=quantidade, dificuldade=dificuldade, tipo=tipo
    )
    try:
        prova = await questoes.gerarQuestoes(usuarioId, pedido, configuracao.materiais, configuracao.usarEdital)
    except questoes.ErroQuestoes as erro:
        return str(erro)
    except Exception:
        logger.exception("Falha ao gerar o caderno pelo chat")
        return "Não consegui gerar o caderno agora. Tente de novo em instantes."
    caderno = await asyncio.to_thread(cadernos.criarCaderno, usuarioId, configuracao, prova.questoes, prova.banca, nome)
    return json.dumps({"caderno": {"id": caderno.id, "nome": caderno.nome, "total": caderno.total}}, ensure_ascii=False)


DESCRICAO = (
    "Cria e salva um caderno de questões no material do estudante. Recebe assunto (tópicos, um por "
    f"linha), quantidade (1 a {QUANTIDADE_MAXIMA}), tipo (multiplaEscolha ou certoErrado) e dificuldade "
    "(facil, medio ou dificil). Passe o que o estudante disse; o que faltar pode ir vazio ou no padrão (10, "
    "multiplaEscolha, medio): o sistema abre um formulário para o estudante conferir e ajustar antes de gerar. "
    "Assunto: uma frase descritiva com os termos do material (ex.: 'mecanismo de atenção e self-attention no "
    "Transformer'), nunca uma palavra solta; para vários tópicos, um por linha."
)


def registrar(servidor: FastMCP) -> None:
    servidor.tool(description=DESCRICAO)(criarCaderno)
