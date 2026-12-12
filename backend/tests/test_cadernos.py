"""Cadernos de questões: persistência, correção no servidor, isolamento por usuário e rotas."""

from datetime import date

import pytest
from fastapi.testclient import TestClient

from assistente.api import main as api
from assistente.api import rotas_cadernos
from assistente.estudo import cadernos, progresso, questoes

ANA = {"X-Usuario": "ana"}
BIA = {"X-Usuario": "bia"}


def questao(n: int, gabarito: int = 1) -> questoes.Questao:
    return questoes.Questao(
        id=f"{n:032x}",
        enunciado=f"Enunciado {n}",
        alternativas=["a", "b", "c"],
        gabarito=gabarito,
        dica="dica",
        resolucao="resolução",
        fontes=[questoes.Fonte(arquivo="dl.pdf", pagina=n)],
    )


CONFIG = cadernos.ConfiguracaoCaderno(assunto="Transformers", materiais=["dl.pdf"], usarEdital=False)


@pytest.fixture(autouse=True)
def bancos(tmp_path, monkeypatch):
    monkeypatch.setattr(cadernos, "ARQUIVO_BANCO", tmp_path / "estudo.db")
    monkeypatch.setattr(progresso, "ARQUIVO_BANCO", tmp_path / "estudo.db")


def test_cria_lista_e_abre_com_resumo():
    criado = cadernos.criarCaderno("ana", CONFIG, [questao(1), questao(2)], banca=None)

    assert criado.nome == "Transformers"
    assert [q.id for q in criado.questoes] == [f"{1:032x}", f"{2:032x}"]
    resumo = cadernos.listarCadernos("ana")[0]
    assert (resumo.total, resumo.respondidas, resumo.acertos) == (2, 0, 0)
    assert resumo.configuracao.materiais == ["dl.pdf"]


def test_responder_corrige_trava_e_atualiza_desempenho_do_caderno():
    caderno = cadernos.criarCaderno("ana", CONFIG, [questao(1, gabarito=2), questao(2)], banca=None)

    correcao = cadernos.responder("ana", caderno.id, f"{1:032x}", 2)

    assert correcao.acertou and correcao.gabarito == 2
    with pytest.raises(cadernos.ErroCaderno):
        cadernos.responder("ana", caderno.id, f"{1:032x}", 0)
    aberto = cadernos.carregarCaderno("ana", caderno.id)
    assert (aberto.respondidas, aberto.acertos) == (1, 1)
    assert aberto.questoes[0].resposta == 2 and aberto.questoes[0].acertou is True


def test_alternativa_inexistente_e_recusada():
    caderno = cadernos.criarCaderno("ana", CONFIG, [questao(1)], banca=None)

    with pytest.raises(cadernos.ErroCaderno):
        cadernos.responder("ana", caderno.id, f"{1:032x}", 7)


def test_adicionar_questoes_continua_a_ordem_e_atualiza_banca():
    caderno = cadernos.criarCaderno("ana", CONFIG, [questao(1)], banca=None)

    maior = cadernos.adicionarQuestoes("ana", caderno.id, [questao(2), questao(3)], banca="Cebraspe")

    assert [q.enunciado for q in maior.questoes] == ["Enunciado 1", "Enunciado 2", "Enunciado 3"]
    assert maior.banca == "Cebraspe"


def test_caderno_cheio_nao_recebe_mais(monkeypatch):
    monkeypatch.setattr(cadernos, "LIMITE_QUESTOES_CADERNO", 2)
    caderno = cadernos.criarCaderno("ana", CONFIG, [questao(1), questao(2)], banca=None)

    with pytest.raises(cadernos.ErroCaderno):
        cadernos.adicionarQuestoes("ana", caderno.id, [questao(3)], banca=None)


def test_outro_usuario_nao_ve_nem_mexe_no_caderno():
    caderno = cadernos.criarCaderno("ana", CONFIG, [questao(1)], banca=None)

    assert cadernos.listarCadernos("bia") == []
    assert cadernos.carregarCaderno("bia", caderno.id) is None
    with pytest.raises(LookupError):
        cadernos.responder("bia", caderno.id, f"{1:032x}", 1)
    with pytest.raises(LookupError):
        cadernos.adicionarQuestoes("bia", caderno.id, [questao(2)], banca=None)
    assert cadernos.apagarCaderno("bia", caderno.id) is False
    assert cadernos.renomearCaderno("bia", caderno.id, "x") is False


def test_apagar_remove_caderno_e_questoes():
    caderno = cadernos.criarCaderno("ana", CONFIG, [questao(1)], banca=None)

    assert cadernos.apagarCaderno("ana", caderno.id)
    assert cadernos.listarCadernos("ana") == []


# ---------- rotas ----------


@pytest.fixture
def cliente():
    return TestClient(api.app)


@pytest.fixture
def geracaoFalsa(monkeypatch):
    chamadas = []

    async def gerarFalso(usuarioId, configuracao, arquivos, usarEdital, modelo=None, evitar=None):
        chamadas.append(
            {"usuarioId": usuarioId, "arquivos": arquivos, "quantidade": configuracao.quantidade, "evitar": evitar}
        )
        inicio = len(evitar or []) + 1
        lote = [questao(n) for n in range(inicio, inicio + configuracao.quantidade)]
        return questoes.ProvaGerada(assunto=configuracao.assunto, banca=None, questoes=lote)

    monkeypatch.setattr(rotas_cadernos.questoes, "gerarQuestoes", gerarFalso)
    return chamadas


