from langchain_core.tools import BaseTool, StructuredTool
from langgraph.types import interrupt


def exigirAprovacao(ferramenta: BaseTool) -> BaseTool:
    async def executarComAprovacao(**argumentos):
        aprovado = interrupt(
            {
                "ferramenta": ferramenta.name,
                "argumentos": argumentos,
            }
        )
        if aprovado is True:
            return await ferramenta.ainvoke(argumentos)
        return "ação recusada pelo usuário"

    return StructuredTool.from_function(
        coroutine=executarComAprovacao,
        name=ferramenta.name,
        description=ferramenta.description,
        args_schema=ferramenta.args_schema,
    )
