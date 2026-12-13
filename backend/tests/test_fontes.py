"""Selos de fonte: `fontes` traz só o que a resposta cita, com a origem certa, nas três arquiteturas."""

import pytest
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.tools import StructuredTool
from langgraph.checkpoint.memory import InMemorySaver

from assistente.agentes import agente, multiagente, workflow
from assistente.agentes.base import extrairLinks, montarFontes
from assistente.api.schemas import RespostaChat
from assistente.conhecimento import material

PERGUNTA = HumanMessage(content="explique a soberania")
RESPOSTA = "A soberania é fundamento (constituicao.pdf, p. 1) e está nas notas (aula 1.pdf, p. 2)."
TRECHOS = [
    {"arquivo": "constituicao.pdf", "pagina": 1, "texto": "Art. 1º A República..."},
    {"arquivo": "aula 1.pdf", "pagina": 2, "texto": "Resumo da aula"},
    {"arquivo": "aula 1.pdf", "pagina": 9, "texto": "Não citado"},
]
ORIGENS = {"constituicao.pdf": ("lei", None), "aula 1.pdf": ("material", None)}
LINK = "https://exemplo.org/edital"
BUSCA_WEB = ToolMessage(content=f"<<<RESULTADOS\n[web: {LINK}]\nEdital", name="pesquisarWeb", tool_call_id="w1")
BUSCA = ToolMessage(
    content="[constituicao.pdf, p. 1]\nArt. 1º A República...\n\n[aula 1.pdf, p. 2]\nResumo da aula",
    name="buscarNoMaterial",
    tool_call_id="b1",
)
ESPERADO = [
    {"origem": "lei", "arquivo": "constituicao.pdf", "pagina": 1, "artigo": "1º", "url": None},
    {"origem": "material", "arquivo": "aula 1.pdf", "pagina": 2, "artigo": None, "url": None},
]


@pytest.fixture(autouse=True)
def origensFixas(monkeypatch):
    monkeypatch.setattr(material, "origensDosArquivos", lambda usuarioId, arquivos: ORIGENS)


class GrafoSemEstado:
    async def aget_state(self, configuracao, **_):
        return type("Estado", (), {"interrupts": []})()


def resultadoDe(modulo, texto: str) -> dict:
    mensagens = [PERGUNTA, BUSCA, AIMessage(content=texto)]
    return (
        {"mensagens": mensagens, "inicioTurno": 0} if modulo is agente else {"mensagens": mensagens, "trechos": TRECHOS}
    )


@pytest.mark.parametrize("modulo", [agente, workflow, multiagente])
async def test_fontes_nas_tres_arquiteturas(modulo):
    resposta = await modulo.montarResposta(GrafoSemEstado(), {}, resultadoDe(modulo, RESPOSTA), "u1")

    assert resposta.fontes == ESPERADO
    assert RespostaChat.model_validate(resposta, from_attributes=True).fontes[0].origem == "lei"


@pytest.mark.parametrize("modulo", [agente, workflow, multiagente])
async def test_sem_citacao_e_sem_fonte(modulo):
    resultado = {"mensagens": [PERGUNTA, AIMessage(content="Olá!")], "inicioTurno": 0}

    resposta = await modulo.montarResposta(GrafoSemEstado(), {}, resultado, "u1")

    assert [f["origem"] for f in resposta.fontes] == ["semFonte"]


def test_citacao_que_nao_veio_dos_trechos_nao_vira_fonte():
    fontes = montarFontes("Ver (constituicao.pdf, p. 99) e (outro.pdf, p. 1).", TRECHOS, [], "u1")
    assert [f["origem"] for f in fontes] == ["semFonte"]


def test_dois_artigos_na_pagina_nao_escolhem_um():
    trechos = [TRECHOS[0], {**TRECHOS[0], "texto": "Art. 2º São Poderes..."}]
    assert montarFontes("(constituicao.pdf, p. 1)", trechos, [], "u1")[0]["artigo"] is None


