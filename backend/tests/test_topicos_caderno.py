"""Assuntos de cada PDF para o novo caderno: o modelo agrupa os títulos de página, uma vez por PDF."""

import asyncio

import pytest
from fastapi.testclient import TestClient

from assistente.api import main as api
from assistente.conhecimento import material
from assistente.estudo import geracao, questoes, topicos_material
from tests.conftest import ModeloFalso

CABECALHO = {"X-Usuario": "ana"}
SLIDES = [
    "Aula 08 — Redes Neurais Recorrentes",
    "VOCABULÁRIO ANTES DE COMEÇAR",
    "A RNN e o estado oculto slides 16–23",
    "ANALOGIA — O LIMITADOR DE VELOCIDADE",
    "RNN LSTM GRU",
]


@pytest.fixture(autouse=True)
def bancoDosTopicos(tmp_path, monkeypatch):
    monkeypatch.setattr(topicos_material, "ARQUIVO_BANCO", tmp_path / "estudo.db")


def titulosFalsos(monkeypatch, porArquivo: dict[str, list[str]]):
    lista = [{"arquivo": a, "pagina": i, "titulo": t} for a, ts in porArquivo.items() for i, t in enumerate(ts)]
    monkeypatch.setattr(material, "titulosDosArquivos", lambda usuarioId, arquivos, limite: lista)


def agrupamento(*assuntos: str):
    return topicos_material.Agrupamento(assuntos=list(assuntos))


def rodar(coro):
    return asyncio.run(coro)


def test_modelo_agrupa_titulos_em_assuntos_e_limpa_o_que_vem(monkeypatch):
    titulosFalsos(monkeypatch, {"aula08.pdf": SLIDES})
    modelo = ModeloFalso([agrupamento("Estado oculto da RNN", "  LSTM e   GRU ", "lstm e gru", "")])

    grupos = rodar(topicos_material.topicosPorArquivo("ana", ["aula08.pdf"], modelo=modelo))

    assert grupos == [{"arquivo": "aula08.pdf", "topicos": ["Estado oculto da RNN", "LSTM e GRU"]}]
    pedido = modelo.chamadas[0][1][1].content
    assert "<<<DADOS" in pedido and "ANALOGIA — O LIMITADOR DE VELOCIDADE" in pedido


def test_segunda_vez_usa_o_cache_e_titulos_novos_refazem(monkeypatch):
    titulosFalsos(monkeypatch, {"aula08.pdf": SLIDES})
    modelo = ModeloFalso([agrupamento("Estado oculto da RNN"), agrupamento("Transformers")])

    rodar(topicos_material.topicosPorArquivo("ana", ["aula08.pdf"], modelo=modelo))
    rodar(topicos_material.topicosPorArquivo("ana", ["aula08.pdf"], modelo=modelo))
    assert len(modelo.chamadas) == 1

    titulosFalsos(monkeypatch, {"aula08.pdf": ["Atenção", "Transformers"]})  # PDF reenviado com outro conteúdo
    grupos = rodar(topicos_material.topicosPorArquivo("ana", ["aula08.pdf"], modelo=modelo))
    assert grupos[0]["topicos"] == ["Transformers"] and len(modelo.chamadas) == 2


def test_cache_e_por_usuario(monkeypatch):
    titulosFalsos(monkeypatch, {"aula08.pdf": SLIDES})
    modelo = ModeloFalso([agrupamento("Da Ana"), agrupamento("Do Bruno")])

    rodar(topicos_material.topicosPorArquivo("ana", ["aula08.pdf"], modelo=modelo))
    grupos = rodar(topicos_material.topicosPorArquivo("bruno", ["aula08.pdf"], modelo=modelo))
    assert grupos[0]["topicos"] == ["Do Bruno"]


def test_falha_do_modelo_cai_nos_titulos_sem_guardar(monkeypatch):
    titulosFalsos(monkeypatch, {"aula08.pdf": SLIDES})
    modelo = ModeloFalso([RuntimeError("fora do ar"), agrupamento("Estado oculto da RNN")])

    grupos = rodar(topicos_material.topicosPorArquivo("ana", ["aula08.pdf"], modelo=modelo))
    assert grupos[0]["topicos"] == SLIDES

    grupos = rodar(topicos_material.topicosPorArquivo("ana", ["aula08.pdf"], modelo=modelo))
    assert grupos[0]["topicos"] == ["Estado oculto da RNN"]


def test_respeita_os_limites_do_assunto(monkeypatch):
    titulosFalsos(monkeypatch, {"x.pdf": ["t"]})
    longos = [f"Assunto {i:03d} " + "x" * 80 for i in range(60)]
    modelo = ModeloFalso([agrupamento(*longos)])

    topicos = rodar(topicos_material.topicosPorArquivo("ana", ["x.pdf"], modelo=modelo))[0]["topicos"]

    assert 0 < len(topicos) <= questoes.MAX_TOPICOS_ASSUNTO
    assert len("\n".join(topicos)) <= questoes.TAMANHO_MAXIMO_ASSUNTO


def test_pdf_sem_titulo_fica_de_fora_sem_chamar_o_modelo(monkeypatch):
    titulosFalsos(monkeypatch, {"a.pdf": SLIDES})
    modelo = ModeloFalso([agrupamento("RNN")])

    grupos = rodar(topicos_material.topicosPorArquivo("ana", ["a.pdf", "vazio.pdf"], modelo=modelo))
    assert [g["arquivo"] for g in grupos] == ["a.pdf"] and len(modelo.chamadas) == 1


def test_rota_devolve_assuntos_so_dos_materiais_pedidos(monkeypatch):
    pedidos = []

    def falso(usuarioId, arquivos, limite):
        pedidos.append((usuarioId, arquivos))
        return [{"arquivo": "ml.pdf", "pagina": 1, "titulo": "REGRESSÃO — ANALOGIA"}]

    monkeypatch.setattr(material, "titulosDosArquivos", falso)
    monkeypatch.setattr(geracao.config, "criarModelo", lambda **_: ModeloFalso([agrupamento("Regressão linear")]))

    resposta = TestClient(api.app).post("/cadernos/topicos", headers=CABECALHO, json={"materiais": ["pasta/ml.pdf"]})

    assert resposta.status_code == 200
    assert resposta.json() == [{"arquivo": "ml.pdf", "topicos": ["Regressão linear"]}]
    assert pedidos == [("ana", ["ml.pdf"])]


def test_rota_sem_material_e_falha_da_base(monkeypatch):
    cliente = TestClient(api.app)
    assert cliente.post("/cadernos/topicos", headers=CABECALHO, json={"materiais": []}).status_code == 422

    def quebra(*_):
        raise RuntimeError("chroma fora")

    monkeypatch.setattr(material, "titulosDosArquivos", quebra)
    resposta = cliente.post("/cadernos/topicos", headers=CABECALHO, json={"materiais": ["x.pdf"]})
    assert resposta.status_code == 503
