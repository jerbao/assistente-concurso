from datetime import date

from mcp.server.fastmcp import FastMCP

from assistente.estudo import progresso


def registrarResposta(usuarioId: str, topico: str, acertou: bool, dia: str = "") -> str:
    dataRegistro = date.fromisoformat(dia) if dia else date.today()
    progresso.registrarResposta(usuarioId, topico, acertou, dataRegistro)
    return f"Resposta registrada para {topico} em {dataRegistro.isoformat()}."


def consultarDesempenho(usuarioId: str) -> list[dict]:
    return progresso.desempenhoPorTopico(usuarioId)


def revisoesDoDia(usuarioId: str, dia: str = "") -> list[dict]:
    dataConsulta = date.fromisoformat(dia) if dia else date.today()
    return progresso.revisoesPendentes(usuarioId, dataConsulta)


def apagarProgresso(usuarioId: str) -> dict:
    removidos = progresso.apagarProgresso(usuarioId)
    return {"removidos": removidos}


def registrar(servidor: FastMCP) -> None:
    servidor.tool(
        description="Registra a resposta de uma questão por tópico para o usuário na data informada (YYYY-MM-DD, opcional)."
    )(registrarResposta)
    servidor.tool(description="Consulta o desempenho acumulado do usuário por tópico (acertos, total e taxa).")(
        consultarDesempenho
    )
    servidor.tool(description="Lista as revisões pendentes do usuário até a data informada (YYYY-MM-DD, opcional).")(
        revisoesDoDia
    )
    servidor.tool(description="Apaga todo o progresso e histórico de revisões registrados para o usuário.")(
        apagarProgresso
    )
