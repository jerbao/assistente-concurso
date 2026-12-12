"""O servidor MCP expõe exatamente as ferramentas combinadas, com descrição."""

import asyncio

from assistente.ferramentas.mcp_servidor import servidor

FERRAMENTAS_ESPERADAS = {
    "buscarNoMaterial",
    "listarTopicos",
    "registrarResposta",
    "consultarDesempenho",
    "revisoesDoDia",
    "apagarProgresso",
}


def test_servidor_expoe_as_seis_ferramentas():
    ferramentas = asyncio.run(servidor.list_tools())
    assert {f.name for f in ferramentas} == FERRAMENTAS_ESPERADAS
    assert all(f.description for f in ferramentas)
