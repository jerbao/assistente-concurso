"""Dúvida de conteúdo busca no material da base nas três arquiteturas."""

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.tools import StructuredTool

from assistente.agentes import multiagente, workflow

TRECHO = "[aula07.pdf, p. 12] O YOLO divide a imagem em uma grade e prevê caixas e classes em uma única passada."
EXPLICACAO = "O YOLO divide a imagem em uma grade e prevê as caixas de uma vez (aula07.pdf, p. 12)."


class ClassificadorFalso:
    def __init__(self, resultado):
        self.resultado = resultado

    async def ainvoke(self, mensagens, config=None):
        return self.resultado


class ModeloWorkflowFalso:
    def __init__(self, classificacao):
        self.classificacao = classificacao
        self.chamadas = []

    def with_structured_output(self, esquema, **_):
        return ClassificadorFalso(self.classificacao)

    async def ainvoke(self, mensagens, config=None):
        self.chamadas.append(list(mensagens))
        return AIMessage(content=EXPLICACAO)


def criarBusca(consultas: list[str]) -> StructuredTool:
    async def buscarNoMaterial(consulta: str) -> str:
        consultas.append(consulta)
        return TRECHO

    return StructuredTool.from_function(coroutine=buscarNoMaterial, name="buscarNoMaterial", description="busca")


def estadoInicial(pergunta: str) -> dict:
    return {
        "mensagens": [HumanMessage(content=pergunta)],
        "tipo": "",
        "topico": "",
        "ferramentas": [],
        "trechos": [],
        "iteracoes": 0,
        "dados": "",
        "rascunho": "",
        "motivoRevisao": "",
        "aprovada": False,
    }


async def test_workflow_duvida_busca_e_explica_com_os_trechos():
    consultas: list[str] = []
    modelo = ModeloWorkflowFalso(workflow.Classificacao(tipo="duvida", topico="YOLO"))
    grafo = workflow.construirGrafo(modelo, [criarBusca(consultas)], None)

    resultado = await grafo.ainvoke(estadoInicial("Como funciona o YOLO?"))

    assert len(consultas) == 1 and "YOLO" in consultas[0]
    assert resultado["ferramentas"] == ["buscarNoMaterial"]
    assert resultado["mensagens"][-1].content == EXPLICACAO
    mensagensEnviadas = modelo.chamadas[-1]
    assert mensagensEnviadas[0].content == workflow.PROMPT_DUVIDA
    assert "aula07.pdf, p. 12" in mensagensEnviadas[-1].content


def test_classificador_do_workflow_conhece_duvida():
    assert '"duvida"' in workflow.PROMPT_CLASSIFICADOR
    assert workflow.Classificacao(tipo="duvida", topico="").tipo == "duvida"


def test_supervisor_delega_duvida_ao_explicador():
    assert "explicador" in multiagente.ESPECIALISTAS
    assert "explicador" in multiagente.PROMPT_SUPERVISOR
    assert "buscarNoMaterial" in multiagente.PROMPT_EXPLICADOR
    assert multiagente.FERRAMENTAS_EXPLICADOR == {"buscarNoMaterial", "listarTopicosDoMaterial", "criarResumo"}
