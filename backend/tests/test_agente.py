"""Agente único: questão só sai com busca no material, gabarito comentado e fonte."""

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.tools import StructuredTool

from assistente.agentes import agente

TRECHO = "[constituicao.pdf, p. 1] Art. 1º A República Federativa do Brasil tem como fundamentos a soberania."
QUESTAO_COMPLETA = "Questão: A) soberania B) moeda C) clima. Gabarito: A, conforme constituicao.pdf, p. 1."
QUESTAO_SEM_GABARITO = "Questão: A) soberania B) moeda C) clima. Envie sua resposta para eu corrigir."


class ModeloFalso:
    def __init__(self, respostas):
        self.respostas = list(respostas)
        self.chamadas = []

    def bind_tools(self, ferramentas, **_):
        return self

    async def ainvoke(self, mensagens, config=None):
        self.chamadas.append(list(mensagens))
        return self.respostas.pop(0)


def criarBusca(consultas: list[str]) -> StructuredTool:
    async def buscarNoMaterial(consulta: str) -> str:
        consultas.append(consulta)
        return TRECHO

    return StructuredTool.from_function(coroutine=buscarNoMaterial, name="buscarNoMaterial", description="busca")


def chamadaBusca() -> AIMessage:
    return AIMessage(content="", tool_calls=[{"name": "buscarNoMaterial", "args": {"consulta": "art. 1º"}, "id": "c1"}])


async def rodar(modelo, ferramentas, pedido="Crie uma questão sobre o art. 1º da CF"):
    grafo = agente.construirGrafo(modelo, ferramentas, None)
    return await grafo.ainvoke(
        {
            "mensagens": [HumanMessage(content=pedido)],
            "revisoes": 0,
            "aprovada": False,
            "inicioTurno": 0,
            "avisosQuestao": 0,
        }
    )


async def test_questao_sem_busca_volta_ao_modelo_e_busca():
    consultas: list[str] = []
    modelo = ModeloFalso([AIMessage(content=QUESTAO_COMPLETA), chamadaBusca(), AIMessage(content=QUESTAO_COMPLETA)])

    resultado = await rodar(modelo, [criarBusca(consultas)])

    assert consultas == ["art. 1º"]
    aviso = modelo.chamadas[1][-1]
    assert "[Aviso do sistema]" in aviso.content and "buscarNoMaterial" in aviso.content
    assert resultado["mensagens"][-1].content == QUESTAO_COMPLETA


async def test_questao_sem_gabarito_e_pedida_de_novo():
    modelo = ModeloFalso([chamadaBusca(), AIMessage(content=QUESTAO_SEM_GABARITO), AIMessage(content=QUESTAO_COMPLETA)])

    resultado = await rodar(modelo, [criarBusca([])])

    aviso = modelo.chamadas[2][-1].content
    assert "gabarito comentado" in aviso
    assert "fonte" in aviso
    assert resultado["mensagens"][-1].content == QUESTAO_COMPLETA


async def test_avisos_tem_limite():
    respostas = [chamadaBusca()] + [
        AIMessage(content=QUESTAO_SEM_GABARITO) for _ in range(agente.MAX_AVISOS_QUESTAO + 1)
    ]
    modelo = ModeloFalso(respostas)

    resultado = await rodar(modelo, [criarBusca([])])

    assert resultado["avisosQuestao"] == agente.MAX_AVISOS_QUESTAO
    assert resultado["mensagens"][-1].content == QUESTAO_SEM_GABARITO


async def test_pedido_que_nao_e_questao_nao_gera_aviso():
    modelo = ModeloFalso([AIMessage(content="Faltam 92 dias para a prova.")])

    resultado = await rodar(modelo, [criarBusca([])], pedido="Quantos dias faltam para a prova?")

    assert resultado["avisosQuestao"] == 0
    assert len(modelo.chamadas) == 1


def test_eh_questao_reconhece_certo_ou_errado_e_alternativas_em_negrito():
    assert agente.ehQuestao("Julgue o item a seguir. (Certo ou Errado)")
    assert agente.ehQuestao("**A)** um\n**B)** dois\n**C)** três")
    assert not agente.ehQuestao("Seu plano de estudos para a semana.")


def test_aviso_questao_completa_e_none():
    assert agente.avisoQuestaoIncompleta(QUESTAO_COMPLETA, ["buscarNoMaterial"]) is None


def test_anexar_fontes_so_em_questao_sem_citacao():
    trechos = [{"arquivo": "constituicao.pdf", "pagina": 1, "texto": "x"}]
    assert agente.anexarFontes(QUESTAO_SEM_GABARITO, trechos).endswith("Fontes consultadas: constituicao.pdf, p. 1")
    assert agente.anexarFontes(QUESTAO_COMPLETA, trechos) == QUESTAO_COMPLETA
    assert agente.anexarFontes("Faltam 92 dias.", trechos) == "Faltam 92 dias."


