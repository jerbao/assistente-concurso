from mcp.server.fastmcp import FastMCP

from assistente.ferramentas.grupos import cadernos, edital, gabarito, material, plano, progresso, resumo, web

servidor = FastMCP("estudia")

# Uma linha por grupo de ferramentas; as ferramentas ficam em ferramentas/grupos/.
for grupo in (material, edital, progresso, web, cadernos, gabarito, resumo, plano):
    grupo.registrar(servidor)


if __name__ == "__main__":
    servidor.run()
