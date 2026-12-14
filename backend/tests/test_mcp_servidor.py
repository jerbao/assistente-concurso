"""O servidor MCP expõe exatamente as ferramentas combinadas, com descrição."""

import asyncio

from assistente.ferramentas.mcp_servidor import servidor

FERRAMENTAS_ESPERADAS = {
    "buscarNoMaterial",
    "listarTopicos",
    "listarTopicosDoMaterial",
    "registrarResposta",
    "consultarDesempenho",
    "revisoesDoDia",
    "apagarProgresso",
    "pesquisarWeb",
    "criarCaderno",
    "criarPlano",
    "criarResumo",
    "registrarQuestao",
    "corrigirResposta",
}


def test_servidor_expoe_as_ferramentas():
    ferramentas = asyncio.run(servidor.list_tools())
    assert {f.name for f in ferramentas} == FERRAMENTAS_ESPERADAS
    assert all(f.description for f in ferramentas)
