"""Workflow: pedido de caderno pergunta o que falta e só gera depois da aprovação do estudante."""

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.tools import StructuredTool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from assistente.agentes import workflow
from assistente.seguranca.aprovacao import exigirAprovacao

ID = "c" * 32
CADERNO_JSON = '{"caderno": {"id": "' + ID + '", "nome": "Atos administrativos", "total": 5}}'


class EstruturadoFalso:
    def __init__(self, resultado):
        self.resultado = resultado

    async def ainvoke(self, mensagens, config=None):
        return self.resultado


class ModeloFalso:
    def __init__(self, pedido: workflow.PedidoCaderno):
        self.porEsquema = {
            workflow.Classificacao: workflow.Classificacao(tipo="caderno", topico=""),
            workflow.PedidoCaderno: pedido,
        }

    def with_structured_output(self, esquema, **_):
        return EstruturadoFalso(self.porEsquema.get(esquema))

    async def ainvoke(self, mensagens, config=None):
        return AIMessage(content="não deveria redigir")


def ferramentaCaderno(chamadas: list[dict]) -> StructuredTool:
    async def criarCaderno(assunto: str, quantidade: int, tipo: str = "", dificuldade: str = "") -> str:
        chamadas.append({"assunto": assunto, "quantidade": quantidade, "tipo": tipo, "dificuldade": dificuldade})
        return CADERNO_JSON

    original = StructuredTool.from_function(coroutine=criarCaderno, name="criarCaderno", description="caderno")
    return exigirAprovacao(original)


def entrada(texto: str) -> dict:
    return {
        "mensagens": [HumanMessage(content=texto)],
        "tipo": "",
        "topico": "",
        "ferramentas": None,
        "trechos": None,
        "cartoes": None,
        "configCaderno": {},
        "iteracoes": 0,
        "dados": "",
        "rascunho": "",
        "motivoRevisao": "",
        "aprovada": False,
    }


COMPLETO = workflow.PedidoCaderno(
    assunto="Atos administrativos", quantidade=5, tipo="multiplaEscolha", dificuldade="medio"
)


async def test_workflow_caderno_aprovado_gera_e_traz_cartao():
    chamadas: list[dict] = []
    grafo = workflow.construirGrafo(ModeloFalso(COMPLETO), [ferramentaCaderno(chamadas)], InMemorySaver())
    configuracao = {"configurable": {"thread_id": "t2"}}

    pausado = await grafo.ainvoke(entrada("caderno de atos, 5, múltipla, médio"), config=configuracao)
    assert pausado.get("__interrupt__")
    assert chamadas == []

    resultado = await grafo.ainvoke(Command(resume=True), config=configuracao)
    resposta = await workflow.montarResposta(grafo, configuracao, resultado)

    assert chamadas == [
        {"assunto": "Atos administrativos", "quantidade": 5, "tipo": "multiplaEscolha", "dificuldade": "medio"}
    ]
    assert resposta.cartoes == [{"tipo": "caderno", "id": ID, "titulo": "Atos administrativos", "total": 5}]
    assert "criarCaderno" in resposta.ferramentas


async def test_workflow_caderno_recusado_nao_cria():
    chamadas: list[dict] = []
    grafo = workflow.construirGrafo(ModeloFalso(COMPLETO), [ferramentaCaderno(chamadas)], InMemorySaver())
    configuracao = {"configurable": {"thread_id": "t3"}}

    await grafo.ainvoke(entrada("caderno de atos, 5, múltipla, médio"), config=configuracao)
    resultado = await grafo.ainvoke(Command(resume=False), config=configuracao)
    resposta = await workflow.montarResposta(grafo, configuracao, resultado)

    assert chamadas == []
    assert resposta.cartoes == []
    assert "não gerei" in resposta.texto.lower()


async def test_workflow_caderno_aprovado_com_edicao_usa_os_argumentos_editados():
    chamadas: list[dict] = []
    grafo = workflow.construirGrafo(ModeloFalso(COMPLETO), [ferramentaCaderno(chamadas)], InMemorySaver())
    configuracao = {"configurable": {"thread_id": "t4"}}

    await grafo.ainvoke(entrada("caderno de atos"), config=configuracao)
    editado = {"aprovado": True, "argumentos": {"quantidade": 3, "dificuldade": "dificil"}}
    await grafo.ainvoke(Command(resume=editado), config=configuracao)

    assert chamadas[0]["quantidade"] == 3
    assert chamadas[0]["dificuldade"] == "dificil"
    assert chamadas[0]["assunto"] == "Atos administrativos"


async def test_workflow_caderno_sem_campos_ja_abre_o_formulario_com_padroes():
    chamadas: list[dict] = []
    grafo = workflow.construirGrafo(
        ModeloFalso(workflow.PedidoCaderno()), [ferramentaCaderno(chamadas)], InMemorySaver()
    )
    configuracao = {"configurable": {"thread_id": "t5"}}

    pausado = await grafo.ainvoke(entrada("gere um caderno"), config=configuracao)

    argumentos = pausado["__interrupt__"][0].value["argumentos"]
    assert argumentos == {"assunto": "", "quantidade": 10, "tipo": "multiplaEscolha", "dificuldade": "medio"}


async def test_workflow_falha_ao_gerar_vira_texto_e_nao_derruba_a_aprovacao():
    async def criarCaderno(assunto: str, quantidade: int, tipo: str = "", dificuldade: str = "") -> str:
        raise RuntimeError("modelo fora do ar")

    quebrada = StructuredTool.from_function(coroutine=criarCaderno, name="criarCaderno", description="caderno")
    grafo = workflow.construirGrafo(ModeloFalso(COMPLETO), [quebrada], InMemorySaver())

    final = await grafo.ainvoke(entrada("caderno de atos"), config={"configurable": {"thread_id": "t6"}})

    assert final["rascunho"] == workflow.FALHA_CADERNO
    assert not final.get("cartoes")
