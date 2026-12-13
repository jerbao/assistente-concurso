from datetime import date

import pytest
from fastapi.testclient import TestClient

from assistente.api import main as api
from assistente.conhecimento.edital import extracao
from assistente.conhecimento.edital.modelos import Disciplina, Edital, ResultadoExtracao, ResumoEdital
from tests.conftest import CAMINHO_EDITAL_EXEMPLO

CABECALHO = {"X-Usuario": "ana"}


@pytest.fixture
def cliente(bancoTemporario):
    return TestClient(api.app)


@pytest.fixture
def extracaoFalsa(monkeypatch):
    chamadas = {}

    async def resumoFalso(paginas, modelo=None):
        chamadas["resumo"] = len(paginas)
        return ResumoEdital(banca="FGV", orgao="TJPB", dataProva=date(2027, 1, 24), cargos=["Analista Judiciário"])

    async def cargoFalso(paginas, cargo, modelo=None):
        chamadas["cargo"] = cargo
        edital = Edital(
            banca="FGV",
            cargo=cargo,
            dataProva=date(2027, 1, 24),
            disciplinas=[Disciplina(nome="Português", topicos=["Crase"])],
        )
        return ResultadoExtracao(edital=edital, avisos=["confira a data"])

    monkeypatch.setattr(extracao, "extrairResumo", resumoFalso)
    monkeypatch.setattr(extracao, "extrairCargo", cargoFalso)
    return chamadas


def enviarEdital(cliente):
    conteudo = CAMINHO_EDITAL_EXEMPLO.read_bytes()
    return cliente.post(
        "/material",
        headers=CABECALHO,
        files={"arquivo": ("edital.pdf", conteudo, "application/pdf")},
        data={"tipo": "edital"},
    )


def test_envio_do_edital_devolve_cargos_sem_salvar(cliente, extracaoFalsa):
    resposta = enviarEdital(cliente)

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["tipo"] == "edital"
    assert corpo["resumo"]["cargos"] == ["Analista Judiciário"]
    assert extracaoFalsa["resumo"] == 55
    assert cliente.get("/edital", headers=CABECALHO).status_code == 404


def test_extrair_sem_rascunho_da_404(cliente, extracaoFalsa):
    resposta = cliente.post("/edital/extrair", headers=CABECALHO, json={"cargo": "Analista"})

    assert resposta.status_code == 404


def test_fluxo_extrair_confirmar_e_consultar(cliente, extracaoFalsa):
    enviarEdital(cliente)

    rascunho = cliente.post("/edital/extrair", headers=CABECALHO, json={"cargo": "Analista Judiciário"})
    assert rascunho.status_code == 200
    assert rascunho.json()["avisos"] == ["confira a data"]
    assert cliente.get("/edital", headers=CABECALHO).status_code == 404

    confirmado = cliente.post("/edital/confirmar", headers=CABECALHO, json=rascunho.json()["edital"])
    assert confirmado.status_code == 200

    salvo = cliente.get("/edital", headers=CABECALHO).json()
    assert salvo["cargo"] == "Analista Judiciário"
    assert cliente.get("/edital", headers={"X-Usuario": "bia"}).status_code == 404


def test_erro_de_extracao_vira_422(cliente, monkeypatch):
    async def falhar(paginas, modelo=None):
        raise extracao.ErroExtracao("não achei os cargos")

    monkeypatch.setattr(extracao, "extrairResumo", falhar)

    resposta = enviarEdital(cliente)

    assert resposta.status_code == 422
    assert "cargos" in resposta.json()["detail"]


def test_confirmar_valida_o_edital(cliente):
    resposta = cliente.post("/edital/confirmar", headers=CABECALHO, json={"banca": "FGV"})

    assert resposta.status_code == 422


def test_cadastro_manual(cliente):
    resposta = cliente.post(
        "/edital/manual",
        headers=CABECALHO,
        json={
            "banca": "FGV",
            "cargo": "Analista",
            "dataProva": "2027-01-24",
            "disciplinas": "Português (10): Crase; Regência\nDireito Constitucional",
        },
    )

    assert resposta.status_code == 200
    salvo = cliente.get("/edital", headers=CABECALHO).json()
    assert [d["nome"] for d in salvo["disciplinas"]] == ["Português", "Direito Constitucional"]


def test_cadastro_manual_vazio_da_422(cliente):
    resposta = cliente.post(
        "/edital/manual",
        headers=CABECALHO,
        json={"banca": "FGV", "cargo": "Analista", "disciplinas": "  "},
    )

    assert resposta.status_code == 422


