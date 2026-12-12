from mcp.server.fastmcp import FastMCP

from assistente.conhecimento import material
from assistente.seguranca.material import envelopar


def buscarNoMaterial(
    usuarioId: str, consulta: str, k: int = 4, arquivos: list[str] | None = None, usarLeis: bool = False
) -> str:
    trechos = material.buscarTrechos(usuarioId, consulta, k, arquivos, usarLeis)
    return envelopar(trechos)


def registrar(servidor: FastMCP) -> None:
    servidor.tool(
        description="Busca trechos relevantes no material de estudo do usuário e retorna os trechos envelopados com arquivo e página."
    )(buscarNoMaterial)