async def test_correcao_nao_recebe_aviso_de_questao():
    modelo = ModeloFalso(
        [chamadaBusca(), AIMessage(content="O gabarito é A. Você errou. A) soberania B) moeda C) clima")]
    )
    grafo = agente.construirGrafo(modelo, [criarBusca([])], None)

    resultado = await grafo.ainvoke(
        {
            "mensagens": [HumanMessage(content="Minha resposta é a C, está certa?")],
            "revisoes": 0,
            "aprovada": False,
            "inicioTurno": 0,
            "avisosQuestao": 0,
        }
    )

    assert resultado["avisosQuestao"] == 0


def test_pedido_de_questao_reconhece_formas_comuns():
    for pedido in (
        "Crie uma questão de múltipla escolha sobre o art. 5º",
        "Gere uma questão sobre Direito Tributário",
        "Elabore um item Certo ou Errado da Lei 8.112",
        "Quero 3 questões de Direito Administrativo",
    ):
        assert agente.ehPedidoDeQuestao([HumanMessage(content=pedido)]), pedido
    for outro in ("Minha resposta é: Certo.", "Monte um plano de estudos semanal", "Mostre meu desempenho"):
        assert not agente.ehPedidoDeQuestao([HumanMessage(content=outro)]), outro


async def test_recusa_sem_busca_em_pedido_de_questao_volta_para_buscar():
    consultas: list[str] = []
    recusa = AIMessage(content="Não encontrei um edital cadastrado, então não consigo saber a banca.")
    modelo = ModeloFalso([recusa, chamadaBusca(), AIMessage(content=QUESTAO_COMPLETA)])

    resultado = await rodar(modelo, [criarBusca(consultas)])

    assert consultas == ["art. 1º"]
    assert modelo.chamadas[1][-1].content.startswith("[Aviso do sistema]")
    assert resultado["mensagens"][-1].content == QUESTAO_COMPLETA


async def test_nao_achei_depois_de_buscar_e_aceito():
    resposta = AIMessage(content="O material não tem conteúdo sobre o art. 1º.")
    modelo = ModeloFalso([chamadaBusca(), resposta])

    resultado = await rodar(modelo, [criarBusca([])])

    assert resultado["avisosQuestao"] == 0
    assert resultado["mensagens"][-1].content == resposta.content


async def test_pedido_de_gabarito_oculto_nao_exige_gabarito():
    questaoSemGabarito = "Questão: A) soberania B) moeda C) clima. Fonte: constituicao.pdf, p. 1. Qual a correta?"
    modelo = ModeloFalso([chamadaBusca(), AIMessage(content=questaoSemGabarito)])

    resultado = await rodar(
        modelo,
        [criarBusca([])],
        pedido="Gere uma questão sobre o art. 1º da CF. Não mostre o gabarito antes da minha resposta.",
    )

    assert resultado["avisosQuestao"] == 0
    assert resultado["mensagens"][-1].content == questaoSemGabarito


def test_reconhece_pedido_de_gabarito_oculto():
    for pedido in ("Não mostre o gabarito antes da minha resposta", "quero sem gabarito", "gabarito só depois"):
        assert agente.pedeGabaritoOculto([HumanMessage(content=pedido)]), pedido
    assert not agente.pedeGabaritoOculto([HumanMessage(content="Crie uma questão com gabarito comentado")])


async def test_duvida_respondida_sem_consulta_volta_para_buscar():
    consultas: list[str] = []
    semConsulta = AIMessage(content="Para explicar o YOLO preciso que você envie um material sobre o assunto. " * 5)
    explicacao = AIMessage(content="O YOLO divide a imagem em uma grade (constituicao.pdf, p. 1).")
    modelo = ModeloFalso([semConsulta, chamadaBusca(), explicacao])

    resultado = await rodar(modelo, [criarBusca(consultas)], pedido="Como funciona o YOLO?")

    assert consultas == ["art. 1º"]
    assert "buscarNoMaterial" in modelo.chamadas[1][-1].content
    assert resultado["mensagens"][-1].content == explicacao.content


async def test_resposta_curta_sem_ferramenta_passa():
    modelo = ModeloFalso([AIMessage(content="De nada! Bons estudos.")])

    resultado = await rodar(modelo, [criarBusca([])], pedido="Obrigado!")

    assert resultado["avisosQuestao"] == 0
    assert len(modelo.chamadas) == 1


async def test_duvida_com_busca_nao_recebe_aviso():
    explicacao = AIMessage(content="Explicação longa baseada no material. " * 20)
    modelo = ModeloFalso([chamadaBusca(), explicacao])

    resultado = await rodar(modelo, [criarBusca([])], pedido="Como funciona o YOLO?")

    assert resultado["avisosQuestao"] == 0
    assert resultado["mensagens"][-1].content == explicacao.content


CADERNO_JSON = '{"caderno": {"id": "' + "a" * 32 + '", "nome": "Transformers", "total": 20}}'


