"""Gabarito oculto no workflow, ferramentas dos especialistas e paridade com o servidor MCP."""

import json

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


async def nomesMcp() -> set[str]:
    return {f.name for f in await servidor.list_tools()}


# Cada cenário: tipos que o classificador devolve por turno e as mensagens do estudante.
CENARIOS = [
    (["plano"], ["monte meu plano"]),
    (["questao"], ["crie uma questão"]),
    (["questao", "correcao"], [PEDIDO_OCULTO, "B"]),
    (["correcao"], ["B"]),
    (["caderno"], ["gere um caderno"]),
    (["resumo"], ["faz um resumo de atenção"]),
    (["criarPlano"], ["monte meu plano com 20h por semana"]),
    (["revisao"], ["revisões de hoje"]),
    (["desempenho"], ["meu desempenho"]),
    (["duvida"], ["o que é habeas corpus?"]),
    (["duvida"], ["quais os tópicos da aula?"]),
    (["web"], ["quando sai o edital do concurso X?"]),
    (["outro"], ["apague meu progresso"]),
]


async def nomesDoWorkflow(nomesMcp: set[str]) -> set[str]:
    """Roda o grafo real em cada cenário com ferramentas falsas e junta o que foi chamado."""
    chamadas: list = []
    retornos = {"registrarQuestao": json.dumps({"questaoId": QID}), "corrigirResposta": json.dumps(CORRECAO)}
    retornos["buscarNoMaterial"] = TRECHO
    retornos["criarResumo"] = "Não achei nada sobre isso no material."
    retornos["criarPlano"] = "Escolha ao menos um material."
    retornos["criarCaderno"] = '{"caderno": {"id": "' + "c" * 32 + '", "nome": "N", "total": 5}}'
    todas = [ferramenta(n, retornos.get(n, "ok"), chamadas) for n in nomesMcp | {"get_current_time"}]
    for i, (tipos, mensagens) in enumerate(CENARIOS):
        modelo = ModeloFalso(*tipos)
        modelo.porEsquema[workflow.PedidoCaderno] = workflow.PedidoCaderno()
        modelo.porEsquema[workflow.PedidoResumo] = workflow.PedidoResumo(assunto="atenção")
        modelo.porEsquema[workflow.PedidoPlano] = workflow.PedidoPlano(horasSemana=20)
        grafo = workflow.construirGrafo(modelo, todas, InMemorySaver())
        for mensagem in mensagens:
            await grafo.ainvoke(entrada(mensagem), config={"configurable": {"thread_id": f"p{i}"}})
    return set(nomesChamados(chamadas))


def nomesDoMultiagente() -> set[str]:
    return (
        multiagente.FERRAMENTAS_PLANEJADOR
        | multiagente.FERRAMENTAS_ELABORADOR
        | multiagente.FERRAMENTAS_CORRETOR
        | multiagente.FERRAMENTAS_EXPLICADOR
    )


class ModeloBindFalso:
    def __init__(self):
        self.vinculadas: list[str] = []

    def bind_tools(self, ferramentas, **_):
        self.vinculadas = [f.name for f in ferramentas]
        return self


async def test_workflow_web_chama_pesquisarWeb_e_responde_com_o_modelo():
    chamadas: list = []
    todas = [ferramenta("pesquisarWeb", "1. Edital X - http://x", chamadas)]
    grafo = workflow.construirGrafo(ModeloFalso("web"), todas, InMemorySaver())

    final = await grafo.ainvoke(entrada("quando sai o edital?"), config={"configurable": {"thread_id": "w1"}})

    assert chamadas == [("pesquisarWeb", {"consulta": "direitos quando sai o edital?"})]
    assert final["mensagens"][-1].content.startswith(RASCUNHO.split(" Fonte:")[0])
    assert final["ferramentas"] == ["pesquisarWeb"]


async def test_as_tres_arquiteturas_expoem_o_mesmo_conjunto_do_mcp():
    mcp = await nomesMcp()
    modelo = ModeloBindFalso()
    agente.construirGrafo(modelo, [ferramenta(n, "ok", []) for n in mcp], InMemorySaver())
    assert set(modelo.vinculadas) == mcp
    assert nomesDoMultiagente() == mcp
    assert await nomesDoWorkflow(mcp) - {"get_current_time"} == mcp


def test_prompt_do_agente_cita_as_ferramentas_de_gabarito_oculto():
    assert "registrarQuestao" in agente.PROMPT_SISTEMA
    assert "corrigirResposta" in agente.PROMPT_SISTEMA


async def doisTurnos(tipos, segunda, thread, escolha=1, corrigir=None):
    """Guarda uma questão oculta e envia `segunda`; devolve (estado final, chamadas do 2º turno)."""
    chamadas: list = []
    grafo = workflow.construirGrafo(
        ModeloFalso(*tipos, escolha=escolha), ferramentas(chamadas, corrigir=corrigir), InMemorySaver()
    )
    configuracao = {"configurable": {"thread_id": thread}}
    await grafo.ainvoke(entrada(PEDIDO_OCULTO), config=configuracao)
    chamadas.clear()
    final = await grafo.ainvoke(entrada(segunda), config=configuracao)
    return final, chamadas, grafo, configuracao


