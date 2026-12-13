"""Ferramenta criarCaderno do chat: gera, salva, devolve o cartão e fica atrás da aprovação."""

import asyncio
import json

import pytest
from langchain_core.messages import AIMessage, ToolMessage

from assistente.agentes import base
from assistente.estudo import cadernos, questoes
from assistente.estudo.escopo import Escopo
from assistente.ferramentas import cliente
from assistente.ferramentas.grupos import cadernos as grupoCadernos


def questao(n: int) -> questoes.Questao:
    return questoes.Questao(
        id=f"{n:032x}",
        enunciado=f"Enunciado {n}",
        alternativas=["a", "b", "c"],
        gabarito=1,
        dica="dica",
        resolucao="resolução",
        fontes=[questoes.Fonte(arquivo="dl.pdf", pagina=n)],
    )


@pytest.fixture(autouse=True)
def banco(tmp_path, monkeypatch):
    monkeypatch.setattr(cadernos, "ARQUIVO_BANCO", tmp_path / "estudo.db")


@pytest.fixture
def geracao(monkeypatch):
    chamadas = []

    async def gerarFalso(usuarioId, configuracao, arquivos, usarEdital, modelo=None, evitar=None):
        chamadas.append(
            {"usuarioId": usuarioId, "configuracao": configuracao, "arquivos": arquivos, "usarEdital": usarEdital}
        )
        lote = [questao(n) for n in range(1, configuracao.quantidade + 1)]
        return questoes.ProvaGerada(assunto=configuracao.assunto, banca=None, questoes=lote)

    monkeypatch.setattr(grupoCadernos.questoes, "gerarQuestoes", gerarFalso)
    return chamadas


def criar(**argumentos) -> str:
    return asyncio.run(grupoCadernos.criarCaderno(**argumentos))


def test_cria_caderno_e_devolve_cartao(geracao):
    texto = criar(
        usuarioId="ana",
        assunto=" Transformers ",
        quantidade=2,
        tipo="certoErrado",
        dificuldade="facil",
        arquivos=["../dl.pdf"],
        usarEdital=False,
    )

    dados = json.loads(texto)["caderno"]
    assert dados["total"] == 2
    assert dados["nome"] == "Transformers"
    salvo = cadernos.carregarCaderno("ana", dados["id"])
    assert salvo is not None and salvo.total == 2
    assert salvo.configuracao.tipo == "certoErrado"
    assert salvo.configuracao.materiais == ["dl.pdf"]
    assert geracao[0]["arquivos"] == ["dl.pdf"]
    assert geracao[0]["usarEdital"] is False
    assert cadernos.carregarCaderno("bia", dados["id"]) is None


@pytest.mark.parametrize("quantidade", [0, 31])
def test_quantidade_fora_do_limite_nao_gera(geracao, quantidade):
    texto = criar(usuarioId="ana", assunto="Transformers", quantidade=quantidade)

    assert "1 a 30" in texto
    assert geracao == []


def test_erro_de_geracao_vira_texto(monkeypatch):
    async def falha(*args, **kwargs):
        raise questoes.ErroQuestoes("Não achei nada no material.")

    monkeypatch.setattr(grupoCadernos.questoes, "gerarQuestoes", falha)

    assert criar(usuarioId="ana", assunto="Transformers", quantidade=2) == "Não achei nada no material."
    assert cadernos.listarCadernos("ana") == []


def test_escopo_injeta_base_no_caderno():
    assert Escopo(arquivos=("a.pdf",), usarEdital=False).argumentosFixos("criarCaderno") == {
        "arquivos": ["a.pdf"],
        "usarEdital": False,
    }
    assert Escopo().argumentosFixos("criarCaderno") == {}


def test_extrair_cartoes_le_so_criarCaderno_valido():
    valido = json.dumps({"caderno": {"id": "a" * 32, "nome": "Transformers", "total": 20}})
    mensagens = [
        AIMessage(content="ok"),
        ToolMessage(content=valido, tool_call_id="1", name="criarCaderno"),
        ToolMessage(content="Não achei nada no material.", tool_call_id="2", name="criarCaderno"),
        ToolMessage(content="{quebrado", tool_call_id="3", name="criarCaderno"),
        ToolMessage(content=valido, tool_call_id="4", name="buscarNoMaterial"),
    ]

    assert base.extrairCartoes(mensagens) == [
        {"tipo": "caderno", "id": "a" * 32, "titulo": "Transformers", "total": 20}
    ]


