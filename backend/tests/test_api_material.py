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


def test_remove_material_do_usuario(cliente, monkeypatch):
    chamadas = []

    def apagarFalso(usuarioId, arquivo):
        chamadas.append((usuarioId, arquivo))
        return 5

    monkeypatch.setattr(material, "apagarArquivo", apagarFalso)

    resposta = cliente.delete("/material", headers=CABECALHO, params={"arquivo": "Aula 09 - Encoder-Decoder.pdf"})

    assert resposta.status_code == 200
    assert resposta.json() == {"arquivo": "Aula 09 - Encoder-Decoder.pdf", "trechosRemovidos": 5}
    assert chamadas == [("ana", "Aula 09 - Encoder-Decoder.pdf")]


def test_remover_material_inexistente_da_404(cliente, monkeypatch):
    monkeypatch.setattr(material, "apagarArquivo", lambda usuarioId, arquivo: 0)

    resposta = cliente.delete("/material", headers=CABECALHO, params={"arquivo": "nada.pdf"})

    assert resposta.status_code == 404


def test_apagar_arquivo_so_remove_do_proprio_usuario(monkeypatch):
    class ColecaoFalsa:
        def __init__(self):
            self.itens = [
                {"id": "1", "usuarioId": "ana", "arquivo": "a.pdf"},
                {"id": "2", "usuarioId": "bia", "arquivo": "a.pdf"},
                {"id": "3", "usuarioId": "ana", "arquivo": "b.pdf"},
            ]

        def filtrar(self, where):
            condicoes = where["$and"]
            return [i for i in self.itens if all(i[k] == v for c in condicoes for k, v in c.items())]

        def get(self, where, include):
            return {"ids": [i["id"] for i in self.filtrar(where)]}

        def delete(self, where):
            alvo = {i["id"] for i in self.filtrar(where)}
            self.itens = [i for i in self.itens if i["id"] not in alvo]

    colecao = ColecaoFalsa()
    monkeypatch.setattr(material, "obterColecao", lambda: colecao)

    assert material.apagarArquivo("ana", "a.pdf") == 1
    assert material.apagarArquivo("ana", "a.pdf") == 0
    assert [i["id"] for i in colecao.itens] == ["2", "3"]
