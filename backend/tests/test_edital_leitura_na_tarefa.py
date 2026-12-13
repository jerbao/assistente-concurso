import io
import tempfile
import threading
import time

import pytest
from pypdf import PdfWriter

from assistente.conhecimento.edital import download, leitura
from tests.test_api_edital import CABECALHO, aguardar, enviarEdital, pdfDoExemplo

PDF_CORROMPIDO = b"%PDF-1.4 isto nao e um pdf de verdade"
MENSAGEM_CORROMPIDO = "Não consegui abrir o PDF."
MENSAGEM_SEM_TEXTO = "O PDF quase não tem texto"


def pdfSemTexto() -> bytes:
    escritor = PdfWriter()
    escritor.add_blank_page(width=200, height=200)
    saida = io.BytesIO()
    escritor.write(saida)
    return saida.getvalue()


@pytest.fixture
def pastaTemporaria(tmp_path, monkeypatch):
    pasta = tmp_path / "temporarios"
    pasta.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(pasta))
    return pasta


@pytest.fixture
def leituraSegura(monkeypatch):
    """Segura a leitura do PDF até o teste soltar; devolve páginas fixas (ler o PDF real leva ~3 s)."""
    liberar = threading.Event()
    iniciou = threading.Event()

    def segurar(caminho, parar=None):
        iniciou.set()
        assert liberar.wait(10)
        return ["texto do edital"]

    monkeypatch.setattr(leitura, "lerPaginas", segurar)
    yield liberar, iniciou
    liberar.set()


def enviarBytes(cliente, conteudo):
    return cliente.post(
        "/material",
        headers=CABECALHO,
        files={"arquivo": ("edital.pdf", conteudo, "application/pdf")},
        data={"tipo": "edital"},
    )


@pytest.mark.parametrize(
    "conteudo, mensagem", [(PDF_CORROMPIDO, MENSAGEM_CORROMPIDO), (pdfSemTexto(), MENSAGEM_SEM_TEXTO)]
)
def test_upload_de_edital_ilegivel_responde_202_e_a_tarefa_vira_erro_422(cliente, pastaTemporaria, conteudo, mensagem):
    estado = aguardar(cliente, enviarBytes(cliente, conteudo))

    assert estado["status"] == "erro"
    assert estado["codigo"] == 422
    assert mensagem in estado["erro"]
    assert list(pastaTemporaria.iterdir()) == []
    assert cliente.get("/edital", headers=CABECALHO).status_code == 404


def test_upload_de_edital_responde_202_antes_de_ler_o_pdf(cliente, extracaoFalsa, leituraSegura):
    liberar, iniciou = leituraSegura
    inicio = time.monotonic()

    resposta = enviarEdital(cliente)

    assert resposta.status_code == 202
    assert time.monotonic() - inicio < 5
    assert iniciou.wait(5)  # a leitura roda, mas dentro da tarefa
    estado = cliente.get(f"/tarefas/{resposta.json()['tarefa']}", headers=CABECALHO).json()
    assert estado["status"] == "rodando"
    liberar.set()
    assert aguardar(cliente, resposta)["status"] == "pronta"


def test_temporario_existe_durante_a_leitura_e_some_depois(cliente, extracaoFalsa, pastaTemporaria, leituraSegura):
    liberar, iniciou = leituraSegura

    resposta = enviarEdital(cliente)

    assert resposta.status_code == 202
    assert iniciou.wait(5)
    assert len(list(pastaTemporaria.iterdir())) == 1
    liberar.set()
    assert aguardar(cliente, resposta)["status"] == "pronta"
    assert list(pastaTemporaria.iterdir()) == []


def test_upload_de_edital_valido_apaga_o_temporario(cliente, extracaoFalsa, pastaTemporaria, monkeypatch):
    monkeypatch.setattr(leitura, "lerPaginas", lambda caminho, parar=None: [caminho.read_bytes()[:4].decode()])
    estado = aguardar(cliente, enviarEdital(cliente))

    assert estado["status"] == "pronta"
    assert list(pastaTemporaria.iterdir()) == []


@pytest.mark.parametrize(
    "conteudo, mensagem", [(PDF_CORROMPIDO, MENSAGEM_CORROMPIDO), (pdfSemTexto(), MENSAGEM_SEM_TEXTO)]
)
def test_edital_por_link_ilegivel_responde_202_e_a_tarefa_vira_erro_422(
    cliente, monkeypatch, pastaTemporaria, conteudo, mensagem
):
    async def baixarFalso(url, **_):
        return conteudo

    monkeypatch.setattr(download, "baixarPdf", baixarFalso)

    resposta = cliente.post("/edital/url", json={"url": "https://exemplo.gov.br/e.pdf"}, headers=CABECALHO)
    estado = aguardar(cliente, resposta)

    assert estado["status"] == "erro"
    assert estado["codigo"] == 422
    assert mensagem in estado["erro"]
    assert list(pastaTemporaria.iterdir()) == []


def test_edital_por_link_responde_202_antes_de_ler_o_pdf(cliente, extracaoFalsa, monkeypatch, leituraSegura):
    liberar, iniciou = leituraSegura

    async def baixarFalso(url, **_):
        return pdfDoExemplo()

    monkeypatch.setattr(download, "baixarPdf", baixarFalso)

    resposta = cliente.post("/edital/url", json={"url": "https://exemplo.gov.br/e.pdf"}, headers=CABECALHO)

    assert resposta.status_code == 202
    assert iniciou.wait(5)
    assert not liberar.is_set()  # a resposta saiu com a leitura ainda parada


def test_edital_por_link_valido_apaga_o_temporario(cliente, extracaoFalsa, monkeypatch, pastaTemporaria):
    async def baixarFalso(url, **_):
        return pdfDoExemplo()

    monkeypatch.setattr(download, "baixarPdf", baixarFalso)
    monkeypatch.setattr(leitura, "lerPaginas", lambda caminho, parar=None: [caminho.read_bytes()[:4].decode()])

    resposta = cliente.post("/edital/url", json={"url": "https://exemplo.gov.br/e.pdf"}, headers=CABECALHO)

    assert aguardar(cliente, resposta)["status"] == "pronta"
    assert list(pastaTemporaria.iterdir()) == []
