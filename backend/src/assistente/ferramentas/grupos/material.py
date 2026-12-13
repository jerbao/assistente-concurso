from mcp.server.fastmcp import FastMCP

from assistente.conhecimento import material
from assistente.seguranca.material import envelopar

SEM_TRECHOS = "Nenhum trecho do material escolhido trata deste assunto."


def buscarNoMaterial(
    usuarioId: str, consulta: str, k: int = 4, arquivos: list[str] | None = None, usarLeis: bool = False
) -> str:
    trechos = material.buscarTrechos(usuarioId, consulta, k, arquivos, usarLeis)
    if not trechos:
        # Dito com todas as letras: sem isso o agente recebia texto vazio e às vezes respondia de memória.
        return SEM_TRECHOS
    return envelopar(trechos)


def registrar(servidor: FastMCP) -> None:
    servidor.tool(
        description="Busca trechos relevantes no material de estudo do usuário e retorna os trechos envelopados com arquivo e página."
    )(buscarNoMaterial)
