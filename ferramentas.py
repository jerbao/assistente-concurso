import copy
from pathlib import Path
import sys

from langchain_core.tools import BaseTool, StructuredTool
from langchain_mcp_adapters.client import MultiServerMCPClient

from seguranca.aprovacao import exigirAprovacao

FERRAMENTAS_COM_APROVACAO = ["apagarProgresso"]


def removerUsuarioDoEsquema(esquema: dict) -> dict:
    novoEsquema = copy.deepcopy(esquema)
    propriedades = novoEsquema.get("properties")
    if isinstance(propriedades, dict):
        propriedades.pop("usuarioId", None)
    obrigatorios = novoEsquema.get("required")
    if isinstance(obrigatorios, list):
        novoEsquema["required"] = [campo for campo in obrigatorios if campo != "usuarioId"]
    return novoEsquema


def vincularUsuario(ferramenta: BaseTool, usuarioId: str) -> BaseTool:
    esquema = ferramenta.args_schema
    if not isinstance(esquema, dict) or "usuarioId" not in esquema.get("properties", {}):
        return ferramenta
    novoEsquema = removerUsuarioDoEsquema(esquema)

    async def executarComUsuario(**argumentos):
        argumentosFinais = {**argumentos, "usuarioId": usuarioId}
        return await ferramenta.ainvoke(argumentosFinais)

    return StructuredTool.from_function(
        coroutine=executarComUsuario,
        name=ferramenta.name,
        description=ferramenta.description,
        args_schema=novoEsquema,
    )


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
        ferramentaIsolada = vincularUsuario(ferramenta, usuarioId)
        if ferramentaIsolada.name in FERRAMENTAS_COM_APROVACAO:
            resultado.append(exigirAprovacao(ferramentaIsolada))
        else:
            resultado.append(ferramentaIsolada)
    return resultado
