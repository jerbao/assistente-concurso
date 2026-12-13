from mcp.server.fastmcp import FastMCP

from assistente.conhecimento import web


def pesquisarWeb(consulta: str) -> str:
    try:
        return web.envelopar(web.pesquisar(consulta))
    except web.ErroBuscaWeb as erro:
        return str(erro)


def registrar(servidor: FastMCP) -> None:
    servidor.tool(
        description=(
            "Pesquisa na web (edital, datas, banca, vagas de um concurso ou prova) e devolve até 5 resultados "
            "com título, link e trecho. Só a página de resultados: não abre os links. Apresente apenas os links devolvidos."
        )
    )(pesquisarWeb)