def test_link_da_busca_vira_fonte_web_e_link_inventado_nao():
    links = extrairLinks([BUSCA_WEB])
    fontes = montarFontes(f"Veja [Edital]({LINK}). Ou https://inventado.com/x", [], links, "u1")
    assert fontes == [{"origem": "web", "arquivo": None, "pagina": None, "artigo": None, "url": LINK}]


@pytest.mark.parametrize("modulo", [workflow, multiagente])
async def test_link_da_web_chega_pelo_estado(modulo):
    resultado = {"mensagens": [PERGUNTA, AIMessage(content=f"Veja {LINK}.")], "links": [LINK]}

    resposta = await modulo.montarResposta(GrafoSemEstado(), {}, resultado, "u1")

    assert [f["url"] for f in resposta.fontes] == [LINK]


# Grafo inteiro com modelo simulado: garante que trechos e links chegam ao fim em cada arquitetura.


class ModeloFixo:
    def __init__(self, respostas=(), tipo: str = ""):
        self.respostas = list(respostas)
        self.tipo = tipo

    def bind_tools(self, ferramentas):
        return self

    def with_structured_output(self, esquema, **_):
        tipo = self.tipo

        class Estruturado:
            async def ainvoke(self, mensagens, config=None):
                return workflow.Classificacao(tipo=tipo, topico="soberania")

        return Estruturado()

    async def ainvoke(self, mensagens, config=None):
        return self.respostas.pop(0)


def chamada(nome: str, argumentos: dict) -> AIMessage:
    return AIMessage(content="", tool_calls=[{"name": nome, "args": argumentos, "id": f"c-{nome}"}])


def ferramenta(nome: str, saida: str) -> StructuredTool:
    async def executar(consulta: str) -> str:
        return saida

    return StructuredTool.from_function(coroutine=executar, name=nome, description=nome)


async def rodar(modulo, grafo, extras: dict) -> list[dict]:
    configuracao = {"configurable": {"thread_id": "u1:c1"}}
    resultado = await grafo.ainvoke(
        {"mensagens": [HumanMessage(content="explique a soberania")], **extras}, configuracao
    )
    return (await modulo.montarResposta(grafo, configuracao, resultado, "u1")).fontes


async def test_grafo_do_agente():
    modelo = ModeloFixo([chamada("buscarNoMaterial", {"consulta": "soberania"}), AIMessage(content=RESPOSTA)])
    grafo = agente.construirGrafo(modelo, [ferramenta("buscarNoMaterial", BUSCA.content)], InMemorySaver())
    extras = {"revisoes": 0, "aprovada": False, "inicioTurno": 0, "avisosQuestao": 0}

    assert await rodar(agente, grafo, extras) == ESPERADO


async def test_grafo_do_multiagente():
    modelo = ModeloFixo(
        [
            chamada("explicador", {"tarefa": "explique a soberania"}),
            AIMessage(content=RESPOSTA),
            AIMessage(content=RESPOSTA),
        ]
    )
    grafo = multiagente.construirGrafoSupervisor(
        modelo, [ferramenta("buscarNoMaterial", BUSCA.content)], InMemorySaver()
    )
    extras = {"agentes": None, "ferramentas": None, "trechos": None, "cartoes": None, "links": None}

    assert await rodar(multiagente, grafo, extras) == ESPERADO


async def test_grafo_do_workflow_com_busca_na_web():
    modelo = ModeloFixo([AIMessage(content=f"Veja o [edital]({LINK}).")], tipo="web")
    grafo = workflow.construirGrafo(modelo, [ferramenta("pesquisarWeb", BUSCA_WEB.content)], InMemorySaver())
    extras = {"tipo": "", "topico": "", "ferramentas": None, "trechos": None, "cartoes": None, "links": None}
    extras |= {"configCaderno": {}, "iteracoes": 0, "dados": "", "rascunho": "", "motivoRevisao": "", "aprovada": False}

    assert [f["url"] for f in await rodar(workflow, grafo, extras)] == [LINK]