def test_novo_pdf_com_falha_apaga_rascunho_antigo(cliente, extracaoFalsa, monkeypatch):
    enviarEdital(cliente)

    async def falhar(paginas, modelo=None):
        raise extracao.ErroExtracao("não achei os cargos")

    monkeypatch.setattr(extracao, "extrairResumo", falhar)
    enviarEdital(cliente)

    resposta = cliente.post("/edital/extrair", headers=CABECALHO, json={"cargo": "Analista"})
    assert resposta.status_code == 404


def test_campos_so_com_espacos_sao_recusados(cliente):
    resposta = cliente.post(
        "/edital/manual",
        headers=CABECALHO,
        json={"banca": "   ", "cargo": "Analista", "disciplinas": "Português"},
    )

    assert resposta.status_code == 422


def test_listar_topicos_envelopa_dados_do_edital(bancoTemporario):
    from assistente.conhecimento.edital import repositorio
    from assistente.ferramentas.grupos import edital as servidor

    repositorio.salvarEdital(
        "ana", Edital(banca="FGV", cargo="A", disciplinas=[Disciplina(nome="P", topicos=["Crase"])])
    )

    saida = servidor.listarTopicos("ana")

    assert "<<<EDITAL" in saida and "Crase" in saida


# -- POST /edital/url (o download em si é testado em test_edital_download.py) --


def pdfDoExemplo() -> bytes:
    return CAMINHO_EDITAL_EXEMPLO.read_bytes()


def test_edital_por_link_segue_o_mesmo_fluxo_do_upload(cliente, extracaoFalsa, monkeypatch):
    from assistente.conhecimento.edital import download

    pedidas = []

    async def baixarFalso(url, **_):
        pedidas.append(url)
        return pdfDoExemplo()

    monkeypatch.setattr(download, "baixarPdf", baixarFalso)

    resposta = cliente.post("/edital/url", json={"url": "https://exemplo.gov.br/edital.pdf"}, headers=CABECALHO)

    assert resposta.status_code == 200
    assert resposta.json()["tipo"] == "edital"
    assert resposta.json()["resumo"]["cargos"]
    assert pedidas == ["https://exemplo.gov.br/edital.pdf"]
    assert cliente.get("/edital", headers=CABECALHO).status_code == 404  # só vira edital depois de confirmar


@pytest.mark.parametrize("status", [413, 422, 502])
def test_erro_de_download_vira_o_status_do_erro(cliente, monkeypatch, status):
    from assistente.conhecimento.edital import download

    async def falhar(url, **_):
        raise download.ErroDownload("não deu", status)

    monkeypatch.setattr(download, "baixarPdf", falhar)

    resposta = cliente.post("/edital/url", json={"url": "https://exemplo.gov.br/a.pdf"}, headers=CABECALHO)

    assert resposta.status_code == status
    assert resposta.json()["detail"] == "não deu"


def test_edital_por_link_valida_o_pedido(cliente):
    assert cliente.post("/edital/url", json={"url": ""}, headers=CABECALHO).status_code == 422
    assert (
        cliente.post("/edital/url", json={"url": "https://a.gov.br/" + "a" * 3000}, headers=CABECALHO).status_code
        == 422
    )
    assert cliente.post("/edital/url", json={"url": "https://a.gov.br/a.pdf"}).status_code == 422  # sem X-Usuario


def test_edital_por_link_recusa_endereco_interno_de_ponta_a_ponta(cliente):
    resposta = cliente.post("/edital/url", json={"url": "https://169.254.169.254/latest/"}, headers=CABECALHO)

    assert resposta.status_code == 422
    assert "não é permitido" in resposta.json()["detail"]


def test_remover_edital_apaga_so_o_do_aluno(cliente):
    corpo = {"banca": "FGV", "cargo": "Analista", "disciplinas": "Português: Crase"}
    cliente.post("/edital/manual", headers=CABECALHO, json=corpo)
    cliente.post("/edital/manual", headers={"X-Usuario": "bruno"}, json=corpo)

    resposta = cliente.delete("/edital", headers=CABECALHO)

    assert resposta.status_code == 200
    assert resposta.json() == {"status": "removido"}
    assert cliente.get("/edital", headers=CABECALHO).status_code == 404
    assert cliente.get("/edital", headers={"X-Usuario": "bruno"}).status_code == 200
    assert cliente.delete("/edital", headers=CABECALHO).status_code == 404