CORPO = {
    "assunto": "  Transformers  ",
    "quantidade": 2,
    "dificuldade": "facil",
    "tipo": "multiplaEscolha",
    "materiais": ["../dl.pdf"],
    "usarEdital": False,
}


def test_rota_cria_caderno_com_as_primeiras_questoes(cliente, geracaoFalsa):
    resposta = cliente.post("/cadernos", headers=ANA, json=CORPO)

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["nome"] == "Transformers"
    assert corpo["configuracao"]["materiais"] == ["dl.pdf"]
    assert len(corpo["questoes"]) == 2
    assert geracaoFalsa[0]["arquivos"] == ["dl.pdf"]


def test_rota_criar_com_falha_na_geracao_nao_salva_caderno(cliente, monkeypatch):
    async def falha(*args, **kwargs):
        raise questoes.ErroQuestoes("Não achei nada no material.")

    monkeypatch.setattr(rotas_cadernos.questoes, "gerarQuestoes", falha)

    resposta = cliente.post("/cadernos", headers=ANA, json=CORPO)

    assert resposta.status_code == 422
    assert resposta.json()["detail"] == "Não achei nada no material."
    assert cliente.get("/cadernos", headers=ANA).json() == []


def test_rota_gerar_mais_usa_a_configuracao_salva_e_evita_repetir(cliente, geracaoFalsa):
    caderno = cliente.post("/cadernos", headers=ANA, json=CORPO).json()

    resposta = cliente.post(f"/cadernos/{caderno['id']}/questoes", headers=ANA, json={"quantidade": 3})

    assert resposta.status_code == 200
    assert len(resposta.json()["questoes"]) == 5
    assert geracaoFalsa[1]["evitar"] == ["Enunciado 1", "Enunciado 2"]
    assert geracaoFalsa[1]["arquivos"] == ["dl.pdf"]


def test_rota_responder_registra_no_desempenho_uma_vez(cliente, geracaoFalsa):
    caderno = cliente.post("/cadernos", headers=ANA, json=CORPO).json()
    questaoId = caderno["questoes"][0]["id"]
    url = f"/cadernos/{caderno['id']}/questoes/{questaoId}/resposta"

    primeira = cliente.post(url, headers=ANA, json={"alternativa": 0})
    segunda = cliente.post(url, headers=ANA, json={"alternativa": 1})

    assert primeira.status_code == 200
    assert primeira.json() == {"questaoId": questaoId, "resposta": 0, "gabarito": 1, "acertou": False}
    assert segunda.status_code == 409
    assert progresso.desempenhoPorTopico("ana") == [{"topico": "Transformers", "acertos": 0, "total": 1, "taxa": 0.0}]
    assert progresso.revisoesPendentes("ana", date(2100, 1, 1))


def test_rota_isola_usuarios(cliente, geracaoFalsa):
    caderno = cliente.post("/cadernos", headers=ANA, json=CORPO).json()

    assert cliente.get(f"/cadernos/{caderno['id']}", headers=BIA).status_code == 404
    assert cliente.post(f"/cadernos/{caderno['id']}/questoes", headers=BIA, json={"quantidade": 1}).status_code == 404
    assert cliente.delete(f"/cadernos/{caderno['id']}", headers=BIA).status_code == 404
    assert len(geracaoFalsa) == 1


def test_rota_recusa_id_fora_do_formato(cliente):
    assert cliente.get("/cadernos/..%2F..%2Fetc", headers=ANA).status_code in (404, 422)
    assert cliente.get("/cadernos/xyz", headers=ANA).status_code == 422


def test_rota_renomeia_e_apaga(cliente, geracaoFalsa):
    caderno = cliente.post("/cadernos", headers=ANA, json=CORPO).json()

    renomeado = cliente.patch(f"/cadernos/{caderno['id']}", headers=ANA, json={"nome": "Revisão P2"})
    apagado = cliente.delete(f"/cadernos/{caderno['id']}", headers=ANA)

    assert renomeado.json()["nome"] == "Revisão P2"
    assert apagado.status_code == 204
    assert cliente.get(f"/cadernos/{caderno['id']}", headers=ANA).status_code == 404


def test_rota_gerar_mais_em_caderno_cheio_nao_chama_o_modelo(cliente, geracaoFalsa, monkeypatch):
    monkeypatch.setattr(cadernos, "LIMITE_QUESTOES_CADERNO", 2)
    caderno = cliente.post("/cadernos", headers=ANA, json=CORPO).json()

    resposta = cliente.post(f"/cadernos/{caderno['id']}/questoes", headers=ANA, json={"quantidade": 1})

    assert resposta.status_code == 422
    assert len(geracaoFalsa) == 1


def test_rota_responder_devolve_correcao_mesmo_se_o_desempenho_falhar(cliente, geracaoFalsa, monkeypatch):
    caderno = cliente.post("/cadernos", headers=ANA, json=CORPO).json()
    questaoId = caderno["questoes"][0]["id"]

    def falha(*args, **kwargs):
        raise RuntimeError("banco ocupado")

    monkeypatch.setattr(rotas_cadernos.progresso, "registrarResposta", falha)

    resposta = cliente.post(
        f"/cadernos/{caderno['id']}/questoes/{questaoId}/resposta", headers=ANA, json={"alternativa": 1}
    )

    assert resposta.status_code == 200
    assert resposta.json()["acertou"] is True