async def test_nova_questao_zera_a_pendencia_e_nao_corrige():
    final, chamadas, *_ = await doisTurnos(["questao", "questao"], "crie outra questão sobre prazos", "r1")

    assert "corrigirResposta" not in nomesChamados(chamadas)
    assert final["questaoPendente"] == {}


async def test_duvida_mantem_a_pendencia_e_o_B_seguinte_corrige():
    final, chamadas, grafo, configuracao = await doisTurnos(["questao", "duvida", "duvida"], "me dá uma dica", "r6")
    assert final["questaoPendente"]["questaoId"] == QID
    chamadas.clear()

    await grafo.ainvoke(entrada("B"), config=configuracao)

    assert chamadas == [("corrigirResposta", {"questaoId": QID, "resposta": 1})]


async def test_acho_que_o_gabarito_e_B_corrige_a_questao_guardada():
    final, chamadas, *_ = await doisTurnos(["questao", "correcao"], "acho que o gabarito é B", "r7")

    assert chamadas == [("corrigirResposta", {"questaoId": QID, "resposta": 1})]
    assert final["questaoPendente"] == {}


def test_tem_alternativas_exige_A_B_e_C():
    assert workflow.temAlternativas("Qual? A) x B) y C) z")
    assert not workflow.temAlternativas("acho que o gabarito é B")
    assert not workflow.temAlternativas("A) x B) y")


async def test_saida_estruturada_vazia_ao_guardar_vira_falha_sem_registrar():
    chamadas: list = []
    modelo = ModeloFalso("questao")
    modelo.porEsquema[workflow.QuestaoEstruturada] = None
    grafo = workflow.construirGrafo(modelo, ferramentas(chamadas), InMemorySaver())

    final = await grafo.ainvoke(entrada(PEDIDO_OCULTO), config={"configurable": {"thread_id": "n1"}})

    assert "registrarQuestao" not in nomesChamados(chamadas)
    assert final["mensagens"][-1].content == workflow.FALHA_GUARDAR
    assert not final.get("questaoPendente")


async def test_escolha_vazia_pede_a_letra_sem_corrigir_e_mantem_a_pendencia():
    chamadas: list = []
    modelo = ModeloFalso("questao", "correcao")
    modelo.porEsquema[workflow.Escolha] = None
    grafo = workflow.construirGrafo(modelo, ferramentas(chamadas), InMemorySaver())
    configuracao = {"configurable": {"thread_id": "n2"}}
    await grafo.ainvoke(entrada(PEDIDO_OCULTO), config=configuracao)
    chamadas.clear()

    final = await grafo.ainvoke(entrada("B"), config=configuracao)

    assert chamadas == []
    assert final["questaoPendente"]["questaoId"] == QID
    assert "letra" in final["mensagens"][-1].content


async def test_questao_propria_do_aluno_descarta_a_pendencia_e_segue_o_caminho_antigo():
    propria = "Corrija: qual a capital? A) Rio B) Brasília C) SP. Resposta B"
    final, chamadas, *_ = await doisTurnos(["questao", "correcao"], propria, "r2")

    assert nomesChamados(chamadas) == ["buscarNoMaterial", "registrarResposta"]
    assert final["questaoPendente"] == {}


async def test_erro_em_string_da_ferramenta_limpa_a_pendencia_e_o_proximo_B_nao_corrige():
    final, chamadas, grafo, configuracao = await doisTurnos(
        ["questao", "duvida", "duvida"], "B", "r3", corrigir="Questão já corrigida."
    )
    assert final["questaoPendente"] == {}
    chamadas.clear()

    await grafo.ainvoke(entrada("B"), config=configuracao)

    assert "corrigirResposta" not in nomesChamados(chamadas)


async def test_escolha_fora_da_faixa_nao_chama_a_ferramenta_e_mantem_a_pendencia():
    final, chamadas, *_ = await doisTurnos(["questao", "correcao"], "E", "r4", escolha=5)

    assert chamadas == []
    assert final["questaoPendente"]["questaoId"] == QID
    assert "letra" in final["mensagens"][-1].content


async def test_resposta_por_extenso_com_classificador_correcao_corrige_a_alternativa():
    final, chamadas, *_ = await doisTurnos(["questao", "correcao"], "acho que é a B", "r5")

    assert chamadas == [("corrigirResposta", {"questaoId": QID, "resposta": 1})]
    assert final["questaoPendente"] == {}


def test_padrao_letra_aceita_so_a_letra():
    for texto in ("a", "B)", "letra c"):
        assert workflow.PADRAO_LETRA.match(texto), texto
    for texto in ("certo", "errado", "acho que é B"):
        assert not workflow.PADRAO_LETRA.match(texto), texto
