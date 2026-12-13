"""Gabarito oculto no workflow, ferramentas dos especialistas e paridade com o servidor MCP."""

import asyncio
import inspect
import json
import re

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.tools import StructuredTool
from langgraph.checkpoint.memory import InMemorySaver

from assistente.agentes import agente, multiagente, workflow
from assistente.ferramentas.mcp_servidor import servidor

QID = "q" * 32
TRECHO = "[lei.pdf, p. 4] Art. 5º É livre a manifestação do pensamento."
RASCUNHO = "Qual a regra do art. 5º? A) livre B) vedada. Gabarito: A. Fonte: lei.pdf, p. 4"
QUESTAO = workflow.QuestaoEstruturada(
    topico="Direitos",
    enunciado="Sobre a manifestação do pensamento, é correto afirmar:",
    alternativas=["É vedada", "É livre"],
    gabarito=1,
    explicacao="EXPLICACAO-SECRETA",
    fonte="lei.pdf, p. 4",
)
CORRECAO = {"acertou": True, "gabarito": 1, "explicacao": "Art. 5º garante.", "fonte": "lei.pdf, p. 4"}


class EstruturadoFalso:
    def __init__(self, resultado):
        self.resultado = resultado

    async def ainvoke(self, mensagens, config=None):
        return self.resultado


class ClassificadorFalso:
    def __init__(self, tipos: list[str]):
        self.tipos = tipos

    async def ainvoke(self, mensagens, config=None):
        return workflow.Classificacao(tipo=self.tipos.pop(0), topico="direitos")


class ModeloFalso:
    def __init__(self, *tipos: str, escolha: int = 1):
        self.classificador = ClassificadorFalso(list(tipos))
        self.porEsquema = {
            workflow.QuestaoEstruturada: QUESTAO,
            workflow.Escolha: workflow.Escolha(alternativa=escolha),
            workflow.VereditoCorrecao: workflow.VereditoCorrecao(acertou=True, topico="Direitos"),
        }

    def with_structured_output(self, esquema, **_):
        if esquema is workflow.Classificacao:
            return self.classificador
        return EstruturadoFalso(self.porEsquema.get(esquema))

    async def ainvoke(self, mensagens, config=None):
        return AIMessage(content=RASCUNHO)


def ferramenta(nome: str, retorno, chamadas: list[tuple[str, dict]]) -> StructuredTool:
    async def executar(**argumentos) -> str:
        chamadas.append((nome, argumentos))
        return retorno

    return StructuredTool.from_function(
        coroutine=executar, name=nome, description=nome, args_schema={"type": "object", "properties": {}}
    )


def ferramentas(chamadas, registrar=None, corrigir=None) -> list[StructuredTool]:
    return [
        ferramenta("buscarNoMaterial", TRECHO, chamadas),
        ferramenta("registrarQuestao", registrar or json.dumps({"questaoId": QID}), chamadas),
        ferramenta("corrigirResposta", corrigir or json.dumps(CORRECAO), chamadas),
        ferramenta("registrarResposta", "ok", chamadas),
    ]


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


def nomesChamados(chamadas) -> list[str]:
    return [nome for nome, _ in chamadas]


PEDIDO_OCULTO = "crie uma questão sobre liberdade de expressão, não mostre o gabarito"


async def test_pedido_oculto_guarda_a_questao_e_nao_vaza_o_gabarito():
    chamadas: list = []
    grafo = workflow.construirGrafo(ModeloFalso("questao"), ferramentas(chamadas), InMemorySaver())

    final = await grafo.ainvoke(entrada(PEDIDO_OCULTO), config={"configurable": {"thread_id": "o1"}})

    registro = [args for nome, args in chamadas if nome == "registrarQuestao"]
    assert registro == [QUESTAO.model_dump()]
    texto = final["mensagens"][-1].content
    assert "A) É vedada" in texto and "B) É livre" in texto
    assert "EXPLICACAO-SECRETA" not in texto and "Gabarito: A" not in texto
    assert final["questaoPendente"]["questaoId"] == QID


async def test_pedido_sem_ocultar_nao_chama_registrarQuestao():
    chamadas: list = []
    grafo = workflow.construirGrafo(ModeloFalso("questao"), ferramentas(chamadas), InMemorySaver())

    final = await grafo.ainvoke(
        entrada("crie uma questão sobre liberdade"), config={"configurable": {"thread_id": "o2"}}
    )

    assert "registrarQuestao" not in nomesChamados(chamadas)
    assert not final.get("questaoPendente")
    assert "Gabarito: A" in final["mensagens"][-1].content


