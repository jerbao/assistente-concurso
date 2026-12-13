from mcp.server.fastmcp import FastMCP

from assistente.ferramentas.grupos import cadernos, edital, material, progresso, web

servidor = FastMCP("assistente-concurso")

# Uma linha por grupo de ferramentas; as ferramentas ficam em ferramentas/grupos/.
for grupo in (material, edital, progresso, web, cadernos):
    grupo.registrar(servidor)


if __name__ == "__main__":
    servidor.run()
