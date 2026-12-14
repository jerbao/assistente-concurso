"""Tópicos de cada PDF para escolher no novo caderno: títulos agrupados por arquivo e dentro dos limites do assunto."""

from fastapi.testclient import TestClient

from assistente.api import main as api
from assistente.conhecimento import material
from assistente.estudo import questoes

CABECALHO = {"X-Usuario": "ana"}


def titulos(arquivo: str, quantidade: int, tamanho: int = 10) -> list[dict]:
    return [{"arquivo": arquivo, "pagina": i, "titulo": f"{arquivo[:3]}{i:0{tamanho - 3}d}"} for i in range(quantidade)]


def test_agrupa_por_arquivo_na_ordem_das_paginas(monkeypatch):
    lista = titulos("aula1.pdf", 3) + titulos("aula2.pdf", 2)
    monkeypatch.setattr(material, "titulosDosArquivos", lambda usuarioId, arquivos, limite: lista)

    grupos = material.topicosPorArquivo("ana", ["aula1.pdf", "aula2.pdf"], maximo=40, tamanhoMaximo=2000)

    assert [g["arquivo"] for g in grupos] == ["aula1.pdf", "aula2.pdf"]
    assert grupos[0]["topicos"] == [t["titulo"] for t in lista[:3]]


def test_pdf_grande_cabe_inteiro_num_caderno(monkeypatch):
    # 100 títulos de 30 letras: nem 40 tópicos nem 2000 caracteres podem passar, para "todos" funcionar.
    lista = titulos("grande.pdf", 100, tamanho=30)
    monkeypatch.setattr(material, "titulosDosArquivos", lambda usuarioId, arquivos, limite: lista)

    topicos = material.topicosPorArquivo("ana", ["grande.pdf"], maximo=40, tamanhoMaximo=2000)[0]["topicos"]

    assert 0 < len(topicos) <= 40 and len("\n".join(topicos)) <= 2000
    assert topicos[0] == lista[0]["titulo"]  # amostra espalhada, começando do início do PDF
    assert topicos == sorted(topicos)


def test_rota_devolve_topicos_so_dos_materiais_pedidos(monkeypatch):
    pedidos = []

    def falso(usuarioId, arquivos, limite):
        pedidos.append((usuarioId, arquivos))
        return titulos("ml.pdf", 2)

    monkeypatch.setattr(material, "titulosDosArquivos", falso)

    resposta = TestClient(api.app).post("/cadernos/topicos", headers=CABECALHO, json={"materiais": ["pasta/ml.pdf"]})

    assert resposta.status_code == 200
    assert resposta.json() == [{"arquivo": "ml.pdf", "topicos": ["ml.0000000", "ml.0000001"]}]
    assert pedidos == [("ana", ["ml.pdf"])]


def test_rota_respeita_os_limites_do_assunto(monkeypatch):
    monkeypatch.setattr(material, "titulosDosArquivos", lambda u, a, limite: titulos("x.pdf", 90, tamanho=60))

    topicos = TestClient(api.app).post("/cadernos/topicos", headers=CABECALHO, json={"materiais": ["x.pdf"]}).json()[0]

    assert len(topicos["topicos"]) <= questoes.MAX_TOPICOS_ASSUNTO
    assert len("\n".join(topicos["topicos"])) <= questoes.TAMANHO_MAXIMO_ASSUNTO


def test_rota_sem_material_e_falha_da_base(monkeypatch):
    cliente = TestClient(api.app)
    assert cliente.post("/cadernos/topicos", headers=CABECALHO, json={"materiais": []}).status_code == 422

    def quebra(*_):
        raise RuntimeError("chroma fora")

    monkeypatch.setattr(material, "titulosDosArquivos", quebra)
    resposta = cliente.post("/cadernos/topicos", headers=CABECALHO, json={"materiais": ["x.pdf"]})
    assert resposta.status_code == 503