async def test_registrarQuestao_com_erro_vira_falha_sem_pendente():
    chamadas: list = []
    grafo = workflow.construirGrafo(
        ModeloFalso("questao"), ferramentas(chamadas, registrar="gabarito inválido"), InMemorySaver()
    )

    final = await grafo.ainvoke(entrada(PEDIDO_OCULTO), config={"configurable": {"thread_id": "o3"}})

    assert final["mensagens"][-1].content == workflow.FALHA_GUARDAR
    assert not final.get("questaoPendente")


async def test_resposta_com_questao_pendente_vai_para_corrigirResposta():
    chamadas: list = []
    # o classificador erra (diz "duvida"): a pendência força "correcao"
    grafo = workflow.construirGrafo(ModeloFalso("questao", "duvida", escolha=1), ferramentas(chamadas), InMemorySaver())
    configuracao = {"configurable": {"thread_id": "o4"}}
    await grafo.ainvoke(entrada(PEDIDO_OCULTO), config=configuracao)
    chamadas.clear()

    final = await grafo.ainvoke(entrada("B"), config=configuracao)

    assert final["tipo"] == "correcao"
    assert chamadas == [("corrigirResposta", {"questaoId": QID, "resposta": 1})]
    texto = final["mensagens"][-1].content
    assert "Você acertou!" in texto and "Fonte: lei.pdf, p. 4" in texto
    assert final["questaoPendente"] == {}


async def test_erro_do_corrigirResposta_vai_direto_ao_texto():
    chamadas: list = []
    grafo = workflow.construirGrafo(
        ModeloFalso("questao", "duvida"), ferramentas(chamadas, corrigir="Questão já corrigida."), InMemorySaver()
    )
    configuracao = {"configurable": {"thread_id": "o5"}}
    await grafo.ainvoke(entrada(PEDIDO_OCULTO), config=configuracao)

    final = await grafo.ainvoke(entrada("B"), config=configuracao)

    assert final["mensagens"][-1].content == "Questão já corrigida."


async def test_correcao_sem_pendente_segue_o_caminho_antigo():
    chamadas: list = []
    grafo = workflow.construirGrafo(ModeloFalso("correcao"), ferramentas(chamadas), InMemorySaver())

    await grafo.ainvoke(entrada("B"), config={"configurable": {"thread_id": "o6"}})

    assert nomesChamados(chamadas) == ["buscarNoMaterial", "registrarResposta"]


def test_especialistas_recebem_registrarQuestao_e_corrigirResposta():
    assert "registrarQuestao" in multiagente.FERRAMENTAS_ELABORADOR
    assert "corrigirResposta" in multiagente.FERRAMENTAS_CORRETOR
    chamadas: list = []
    todas = ferramentas(chamadas)
    elaborador = {f.name for f in multiagente.filtrarFerramentas(todas, multiagente.FERRAMENTAS_ELABORADOR)}
    corretor = {f.name for f in multiagente.filtrarFerramentas(todas, multiagente.FERRAMENTAS_CORRETOR)}
    assert "registrarQuestao" in elaborador
    assert "corrigirResposta" in corretor


def nomesMcp() -> set[str]:
    return {f.name for f in asyncio.run(servidor.list_tools())}


def nomesDoWorkflow() -> set[str]:
    fonte = inspect.getsource(workflow)
    return set(re.findall(r'chamarFerramenta\(\s*mapaFerramentas,\s*"(\w+)"', fonte))


def nomesDoMultiagente() -> set[str]:
    return (
        multiagente.FERRAMENTAS_PLANEJADOR
        | multiagente.FERRAMENTAS_ELABORADOR
        | multiagente.FERRAMENTAS_CORRETOR
        | multiagente.FERRAMENTAS_EXPLICADOR
    )


def test_as_tres_arquiteturas_expoem_registrarQuestao_e_corrigirResposta():
    novas = {"registrarQuestao", "corrigirResposta"}
    assert novas <= nomesMcp()
    assert novas <= nomesDoMultiagente()
    assert novas <= nomesDoWorkflow()
    assert all(nome in agente.PROMPT_SISTEMA for nome in novas)


def test_prompt_do_agente_cita_as_ferramentas_de_gabarito_oculto():
    assert "registrarQuestao" in agente.PROMPT_SISTEMA
    assert "corrigirResposta" in agente.PROMPT_SISTEMA
