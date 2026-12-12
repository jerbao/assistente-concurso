import pytest
from fastapi.testclient import TestClient

from assistente.api import main as api
from assistente.conhecimento import material

CABECALHO = {"X-Usuario": "ana"}


@pytest.fixture
def cliente(bancoTemporario):
    return TestClient(api.app)


def test_material_indexado_com_o_nome_original(cliente, monkeypatch):
    nomes = {}

    def indexarFalso(usuarioId, caminho, nome=None):
        nomes["nome"] = nome
        return 3

    monkeypatch.setattr(material, "indexarPdf", indexarFalso)
    resposta = cliente.post(
        "/material",
        headers=CABECALHO,
        files={"arquivo": ("../lei 8112.pdf", b"%PDF-1.4", "application/pdf")},
        data={"tipo": "material"},
    )

    assert resposta.status_code == 200
    assert nomes["nome"] == "lei 8112.pdf"


def test_lista_materiais_do_usuario(cliente, monkeypatch):
    monkeypatch.setattr(material, "listarArquivos", lambda usuarioId: [{"arquivo": f"{usuarioId}.pdf", "trechos": 2}])

    resposta = cliente.get("/material", headers=CABECALHO)

    assert resposta.json() == [{"arquivo": "ana.pdf", "trechos": 2}]


def test_listar_arquivos_agrupa_trechos(monkeypatch):
    class ColecaoFalsa:
        def get(self, where, include):
            assert where == {"usuarioId": "ana"}
            return {"metadatas": [{"arquivo": "b.pdf"}, {"arquivo": "a.pdf"}, {"arquivo": "b.pdf"}]}

    monkeypatch.setattr(material, "obterColecao", lambda: ColecaoFalsa())

    assert material.listarArquivos("ana") == [{"arquivo": "a.pdf", "trechos": 1}, {"arquivo": "b.pdf", "trechos": 2}]


def test_remocao_isola_arquivo_e_usuario(cliente, tmp_path, monkeypatch):
    monkeypatch.setattr(material, "PASTA_CHROMA", tmp_path / "chroma")
    arquivo = "revisão & exercícios #1.pdf"
    colecao = material.obterColecao()
    colecao.add(
        ids=["ana-1", "ana-2", "ana-outro", "bia-1"],
        embeddings=[[1.0, 0.0]] * 4,
        metadatas=[
            {"usuarioId": "ana", "arquivo": arquivo},
            {"usuarioId": "ana", "arquivo": arquivo},
            {"usuarioId": "ana", "arquivo": "outro.pdf"},
            {"usuarioId": "bia", "arquivo": arquivo},
        ],
    )

    for _ in range(2):
        resposta = cliente.delete("/material", headers=CABECALHO, params={"arquivo": arquivo})
        assert resposta.status_code == 204
    assert set(colecao.get(include=[])["ids"]) == {"ana-outro", "bia-1"}
    assert material.buscarTrechos("ana", "exercícios", arquivos=[arquivo]) == []
