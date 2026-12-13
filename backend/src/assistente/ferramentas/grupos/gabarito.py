from mcp.server.fastmcp import FastMCP

from assistente.estudo import gabarito as banco


def registrarQuestao(
    usuarioId: str, topico: str, enunciado: str, alternativas: list[str], gabarito: int, explicacao: str, fonte: str
) -> dict | str:
    try:
        questao = banco.registrarQuestao(usuarioId, topico, enunciado, alternativas, gabarito, explicacao, fonte)
    except banco.ErroGabarito as erro:
        return str(erro)
    return questao.model_dump()


def corrigirResposta(usuarioId: str, questaoId: str, resposta: int) -> dict | str:
    try:
        return banco.corrigirResposta(usuarioId, questaoId, resposta).model_dump()
    except banco.ErroGabarito as erro:
        return str(erro)


def registrar(servidor: FastMCP) -> None:
    servidor.tool(
        description=(
            "Guarda no servidor uma questão elaborada no chat, com o gabarito (índice, 0 = primeira alternativa), "
            "a explicação e a fonte (arquivo e página). Devolve questaoId, enunciado e alternativas, sem o gabarito: "
            "mostre só isso ao estudante e não revele a resposta."
        )
    )(registrarQuestao)
    servidor.tool(
        description=(
            "Corrige a resposta do estudante (índice da alternativa) a uma questão guardada com registrarQuestao, "
            "registra no progresso e devolve acertou, gabarito, explicação e fonte."
        )
    )(corrigirResposta)
