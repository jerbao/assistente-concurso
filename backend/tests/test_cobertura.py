"""Tópico que o material não cobre fica fora da prova, em vez de virar questão de outro assunto."""

import asyncio

import pytest
from fastapi.testclient import TestClient

from assistente.api import main as api
from assistente.conhecimento import material
from assistente.estudo import questoes
from tests.conftest import ModeloFalso

CABECALHO = {"X-Usuario": "ana"}
PERTO = material.DISTANCIA_MAXIMA_RELEVANTE - 0.3
LONGE = material.DISTANCIA_MAXIMA_RELEVANTE + 0.2


class ColecaoComDistancia:
    """Devolve, para cada consulta, um trecho perto e um longe."""

    def __init__(self):
        self.consultas = 0
        self.filtros = []

    def get(self, where, limit=None, include=None):
        return {"ids": ["x"], "documents": [], "metadatas": []}

    def query(self, query_embeddings, n_results, where, include):
        self.consultas += 1
        self.filtros.append(where)
        n = len(query_embeddings)
        return {
            "documents": [["perto", "longe"] for _ in range(n)],
            "metadatas": [[{"arquivo": "a.pdf", "pagina": 1}, {"arquivo": "b.pdf", "pagina": 2}] for _ in range(n)],
            "distances": [[PERTO, LONGE] for _ in range(n)],
        }


class EmbeddingsContados:
    def __init__(self):
        self.lotes = []

    def embed_documents(self, textos):
        self.lotes.append(list(textos))
        return [[0.0] for _ in textos]


def test_busca_em_lote_descarta_trecho_distante_e_faz_uma_consulta_so(monkeypatch):
    colecao, embeddings = ColecaoComDistancia(), EmbeddingsContados()
    monkeypatch.setattr(material, "obterColecao", lambda: colecao)
    monkeypatch.setattr(material.config, "criarEmbeddings", lambda: embeddings)

    listas = material.buscarVarios("ana", ["crase", "regência"], 2, arquivos=["a.pdf", "b.pdf"])

    assert [[t["texto"] for t in lista] for lista in listas] == [["perto"], ["perto"]]
    assert colecao.consultas == 1
    assert embeddings.lotes == [["crase", "regência"]]
    assert colecao.filtros[-1] == {"$and": [{"usuarioId": "ana"}, {"arquivo": {"$in": ["a.pdf", "b.pdf"]}}]}


def test_busca_em_lote_sem_arquivo_escolhido_nao_consulta(monkeypatch):
    monkeypatch.setattr(material, "obterColecao", lambda: pytest.fail("não devia abrir o índice"))
    assert material.buscarVarios("ana", ["crase"], 2, arquivos=[]) == [[]]


def buscaSoDe(*cobertos):
    """Busca falsa: só consultas que citam um dos tópicos cobertos acham trecho."""

    def buscarVarios(usuarioId, consultas, k, arquivos=None, distanciaMaxima=None):
        return [
            [{"arquivo": "ml.html", "pagina": 1, "texto": f"sobre {consulta}"}]
            if any(topico in consulta for topico in cobertos)
            else []
            for consulta in consultas
        ]

    return buscarVarios


def test_topico_sem_material_fica_fora_do_pedido_ao_modelo(monkeypatch):
    monkeypatch.setattr(questoes.material, "buscarVarios", buscaSoDe("Regressão"))
    monkeypatch.setattr(questoes.repositorio, "carregarEdital", lambda usuarioId: None)
    bruta = questoes.QuestaoBruta(
        enunciado="Qual função a regressão logística usa?",
        alternativas=["Sigmoide", "Degrau"],
        gabarito=0,
        dica="",
        fontes=[{"arquivo": "ml.html", "pagina": 1}],
        topico="Atualidades",
    )
    modelo = ModeloFalso([questoes.LoteQuestoes(questoes=[bruta])])
    pedido = questoes.ConfiguracaoQuestoes(
        assunto="Regressão logística\nAtualidades: política e economia", quantidade=1
    )

    prova = asyncio.run(questoes.gerarQuestoes("ana", pedido, None, False, modelo=modelo))

    _, mensagens = modelo.chamadas[0]
    assert "Atualidades" not in mensagens[1].content
    assert "Regressão logística" in mensagens[1].content
    # O modelo tentou marcar um tópico que ficou de fora: vale o único tópico coberto.
    assert prova.questoes[0].topico == "Regressão logística"


def test_nenhum_topico_coberto_da_erro_de_falta_de_material_sem_chamar_o_modelo(monkeypatch):
    monkeypatch.setattr(questoes.material, "buscarVarios", buscaSoDe())
    modelo = ModeloFalso([])
    pedido = questoes.ConfiguracaoQuestoes(assunto="Atualidades", quantidade=1)

    with pytest.raises(questoes.ErroQuestoes, match="Não achei nada sobre"):
        asyncio.run(questoes.gerarQuestoes("ana", pedido, None, False, modelo=modelo))
    assert modelo.chamadas == []


def test_rota_de_cobertura_separa_topicos_com_e_sem_material(monkeypatch):
    chamadas = []

    def buscar(usuarioId, consultas, k, arquivos=None, distanciaMaxima=None):
        chamadas.append(arquivos)
        return buscaSoDe("Regressão")(usuarioId, consultas, k, arquivos)

    monkeypatch.setattr(questoes.material, "buscarVarios", buscar)

    resposta = TestClient(api.app).post(
        "/cadernos/cobertura",
        headers=CABECALHO,
        json={"assunto": "Regressão logística\n  Atualidades  \n", "materiais": ["pasta/ml.html"]},
    )

    assert resposta.status_code == 200
    assert resposta.json() == {"cobertos": ["Regressão logística"], "semMaterial": ["Atualidades"]}
    assert chamadas == [["ml.html"]]


def test_busca_comum_descarta_trecho_sem_relacao(monkeypatch):
    colecao = ColecaoComDistancia()
    monkeypatch.setattr(material, "obterColecao", lambda: colecao)
    monkeypatch.setattr(
        material.config, "criarEmbeddings", lambda: type("E", (), {"embed_query": lambda s, t: [0.0]})()
    )

    assert [t["texto"] for t in material.buscarTrechos("ana", "crase", 2)] == ["perto"]
    assert len(material.buscarTrechos("ana", "crase", 2, distanciaMaxima=None)) == 2


def test_ferramenta_do_chat_diz_quando_o_material_nao_trata_do_assunto(monkeypatch):
    from assistente.ferramentas.grupos import material as grupoMaterial

    monkeypatch.setattr(grupoMaterial.material, "buscarTrechos", lambda *a, **k: [])

    assert grupoMaterial.buscarNoMaterial("ana", "capital da França") == grupoMaterial.SEM_TRECHOS
