"""Aprovação com argumentos editados: o estudante ajusta a configuração no formulário antes de gerar."""

from fastapi.testclient import TestClient

from assistente.agentes.base import Resposta
from assistente.api import main as api
from assistente.seguranca.aprovacao import FALHA_ACAO, argumentosAprovados

ORIGINAIS = {"assunto": "Atos", "quantidade": 10}
PERMITIDOS = {"assunto", "quantidade", "tipo", "dificuldade", "nome"}


def test_resposta_booleana_mantem_os_argumentos():
    assert argumentosAprovados(ORIGINAIS, True, PERMITIDOS) == (True, ORIGINAIS)
    assert argumentosAprovados(ORIGINAIS, False, PERMITIDOS) == (False, ORIGINAIS)


def test_edicao_troca_so_campos_permitidos():
    resposta = {
        "aprovado": True,
        "argumentos": {"quantidade": 5, "tipo": "certoErrado", "usuarioId": "bia", "arquivos": ["x.pdf"], "extra": 1},
    }

    aprovado, argumentos = argumentosAprovados(ORIGINAIS, resposta, PERMITIDOS)

    assert aprovado is True
    assert argumentos == {"assunto": "Atos", "quantidade": 5, "tipo": "certoErrado"}


def test_resposta_estranha_e_recusa():
    assert argumentosAprovados(ORIGINAIS, "sim", PERMITIDOS) == (False, ORIGINAIS)
    assert argumentosAprovados(ORIGINAIS, {"aprovado": "true"}, PERMITIDOS)[0] is False


def test_rota_aprovar_repassa_os_argumentos(monkeypatch):
    recebido = {}

    class ArquiteturaFalsa:
        async def aprovar(self, usuarioId, conversaId, aprovado, escopo=None, argumentos=None):
            recebido.update(aprovado=aprovado, argumentos=argumentos)
            return Resposta(texto="ok")

    monkeypatch.setattr(api, "obterArquitetura", lambda: ArquiteturaFalsa())
    cliente = TestClient(api.app)

    corpo = {"conversaId": "c", "aprovado": True, "argumentos": {"quantidade": 5}}
    assert cliente.post("/aprovar", headers={"X-Usuario": "ana"}, json=corpo).status_code == 200
    assert recebido == {"aprovado": True, "argumentos": {"quantidade": 5}}

    cliente.post("/aprovar", headers={"X-Usuario": "ana"}, json={"conversaId": "c", "aprovado": False})
    assert recebido == {"aprovado": False, "argumentos": None}


# ---------- argumentos inválidos ----------


def clienteComArquitetura(monkeypatch, recebido: dict):
    class ArquiteturaFalsa:
        async def aprovar(self, usuarioId, conversaId, aprovado, escopo=None, argumentos=None):
            recebido.update(argumentos=argumentos)
            return Resposta(texto="ok")

    monkeypatch.setattr(api, "obterArquitetura", lambda: ArquiteturaFalsa())
    return TestClient(api.app)


def test_rota_aprovar_recusa_argumentos_de_tipo_errado_sem_chamar_o_grafo(monkeypatch):
    recebido = {}
    cliente = clienteComArquitetura(monkeypatch, recebido)

    for ruim in ({"quantidade": "abc"}, {"quantidade": 31}, {"tipo": "dissertativa"}, {"usuarioId": "bia"}):
        corpo = {"conversaId": "c", "aprovado": True, "argumentos": ruim}
        assert cliente.post("/aprovar", headers={"X-Usuario": "ana"}, json=corpo).status_code == 422, ruim
    assert recebido == {}


def test_rota_aprovar_limpa_markdown_e_quebra_de_linha_do_nome(monkeypatch):
    recebido = {}
    cliente = clienteComArquitetura(monkeypatch, recebido)

    corpo = {"conversaId": "c", "aprovado": True, "argumentos": {"nome": "**Revisão**\n_final_", "quantidade": 5}}
    assert cliente.post("/aprovar", headers={"X-Usuario": "ana"}, json=corpo).status_code == 200
    assert recebido["argumentos"] == {"nome": "Revisão final", "quantidade": 5}


async def test_falha_da_ferramenta_depois_de_aprovada_vira_texto_e_nao_erro():
    from langchain_core.tools import StructuredTool
    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.graph import END, START, StateGraph
    from langgraph.types import Command
    from typing_extensions import TypedDict

    from assistente.seguranca.aprovacao import exigirAprovacao

    async def criarCaderno(assunto: str, quantidade: int) -> str:
        raise ValueError("quebrou")

    ferramenta = exigirAprovacao(
        StructuredTool.from_function(coroutine=criarCaderno, name="criarCaderno", description="c")
    )

    class Estado(TypedDict):
        saida: str

    async def no(estado):
        return {"saida": await ferramenta.ainvoke({"assunto": "Atos", "quantidade": 2})}

    grafo = StateGraph(Estado)
    grafo.add_node("no", no)
    grafo.add_edge(START, "no")
    grafo.add_edge("no", END)
    compilado = grafo.compile(checkpointer=InMemorySaver())
    configuracao = {"configurable": {"thread_id": "t"}}

    await compilado.ainvoke({"saida": ""}, config=configuracao)
    final = await compilado.ainvoke(Command(resume=True), config=configuracao)

    assert final["saida"] == FALHA_ACAO