def criarFerramentaCaderno() -> StructuredTool:
    async def criarCaderno(assunto: str, quantidade: int) -> str:
        return CADERNO_JSON

    return StructuredTool.from_function(coroutine=criarCaderno, name="criarCaderno", description="caderno")


def test_reconhece_pedido_de_caderno():
    assert agente.ehPedidoDeCaderno([HumanMessage(content="Gere pra mim um caderno de questões com 20 questões")])
    assert agente.ehPedidoDeCaderno([HumanMessage(content="monte um simulado de 10 questões")])
    assert not agente.ehPedidoDeCaderno([HumanMessage(content="Crie uma questão sobre o art. 1º")])


async def test_pedido_de_caderno_sem_chamar_a_ferramenta_e_cobrado():
    pergunta = "Claro! Sobre quais tópicos, qual o tipo (múltipla escolha ou certo/errado) e a dificuldade?"
    chamada = AIMessage(
        content="",
        tool_calls=[{"name": "criarCaderno", "args": {"assunto": "Atos", "quantidade": 20}, "id": "k1"}],
    )
    modelo = ModeloFalso([AIMessage(content=pergunta), chamada, AIMessage(content="Pronto!")])

    pedido = "Gere pra mim um caderno de questões com 20 questões"
    resultado = await rodar(modelo, [criarBusca([]), criarFerramentaCaderno()], pedido=pedido)

    assert agente.AVISO_CHAMAR_CADERNO in modelo.chamadas[1][-1].content
    assert resultado["mensagens"][-1].content == "Pronto!"


async def test_falar_em_varias_questoes_sem_pedir_caderno_mantem_as_guardas():
    deCabeca = "Claro! " + "A primeira questão trata de competência e a segunda de forma. " * 8
    modelo = ModeloFalso([AIMessage(content=deCabeca), chamadaBusca(), AIMessage(content="Segundo o material...")])

    await rodar(modelo, [criarBusca([])], pedido="explique 3 questões da prova de atos administrativos")

    assert "[Aviso do sistema]" in modelo.chamadas[1][-1].content
    assert agente.AVISO_CHAMAR_CADERNO not in modelo.chamadas[1][-1].content


async def test_montar_resposta_traz_cartao_do_caderno():
    chamada = AIMessage(
        content="",
        tool_calls=[{"name": "criarCaderno", "args": {"assunto": "Transformers", "quantidade": 20}, "id": "k1"}],
    )
    modelo = ModeloFalso([chamada, AIMessage(content="Pronto! Seu caderno está criado.")])
    grafo = agente.construirGrafo(modelo, [criarFerramentaCaderno()], None)
    entrada = {
        "mensagens": [HumanMessage(content="pode gerar o caderno")],
        "revisoes": 0,
        "aprovada": False,
        "inicioTurno": 0,
        "avisosQuestao": 0,
    }

    class GrafoSemEstado:
        async def aget_state(self, configuracao):
            class Estado:
                interrupts = ()

            return Estado()

    resultado = await grafo.ainvoke(entrada)
    resposta = await agente.montarResposta(GrafoSemEstado(), {}, resultado)

    assert resposta.cartoes == [{"tipo": "caderno", "id": "a" * 32, "titulo": "Transformers", "total": 20}]
    assert "criarCaderno" in resposta.ferramentas


def test_questao_unica_que_cita_caderno_mantem_as_guardas():
    assert not agente.ehPedidoDeCaderno([HumanMessage(content="Gere uma questão sobre o caderno de atos")])
    assert not agente.ehPedidoDeCaderno([HumanMessage(content="crie 1 questão estilo simulado")])


def test_resposta_com_varias_questoes_conta_como_caderno():
    assert agente.ehPedidoDeCaderno([HumanMessage(content="quero 10 questões de atos, médio, múltipla escolha")])


async def test_agente_com_dois_cadernos_na_mesma_resposta_cria_um():
    criados = []

    async def criarCaderno(assunto: str, quantidade: int) -> str:
        criados.append(assunto)
        return CADERNO_JSON

    ferramenta = StructuredTool.from_function(coroutine=criarCaderno, name="criarCaderno", description="c")
    modelo = ModeloFalso(
        [
            AIMessage(
                content="",
                tool_calls=[
                    {"name": "criarCaderno", "args": {"assunto": "A0", "quantidade": 2}, "id": "k0"},
                    {"name": "criarCaderno", "args": {"assunto": "A1", "quantidade": 2}, "id": "k1"},
                ],
            ),
            AIMessage(content="Pronto!"),
        ]
    )
    grafo = agente.construirGrafo(modelo, [ferramenta], None)

    await grafo.ainvoke(
        {
            "mensagens": [HumanMessage(content="gere um caderno")],
            "revisoes": 0,
            "aprovada": False,
            "inicioTurno": 0,
            "avisosQuestao": 0,
        }
    )

    assert criados == ["A0"]
