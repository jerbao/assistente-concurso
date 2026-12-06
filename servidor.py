from datetime import date

from mcp.server.fastmcp import FastMCP

import edital
import material
import progresso
from seguranca.material import envelopar

servidor = FastMCP("assistente-concurso")


@servidor.tool(
    description="Busca trechos relevantes no material de estudo do usuário e retorna os trechos envelopados com arquivo e página."
)
def buscarNoMaterial(usuarioId: str, consulta: str, k: int = 4) -> str:
    trechos = material.buscarTrechos(usuarioId, consulta, k)
    return envelopar(trechos)


@servidor.tool(
    description="Lista as disciplinas, tópicos, banca, cargo e data da prova do edital cadastrado para o usuário."
)
def listarTopicos(usuarioId: str) -> dict:
    editalUsuario = edital.carregarEdital(usuarioId)
    if editalUsuario is None:
        return {"erro": "Nenhum edital cadastrado."}
    return editalUsuario.model_dump(mode="json")


@servidor.tool(
    description="Registra a resposta de uma questão por tópico para o usuário na data informada (YYYY-MM-DD, opcional)."
)
def registrarResposta(
    usuarioId: str, topico: str, acertou: bool, dia: str = ""
) -> str:
    dataRegistro = date.fromisoformat(dia) if dia else date.today()
    progresso.registrarResposta(usuarioId, topico, acertou, dataRegistro)
    return f"Resposta registrada para {topico} em {dataRegistro.isoformat()}."


@servidor.tool(
    description="Consulta o desempenho acumulado do usuário por tópico (acertos, total e taxa)."
)
def consultarDesempenho(usuarioId: str) -> list[dict]:
    return progresso.desempenhoPorTopico(usuarioId)


@servidor.tool(
    description="Lista as revisões pendentes do usuário até a data informada (YYYY-MM-DD, opcional)."
)
def revisoesDoDia(usuarioId: str, dia: str = "") -> list[dict]:
    dataConsulta = date.fromisoformat(dia) if dia else date.today()
    return progresso.revisoesPendentes(usuarioId, dataConsulta)


@servidor.tool(
    description="Apaga todo o progresso e histórico de revisões registrados para o usuário."
)
def apagarProgresso(usuarioId: str) -> dict:
    removidos = progresso.apagarProgresso(usuarioId)
    return {"removidos": removidos}


if __name__ == "__main__":
    servidor.run()
