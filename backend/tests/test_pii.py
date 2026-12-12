from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from langchain_core.embeddings import DeterministicFakeEmbedding
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from assistente.api import main as api
from assistente.conhecimento import material
from assistente.seguranca import entrada, saida
from tests.conftest import ModeloFalso


@pytest.mark.parametrize("tipo", ["material", "edital"])
def test_recusa_pdf_falso(tipo):
    resposta = TestClient(api.app).post(
        "/material",
        headers={"X-Usuario": "ana"},
        data={"tipo": tipo},
        files={"arquivo": ("texto.pdf", b"texto comum", "application/pdf")},
    )
    assert resposta.status_code == 422


async def test_cpf_no_classificador_e_na_saida(monkeypatch):
    modelo = ModeloFalso([entrada.ClassificacaoEntrada(categoria="permitido", motivo="ok")])
    monkeypatch.setattr(entrada.config, "criarModelo", lambda: modelo)
    await entrada.verificarEntrada("CPF 123.456.789-00", "CPF 12345678900")
    texto = modelo.chamadas[0][1][-1].content
    assert texto.count("[CPF oculto]") == 2
    assert "12345678900" not in texto and "123.456.789-00" not in texto
    assert saida.verificarSaida("CPF 12345678900.", []) == "CPF [CPF oculto]."


def test_upload_mascara_texto_do_pdf_antes_dos_embeddings(monkeypatch, tmp_path):
    escritor = PdfWriter()
    pagina = escritor.add_blank_page(width=500, height=100)
    fonte = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    pagina[NameObject("/Resources")] = DictionaryObject(
        {NameObject("/Font"): DictionaryObject({NameObject("/F1"): fonte})}
    )
    fluxo = DecodedStreamObject()
    fluxo.set_data(b"BT /F1 12 Tf 10 50 Td (Cadastro 123.456.789-00.) Tj ET")
    pagina.replace_contents(fluxo)
    pdf = BytesIO()
    escritor.write(pdf)

    class Embeddings(DeterministicFakeEmbedding):
        def embed_documents(self, textos):
            assert textos == ["Cadastro [CPF oculto]."]
            return super().embed_documents(textos)

    monkeypatch.setattr(material, "PASTA_CHROMA", tmp_path / "chroma")
    monkeypatch.setattr(material.config, "criarEmbeddings", lambda: Embeddings(size=16))
    resposta = TestClient(api.app).post(
        "/material",
        headers={"X-Usuario": "ana"},
        data={"tipo": "material"},
        files={"arquivo": ("cadastro.pdf", pdf.getvalue(), "application/pdf")},
    )
    assert resposta.status_code == 200
    assert material.obterColecao().get()["documents"] == ["Cadastro [CPF oculto]."]
