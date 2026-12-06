from pathlib import Path
import sys

from langchain_core.tools import BaseTool
from langchain_mcp_adapters.client import MultiServerMCPClient

from seguranca.aprovacao import exigirAprovacao

FERRAMENTAS_COM_APROVACAO = ["apagarProgresso"]


async def carregarFerramentas(usuarioId: str) -> list[BaseTool]:
    caminhoServidor = str(Path(__file__).resolve().parent / "servidor.py")
    cliente = MultiServerMCPClient(
        {
            "estudo": {
                "command": sys.executable,
                "args": [caminhoServidor],
                "transport": "stdio",
            },
            "tempo": {
                "command": sys.executable,
                "args": ["-m", "mcp_server_time"],
                "transport": "stdio",
            },
        }
    )
    ferramentas = await cliente.get_tools()
    resultado: list[BaseTool] = []
    for ferramenta in ferramentas:
        if ferramenta.name in FERRAMENTAS_COM_APROVACAO:
            resultado.append(exigirAprovacao(ferramenta))
        else:
            resultado.append(ferramenta)
    return resultado
