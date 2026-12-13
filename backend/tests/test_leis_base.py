from threading import Event

from fastapi.testclient import TestClient
from langchain_core.embeddings import DeterministicFakeEmbedding

from assistente.api import main as api
from assistente.conhecimento import material
from assistente.estudo.escopo import Escopo
from assistente.ferramentas.grupos.material import buscarNoMaterial


def test_leis_opcionais_com_pdfs_reais(tmp_path, monkeypatch):
    monkeypatch.setattr(material, "PASTA_CHROMA", tmp_path / "chroma")
    monkeypatch.setattr(material.config, "criarEmbeddings", lambda: DeterministicFakeEmbedding(size=16))
    assert material.prepararLeisBase() > 0
    assert material.prepararLeisBase() == 0
    assert {item["arquivo"] for item in material.listarArquivos("ana", usarLeis=True)} == {
        "constituicao.pdf",
        "lei_8112_1990.pdf",
        "lei_9784_1999.pdf",
    }
    pergunta = "O que diz o art. 5º da CF?"
    assert material.buscarTrechos("ana", pergunta) == []
    assert material.listarArquivos("ana") == []
    escopo = Escopo(arquivos=(), usarLeis=True)
    assert "constituicao.pdf" in buscarNoMaterial("ana", pergunta, **escopo.argumentosFixos("buscarNoMaterial"))

    monkeypatch.setattr(material, "lerPaginasPdf", lambda _: ["Notas de matemática."])
    material.indexarPdf("ana", tmp_path / "aula.pdf")
    material.indexarPdf("bia", tmp_path / "segredo.pdf")
    assert {
        t["arquivo"] for t in material.buscarTrechos("ana", pergunta, arquivos=["aula.pdf"], distanciaMaxima=None)
    } == {"aula.pdf"}
    mistos = material.buscarTrechos("ana", pergunta, arquivos=["aula.pdf"], usarLeis=True, distanciaMaxima=None)
    assert mistos[0]["arquivo"] == "constituicao.pdf"
    assert all(t["arquivo"] != "segredo.pdf" for t in mistos)


def test_health_responde_durante_indexacao(monkeypatch):
    iniciou, liberar = Event(), Event()

    def indexar():
        iniciou.set()
        assert liberar.wait(10)

    monkeypatch.setattr(material, "prepararLeisBase", indexar)
    with TestClient(api.app) as cliente:
        try:
            assert iniciou.wait(5)
            assert cliente.get("/health").status_code == 200
            assert cliente.get("/material", headers={"X-Usuario": "__base__"}).status_code == 422
        finally:
            liberar.set()
