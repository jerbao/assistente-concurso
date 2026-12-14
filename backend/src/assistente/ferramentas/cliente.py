import copy
import os
import sys

from langchain_core.tools import BaseTool, StructuredTool
from langchain_mcp_adapters.client import MultiServerMCPClient

from assistente.estudo.escopo import Escopo
from assistente.seguranca.aprovacao import exigirAprovacao

# criarCaderno gasta modelo e criarPlano troca o plano atual: o estudante confirma antes.
FERRAMENTAS_COM_APROVACAO = ["apagarProgresso", "criarCaderno", "criarPlano"]


# Argumentos que o sistema preenche e o modelo nunca vê: quem é o usuário e o que ele escolheu como base.
ARGUMENTOS_OCULTOS = ("usuarioId", "arquivos", "usarEdital", "usarLeis")


def removerUsuarioDoEsquema(esquema: dict) -> dict:
    novoEsquema = copy.deepcopy(esquema)
    propriedades = novoEsquema.get("properties")
    if isinstance(propriedades, dict):
        for campo in ARGUMENTOS_OCULTOS:
            propriedades.pop(campo, None)
    obrigatorios = novoEsquema.get("required")
    if isinstance(obrigatorios, list):
        novoEsquema["required"] = [campo for campo in obrigatorios if campo not in ARGUMENTOS_OCULTOS]
    return novoEsquema


def vincularUsuario(ferramenta: BaseTool, usuarioId: str, escopo: Escopo | None = None) -> BaseTool:
    esquema = ferramenta.args_schema
    if not isinstance(esquema, dict) or "usuarioId" not in esquema.get("properties", {}):
        return ferramenta
    novoEsquema = removerUsuarioDoEsquema(esquema)
    fixos = (escopo or Escopo()).argumentosFixos(ferramenta.name)

    async def executarComUsuario(**argumentos):
        visiveis = {chave: valor for chave, valor in argumentos.items() if chave not in ARGUMENTOS_OCULTOS}
        argumentosFinais = {**visiveis, **fixos, "usuarioId": usuarioId}
        return await ferramenta.ainvoke(argumentosFinais)

    return StructuredTool.from_function(
        coroutine=executarComUsuario,
        name=ferramenta.name,
        description=ferramenta.description,
        args_schema=novoEsquema,
    )


async def carregarFerramentas(usuarioId: str, escopo: Escopo | None = None) -> list[BaseTool]:
    cliente = MultiServerMCPClient(
        {
            "estudo": {
                "command": sys.executable,
                "args": ["-m", "assistente.ferramentas.mcp_servidor"],
                "transport": "stdio",
                "env": dict(os.environ),
            },
            "tempo": {
                "command": sys.executable,
                "args": ["-m", "mcp_server_time"],
                "transport": "stdio",
                "env": dict(os.environ),
            },
        }
    )
    ferramentas = await cliente.get_tools()
    resultado: list[BaseTool] = []
    for ferramenta in ferramentas:
        ferramentaIsolada = vincularUsuario(ferramenta, usuarioId, escopo)
        if ferramentaIsolada.name in FERRAMENTAS_COM_APROVACAO:
            resultado.append(exigirAprovacao(ferramentaIsolada))
        else:
            resultado.append(ferramentaIsolada)
    return resultado
