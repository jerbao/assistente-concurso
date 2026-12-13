"""Revisor: resolve sem ver o gabarito e reprova o que não bate. Modelo sempre simulado."""

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.tools import StructuredTool

from assistente.agentes import agente, revisor
from assistente.agentes.base import comGabaritoRegistrado
from assistente.agentes.revisor import QuestaoExtraida, Solucao
from tests.conftest import ModeloFalso

TRECHOS = [{"arquivo": "constituicao.pdf", "pagina": 1, "texto": "Art. 1º ... I - a soberania;"}]
ALTERNATIVAS = ["a soberania", "a moeda", "o clima"]
QUESTAO = "É fundamento da República? A) a soberania B) a moeda C) o clima\nGabarito: A\nFonte: constituicao.pdf, p. 1"


def usar(monkeypatch, *respostas) -> ModeloFalso:
    modelo = ModeloFalso(list(respostas))
    monkeypatch.setattr(revisor, "criarModelo", lambda: modelo)
    return modelo


def extraida(gabarito: int | None = 0, alternativas=None) -> QuestaoExtraida:
    return QuestaoExtraida(
        ehQuestao=True,
        enunciado="É fundamento da República?",
        alternativas=alternativas or ALTERNATIVAS,
        gabarito=gabarito,
    )


async def test_gabarito_certo_passa(monkeypatch):
    usar(monkeypatch, extraida(0), Solucao(corretas=[0]))
    assert (await revisor.revisarQuestao(QUESTAO, TRECHOS)).aprovada


async def test_gabarito_errado_reprova_e_diz_por_que(monkeypatch):
    usar(monkeypatch, extraida(1), Solucao(corretas=[0]))
    resultado = await revisor.revisarQuestao(QUESTAO, TRECHOS)
    assert not resultado.aprovada
    assert "(B)" in resultado.motivo and "(A)" in resultado.motivo


async def test_quem_resolve_nao_ve_o_gabarito(monkeypatch):
    modelo = usar(monkeypatch, extraida(2), Solucao(corretas=[2]))
    await revisor.revisarQuestao(QUESTAO.replace("Gabarito: A", "Gabarito: C SEGREDO"), TRECHOS)
    esquema, mensagens = modelo.chamadas[1]
    assert esquema is Solucao
    enviado = "\n".join(m.content for m in mensagens)
    assert "SEGREDO" not in enviado and "Gabarito" not in enviado
    assert "<<<MATERIAL" in enviado  # os trechos vão como dado


async def test_sem_trecho_reprova(monkeypatch):
    usar(monkeypatch, extraida())
    resultado = await revisor.revisarQuestao(QUESTAO, [])
    assert not resultado.aprovada and "trecho" in resultado.motivo


async def test_sem_fonte_reprova(monkeypatch):
    usar(monkeypatch, extraida())
    resultado = await revisor.revisarQuestao(QUESTAO.replace("Fonte: constituicao.pdf, p. 1", ""), TRECHOS)
    assert not resultado.aprovada and "não cita" in resultado.motivo


async def test_citacao_inventada_reprova(monkeypatch):
    usar(monkeypatch, extraida())
    resultado = await revisor.revisarQuestao(QUESTAO.replace("p. 1", "p. 99"), TRECHOS)
    assert not resultado.aprovada and "não está nos trechos" in resultado.motivo


async def test_nenhuma_ou_varias_corretas_reprovam(monkeypatch):
    usar(monkeypatch, extraida(), Solucao(corretas=[]))
    assert not (await revisor.revisarQuestao(QUESTAO, TRECHOS)).aprovada
    usar(monkeypatch, extraida(), Solucao(corretas=[0, 1]))
    resultado = await revisor.revisarQuestao(QUESTAO, TRECHOS)
    assert not resultado.aprovada and "A, B" in resultado.motivo


async def test_gabarito_fora_das_alternativas_reprova(monkeypatch):
    usar(monkeypatch, extraida(7), Solucao(corretas=[0]))
    assert not (await revisor.revisarQuestao(QUESTAO, TRECHOS)).aprovada


async def test_sem_gabarito_declarado_exige_so_uma_correta(monkeypatch):
    usar(monkeypatch, extraida(None), Solucao(corretas=[0]))
    assert (await revisor.revisarQuestao(QUESTAO, TRECHOS)).aprovada


async def test_texto_que_nao_e_questao_passa_sem_resolver(monkeypatch):
    modelo = usar(monkeypatch, QuestaoExtraida(ehQuestao=False))
    assert (await revisor.revisarQuestao("O material não trata desse assunto.", [])).aprovada
    assert len(modelo.chamadas) == 1


async def test_falha_do_modelo_nao_trava_o_chat(monkeypatch):
    usar(monkeypatch, RuntimeError("429"))
    resultado = await revisor.revisarQuestao(QUESTAO, TRECHOS)
    assert resultado.aprovada and resultado.motivo == revisor.MOTIVO_INDISPONIVEL
    usar(monkeypatch, extraida(), None)
    assert (await revisor.revisarQuestao(QUESTAO, TRECHOS)).motivo == revisor.MOTIVO_INDISPONIVEL


def chamadaRegistrar(gabarito: int) -> AIMessage:
    argumentos = {"alternativas": ALTERNATIVAS, "gabarito": gabarito, "fonte": "constituicao.pdf, p. 1"}
    return AIMessage(content="", tool_calls=[{"name": "registrarQuestao", "args": argumentos, "id": "r1"}])


def test_gabarito_oculto_vai_para_o_revisor():
    texto, guardada = comGabaritoRegistrado("Questão sem resposta", [chamadaRegistrar(1)])
    assert guardada and "Gabarito declarado: a moeda" in texto and "constituicao.pdf, p. 1" in texto
    assert comGabaritoRegistrado("Questão", [AIMessage(content="oi")]) == ("Questão", False)


class ModeloDoGrafo:
    def __init__(self, respostas):
        self.respostas = list(respostas)
        self.chamadas = []

    def bind_tools(self, ferramentas):
        return self

    async def ainvoke(self, mensagens, config=None):
        self.chamadas.append(mensagens)
        return self.respostas.pop(0)


async def test_no_agente_gabarito_errado_e_reprovado_e_refeito(monkeypatch):
    async def buscar(consulta: str) -> str:
        return "[constituicao.pdf, p. 1]\nArt. 1º ... I - a soberania;"

    busca = StructuredTool.from_function(coroutine=buscar, name="buscarNoMaterial", description="busca")
    errada = QUESTAO.replace("Gabarito: A", "Gabarito: B")
    modelo = ModeloDoGrafo(
        [
            AIMessage(content="", tool_calls=[{"name": "buscarNoMaterial", "args": {"consulta": "art 1"}, "id": "b1"}]),
            AIMessage(content=errada),
            AIMessage(content=QUESTAO),
        ]
    )
    usar(monkeypatch, extraida(1), Solucao(corretas=[0]), extraida(0), Solucao(corretas=[0]))
    grafo = agente.construirGrafo(modelo, [busca], None)

    resultado = await grafo.ainvoke(
        {
            "mensagens": [HumanMessage(content="Crie uma questão sobre o art. 1º")],
            "revisoes": 0,
            "aprovada": False,
            "inicioTurno": 0,
            "avisosQuestao": 0,
        }
    )

    assert resultado["revisoes"] == 1
    assert "diverge" in modelo.chamadas[2][-1].content
    assert resultado["mensagens"][-1].content == QUESTAO
