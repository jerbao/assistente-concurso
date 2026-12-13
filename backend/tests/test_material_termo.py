"""Assunto curto ("Transformers", "BERT") tem embedding fraco: sem trecho semântico, vale o termo escrito no texto."""

import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding

from assistente.conhecimento import material

PAGINAS = [
    "Aula 09\nO Transformer troca a recorrência por atenção.",
    "Redes recorrentes e LSTM leem a frase passo a passo.",
    "BERT é um encoder-only treinado como o Transformer, com máscara.",
]
# Distância mínima impossível: força a busca semântica a não achar nada, como no assunto de uma palavra.
NADA_SEMANTICO = 1e-9


@pytest.fixture
def aula(tmp_path, monkeypatch):
    from pypdf import PdfWriter

    monkeypatch.setattr(material, "PASTA_CHROMA", tmp_path / "chroma")
    monkeypatch.setattr(material.config, "criarEmbeddings", lambda: DeterministicFakeEmbedding(size=16))
    monkeypatch.setattr(material, "lerPaginasPdf", lambda caminho: PAGINAS)
    caminho = tmp_path / "Aula 09 - Transformers.pdf"
    PdfWriter().write(caminho)
    material.indexarPdf("ana", caminho)
    return caminho.name


def test_assunto_de_uma_palavra_acha_pelo_termo_no_texto(aula):
    [trechos] = material.buscarVarios("ana", ["Transformers"], 4, [aula], distanciaMaxima=NADA_SEMANTICO)
    assert sorted(t["pagina"] for t in trechos) == [1, 3]


def test_termo_que_nao_esta_no_material_continua_sem_trecho(aula):
    assert material.buscarVarios("ana", ["Receita de bolo"], 4, [aula], distanciaMaxima=NADA_SEMANTICO) == [[]]


def test_busca_do_chat_tambem_acha_pelo_termo(aula):
    trechos = material.buscarTrechos("ana", "BERT", k=4, arquivos=[aula], distanciaMaxima=NADA_SEMANTICO)
    assert [t["pagina"] for t in trechos] == [3]


def test_frase_longa_nao_cai_na_busca_por_termo(aula):
    consulta = "explique em detalhes como funcionam as redes transformer modernas"
    assert material.buscarTrechos("ana", consulta, k=4, arquivos=[aula], distanciaMaxima=NADA_SEMANTICO) == []


def test_termo_de_outro_usuario_nao_vaza(aula):
    assert material.buscarVarios("bia", ["Transformers"], 4, None, distanciaMaxima=NADA_SEMANTICO) == [[]]
