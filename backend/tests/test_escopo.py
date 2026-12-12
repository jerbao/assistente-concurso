"""Escolha de materiais: a busca e o edital só usam o que o estudante marcou."""

import asyncio

import pytest
from fastapi.testclient import TestClient
from langchain_core.tools import StructuredTool

from assistente.api import main as api
from assistente.conhecimento import material
from assistente.estudo.escopo import Escopo
from assistente.ferramentas import cliente as ferramentas
from assistente.ferramentas.grupos import edital as servidor


class ColecaoFalsa:
    def __init__(self):
        self.filtros = []

    def get(self, where, limit=None, include=None):
        self.filtros.append(where)
        return {"ids": ["x"], "documents": [], "metadatas": []}

    def query(self, query_embeddings, n_results, where, include):
        self.filtros.append(where)
        return {"documents": [["texto"]], "metadatas": [[{"arquivo": "lei.pdf", "pagina": 1}]]}


class EmbeddingsFalsos:
    def embed_query(self, texto):
        return [0.0]


@pytest.fixture
def colecao(monkeypatch):
    falsa = ColecaoFalsa()
    monkeypatch.setattr(material, "obterColecao", lambda: falsa)
    monkeypatch.setattr(material.config, "criarEmbeddings", lambda: EmbeddingsFalsos())
    return falsa


def test_busca_filtra_pelos_arquivos_escolhidos(colecao):
    material.buscarTrechos("ana", "art. 5º da CF", 2, arquivos=["lei.pdf"])

    filtro = {"$and": [{"usuarioId": "ana"}, {"arquivo": {"$in": ["lei.pdf"]}}]}
    assert colecao.filtros[-1] == filtro


def test_busca_sem_escolha_usa_tudo(colecao):
    material.buscarTrechos("ana", "atos", 2)

    assert colecao.filtros[-1] == {"usuarioId": "ana"}


def test_nenhum_arquivo_escolhido_nao_busca(colecao):
    assert material.buscarTrechos("ana", "atos", 2, arquivos=[]) == []
    assert colecao.filtros == []


def test_edital_desmarcado_nao_e_lido(monkeypatch):
    monkeypatch.setattr(servidor.edital, "carregarEdital", lambda usuarioId: pytest.fail("não devia ler"))

    assert "não foi escolhido" in servidor.listarTopicos("ana", usarEdital=False)


def test_escopo_vira_argumentos_ocultos():
    escopo = Escopo(arquivos=("a.pdf",), usarEdital=False)

    assert escopo.argumentosFixos("buscarNoMaterial") == {"arquivos": ["a.pdf"]}
    assert escopo.argumentosFixos("listarTopicos") == {"usarEdital": False}
    assert escopo.argumentosFixos("registrarResposta") == {}
    assert Escopo().argumentosFixos("buscarNoMaterial") == {}


def test_ferramenta_recebe_escopo_sem_o_modelo_ver():
    recebidos = {}

    async def buscar(usuarioId: str, consulta: str, arquivos: list[str] | None = None) -> str:
        recebidos.update(usuarioId=usuarioId, consulta=consulta, arquivos=arquivos)
        return "ok"

    original = StructuredTool.from_function(coroutine=buscar, name="buscarNoMaterial", description="busca")
    original.args_schema = original.tool_call_schema.model_json_schema()
    vinculada = ferramentas.vincularUsuario(original, "ana", Escopo(arquivos=("a.pdf",)))

    assert set(vinculada.args_schema["properties"]) == {"consulta"}
    asyncio.run(vinculada.ainvoke({"consulta": "atos", "arquivos": ["outro.pdf"], "usuarioId": "bia"}))
    assert recebidos == {"usuarioId": "ana", "consulta": "atos", "arquivos": ["a.pdf"]}


def test_chat_repassa_a_escolha(monkeypatch, bancoTemporario):
    recebido = {}

    class ArquiteturaFalsa:
        async def responder(self, usuarioId, conversaId, mensagem, escopo=None):
            recebido["escopo"] = escopo
            from assistente.agentes.base import Resposta

            return Resposta(texto="oi")

    monkeypatch.setattr(api, "obterArquitetura", lambda: ArquiteturaFalsa())
    cliente = TestClient(api.app)

    cliente.post(
        "/chat",
        headers={"X-Usuario": "ana"},
        json={"conversaId": "c1", "mensagem": "oi", "materiais": ["a.pdf"], "usarEdital": False, "usarLeis": True},
    )
    assert recebido["escopo"] == Escopo(arquivos=("a.pdf",), usarEdital=False, usarLeis=True)

    cliente.post("/chat", headers={"X-Usuario": "ana"}, json={"conversaId": "c1", "mensagem": "oi"})
    assert recebido["escopo"] == Escopo()
