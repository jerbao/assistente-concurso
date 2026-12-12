from langchain_core.embeddings import DeterministicFakeEmbedding

from assistente.conhecimento import leis as material_leis
from assistente.conhecimento import material


def paginasLei():
    return [
        "LEI Nº 9.999\nO PRESIDENTE DA REPÚBLICA faz saber:\nCAPÍTULO I\nArt. 1o Esta Lei trata de prazos.\nArt. 2º Os prazos contam em dias úteis.",
        "Parágrafo único. Exceto feriados.\n" + "\n".join(f"Art.\xa0{n}. Regra {n}." for n in range(3, 12)),
        "Art. 12-A. Regra nova.\nArt. 13 " + "texto longo " * 300,
    ]


def test_divide_lei_por_artigo_com_pagina():
    trechos = material_leis.dividirPorArtigo(paginasLei())

    porArtigo = {(t["artigo"], t["parte"]): t for t in trechos}
    assert porArtigo[("1", 0)]["pagina"] == 1
    assert "Parágrafo único" in porArtigo[("2", 0)]["texto"]
    assert porArtigo[("2", 0)]["pagina"] == 1
    assert porArtigo[("5", 0)]["pagina"] == 2
    assert ("12-A", 0) in porArtigo
    assert ("13", 1) in porArtigo
    assert porArtigo[("1", 0)]["texto"].startswith("Art. 1")
    assert any(t["artigo"] == "" and "PRESIDENTE" in t["texto"] for t in trechos)


def test_texto_comum_nao_vira_artigos():
    assert material_leis.dividirPorArtigo(["Apostila de crase.\nArt. 1 citado de passagem."]) is None


def test_extrai_referencias_de_artigos_e_lei():
    referencia = material_leis.extrairReferencias("Sobre os arts. 40 e 41 da Lei 8.112/1990, assinale")
    assert referencia.artigos == ["40", "41"]
    assert referencia.lei == "8112"

    referencia = material_leis.extrairReferencias("Segundo o caput do art. 5º da Constituição Federal")
    assert referencia.artigos == ["5"]
    assert referencia.lei == "constituicao"

    assert material_leis.extrairReferencias("me explica crase").artigos == []


def test_combina_lei_com_nome_do_arquivo():
    assert material_leis.arquivoDaLei("lei_8112_1990.pdf", "8112")
    assert material_leis.arquivoDaLei("constituicao.pdf", "constituicao")
    assert not material_leis.arquivoDaLei("lei_9784_1999.pdf", "8112")
    assert material_leis.arquivoDaLei("qualquer.pdf", None)


def test_busca_traz_artigo_citado_primeiro(tmp_path, monkeypatch):
    from pypdf import PdfWriter

    monkeypatch.setattr(material, "PASTA_CHROMA", tmp_path / "chroma")
    monkeypatch.setattr(material.config, "criarEmbeddings", lambda: DeterministicFakeEmbedding(size=16))
    monkeypatch.setattr(material, "lerPaginasPdf", lambda caminho: paginasLei())
    caminho = tmp_path / "lei_9999_2000.pdf"
    PdfWriter().write(caminho)

    total = material.indexarPdf("ana", caminho)
    trechos = material.buscarTrechos("ana", "o que diz o art. 12-A da Lei 9.999?", k=3)

    assert total > 10
    assert trechos[0]["texto"].startswith("Art. 12-A")
    assert trechos[0]["pagina"] == 3
    assert material.buscarTrechos("bia", "art. 12-A", k=3) == []
