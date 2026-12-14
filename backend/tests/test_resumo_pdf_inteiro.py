"""Resumo do PDF inteiro: trechos em ordem de página, sem busca, dentro de um limite de tamanho."""

import asyncio

from fastapi.testclient import TestClient

from assistente.api import main as api
from assistente.conhecimento import material
from assistente.estudo import geracao, resumos
from assistente.estudo.questoes import Fonte
from tests.conftest import ModeloFalso

CABECALHO = {"X-Usuario": "ana"}


class ColecaoDoPdf:
    """Trechos fora de ordem, como o Chroma devolve; o filtro precisa ser só do usuário e dos arquivos."""

    def __init__(self, paginas: int, tamanho: int = 100):
        self.filtros = []
        self.metadados = [
            {"arquivo": "aula07.pdf", "pagina": p, "parte": parte} for p in range(paginas, 0, -1) for parte in (1, 0)
        ]
        self.documentos = [f"p{m['pagina']}.{m['parte']} " + "x" * tamanho for m in self.metadados]

    def get(self, where, limit=None, include=None):
        self.filtros.append(where)
        return {
            "ids": [str(i) for i in range(len(self.documentos))],
            "documents": self.documentos,
            "metadatas": self.metadados,
        }


def test_trechos_vem_em_ordem_de_pagina_e_parte(monkeypatch):
    colecao = ColecaoDoPdf(paginas=3)
    monkeypatch.setattr(material, "obterColecao", lambda: colecao)

    trechos = material.trechosEmOrdem("ana", ["aula07.pdf"], limiteCaracteres=100_000)

    assert [t["texto"].split()[0] for t in trechos] == ["p1.0", "p1.1", "p2.0", "p2.1", "p3.0", "p3.1"]
    assert colecao.filtros == [material.filtroUsuario("ana", ["aula07.pdf"])]


def test_pdf_grande_vira_amostra_espalhada_dentro_do_limite(monkeypatch):
    monkeypatch.setattr(material, "obterColecao", lambda: ColecaoDoPdf(paginas=100, tamanho=1000))

    trechos = material.trechosEmOrdem("ana", ["aula07.pdf"], limiteCaracteres=20_000)

    assert sum(len(t["texto"]) for t in trechos) <= 20_000
    paginas = [t["pagina"] for t in trechos]
    assert paginas == sorted(paginas) and paginas[0] == 1 and paginas[-1] >= 90


def test_resumo_do_pdf_inteiro_nao_busca_e_pede_mais_secoes(monkeypatch):
    monkeypatch.setattr(material, "obterColecao", lambda: ColecaoDoPdf(paginas=2))
    monkeypatch.setattr(geracao.material, "buscarTrechos", lambda *a, **k: (_ for _ in ()).throw(AssertionError))
    secoes = [
        resumos.SecaoBruta(titulo=f"Parte {i}", conteudo="Texto", fontes=[Fonte(arquivo="aula07.pdf", pagina=1)])
        for i in range(15)
    ]
    modelo = ModeloFalso([resumos.ResumoBruto(titulo="Aula 07", secoes=secoes)])
    configuracao = resumos.ConfiguracaoResumo(assunto="Aula 07", estilo="topicos", pdfInteiro=True)

    resumo = asyncio.run(resumos.gerarResumo("ana", configuracao, ["aula07.pdf"], modelo))

    assert len(resumo.secoes) == resumos.MAXIMO_SECOES_PDF_INTEIRO
    pedido = modelo.chamadas[0][1][1].content
    assert "material inteiro" in pedido and "[aula07.pdf, p. 1]" in pedido and "[aula07.pdf, p. 2]" in pedido


def test_rota_pdf_inteiro_exige_material(monkeypatch):
    cliente = TestClient(api.app)
    corpo = {"assunto": "Aula 07", "estilo": "topicos", "pdfInteiro": True}

    assert cliente.post("/resumos", headers=CABECALHO, json=corpo).status_code == 422
    assert cliente.post("/resumos", headers=CABECALHO, json={**corpo, "materiais": []}).status_code == 422


def test_rota_pdf_inteiro_usa_os_trechos_dos_arquivos_pedidos(monkeypatch):
    pedidos = []

    def trechos(usuarioId, arquivos, limiteCaracteres):
        pedidos.append((usuarioId, arquivos))
        return [{"arquivo": "aula07.pdf", "pagina": 3, "texto": "YOLO divide a imagem em grade."}]

    monkeypatch.setattr(material, "trechosEmOrdem", trechos)
    bruto = resumos.ResumoBruto(
        titulo="Aula 07",
        secoes=[resumos.SecaoBruta(titulo="YOLO", conteudo="Grade", fontes=[Fonte(arquivo="aula07.pdf", pagina=3)])],
    )
    monkeypatch.setattr(geracao.config, "criarModelo", lambda **_: ModeloFalso([bruto]))

    resposta = TestClient(api.app).post(
        "/resumos",
        headers=CABECALHO,
        json={"assunto": "Aula 07", "estilo": "topicos", "pdfInteiro": True, "materiais": ["pasta/aula07.pdf"]},
    )

    assert resposta.status_code == 200, resposta.text
    assert resposta.json()["secoes"][0]["titulo"] == "YOLO"
    assert pedidos == [("ana", ["aula07.pdf"])]


def test_pdf_sem_trecho_vira_erro_sem_chamar_o_modelo(monkeypatch):
    monkeypatch.setattr(material, "trechosEmOrdem", lambda *a, **k: [])
    modelo = ModeloFalso([])
    configuracao = resumos.ConfiguracaoResumo(assunto="Aula 07", pdfInteiro=True)

    try:
        asyncio.run(resumos.gerarResumo("ana", configuracao, ["aula07.pdf"], modelo))
    except geracao.ErroGeracao as erro:
        assert "PDF" in str(erro)
    else:
        raise AssertionError("deveria falhar")
    assert modelo.chamadas == []