def test_cartao_recusa_id_fora_do_formato():
    assert base.cartaoDoResultado(json.dumps({"caderno": {"id": "../x", "nome": "n", "total": 1}})) is None


def test_criarCaderno_exige_aprovacao():
    assert "criarCaderno" in cliente.FERRAMENTAS_COM_APROVACAO


def test_resposta_do_chat_leva_os_cartoes(monkeypatch):
    from fastapi.testclient import TestClient

    from assistente.api import main as api

    cartao = {"tipo": "caderno", "id": "a" * 32, "titulo": "Transformers", "total": 2}

    class ArquiteturaFalsa:
        async def responder(self, usuarioId, conversaId, mensagem, escopo=None):
            return base.Resposta(texto="Pronto.", ferramentas=["criarCaderno"], cartoes=[cartao])

    monkeypatch.setattr(api, "obterArquitetura", lambda: ArquiteturaFalsa())
    resposta = TestClient(api.app).post(
        "/chat", headers={"X-Usuario": "ana"}, json={"conversaId": "c", "mensagem": "oi"}
    )

    assert resposta.status_code == 200
    assert resposta.json()["cartoes"] == [cartao]


def test_texto_da_aprovacao_do_caderno_e_legivel():
    assert "confirme" in base.textoAprovacao({"ferramenta": "criarCaderno", "argumentos": {}}).lower()
    assert base.textoAprovacao({"ferramenta": "apagarProgresso", "argumentos": {}}) == (
        "Ação pendente de aprovação: apagarProgresso."
    )


def test_nome_escolhido_no_formulario_vira_o_nome_do_caderno(geracao):
    dados = json.loads(criar(usuarioId="ana", assunto="Transformers", quantidade=1, nome="  Revisão  da prova "))[
        "caderno"
    ]
    assert dados["nome"] == "Revisão da prova"


def test_texto_depois_da_aprovacao_vem_do_cartao_e_nao_do_modelo():
    from assistente.agentes.base import Resposta, concluirAprovacao

    cartao = {"tipo": "caderno", "id": "a" * 32, "titulo": "Transformers", "total": 2}
    resposta = Resposta(texto="Você pediu 10, mas gerei 2.", cartoes=[cartao])

    assert concluirAprovacao(resposta).texto == "Pronto! Criei o caderno **Transformers** com 2 questões."
    sem_cartao = Resposta(texto="Tudo bem, não gerei.")
    assert concluirAprovacao(sem_cartao) is sem_cartao


def test_aprovar_das_arquiteturas_usa_o_texto_do_cartao():
    import inspect

    from assistente.agentes import agente, multiagente

    for modulo in (agente, multiagente):
        assert "concluirAprovacao(" in inspect.getsource(modulo.aprovar)


# ---------- um caderno por turno ----------


def chamadasCaderno(n: int, outra: bool = False) -> AIMessage:
    chamadas = [
        {"name": "criarCaderno", "args": {"assunto": f"A{i}", "quantidade": 2}, "id": f"k{i}"} for i in range(n)
    ]
    if outra:
        chamadas.append({"name": "buscarNoMaterial", "args": {"consulta": "x"}, "id": "b1"})
    return AIMessage(content="", tool_calls=chamadas, additional_kwargs={"tool_calls": [{"id": "bruto"}]})


def test_so_a_primeira_chamada_de_criar_caderno_fica():
    limpa = base.limitarChamada(chamadasCaderno(3, outra=True), "criarCaderno", [])

    assert [c["id"] for c in limpa.tool_calls] == ["k0", "b1"]
    assert "tool_calls" not in limpa.additional_kwargs


def test_criar_caderno_ja_chamado_no_turno_nao_roda_de_novo():
    anterior = chamadasCaderno(1)

    limpa = base.limitarChamada(chamadasCaderno(1, outra=True), "criarCaderno", [anterior])

    assert [c["id"] for c in limpa.tool_calls] == ["b1"]


def test_resposta_sem_excesso_volta_igual():
    resposta = chamadasCaderno(1)
    assert base.limitarChamada(resposta, "criarCaderno", []) is resposta
