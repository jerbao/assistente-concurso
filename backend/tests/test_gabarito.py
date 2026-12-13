"""Questões do chat com gabarito oculto: registro sem gabarito, correção em código, isolamento por usuário."""

from datetime import date

import pytest

from assistente.estudo import gabarito, progresso
from assistente.ferramentas.grupos import gabarito as ferramentas

DIA = date(2026, 1, 10)


@pytest.fixture(autouse=True)
def bancos(tmp_path, monkeypatch):
    monkeypatch.setattr(gabarito, "ARQUIVO_BANCO", tmp_path / "estudo.db")
    monkeypatch.setattr(progresso, "ARQUIVO_BANCO", tmp_path / "estudo.db")


def registrar(usuario: str = "ana", certa: int = 1, alternativas: list[str] | None = None):
    return gabarito.registrarQuestao(
        usuario, "listas", "Enunciado", alternativas or ["a", "b", "c"], certa, "Porque b.", "dl.pdf p. 3"
    )


def test_registrar_devolve_enunciado_e_alternativas_sem_gabarito():
    dados = registrar().model_dump()

    assert set(dados) == {"questaoId", "enunciado", "alternativas"}
    assert dados["enunciado"] == "Enunciado" and dados["alternativas"] == ["a", "b", "c"]


def test_acerto_devolve_gabarito_explicacao_fonte_e_registra_no_progresso():
    questao = registrar(certa=1)

    correcao = gabarito.corrigirResposta("ana", questao.questaoId, 1, DIA)

    assert correcao.acertou is True and correcao.gabarito == 1
    assert (correcao.explicacao, correcao.fonte) == ("Porque b.", "dl.pdf p. 3")
    assert progresso.desempenhoPorTopico("ana") == [{"topico": "listas", "acertos": 1, "total": 1, "taxa": 1.0}]
    assert progresso.revisoesPendentes("ana", date(2026, 3, 1)) == []


def test_erro_registra_no_progresso_e_agenda_revisoes():
    questao = registrar(certa=1)

    correcao = gabarito.corrigirResposta("ana", questao.questaoId, 0, DIA)

    assert correcao.acertou is False and correcao.gabarito == 1 and correcao.resposta == 0
    assert progresso.desempenhoPorTopico("ana") == [{"topico": "listas", "acertos": 0, "total": 1, "taxa": 0.0}]
    assert [r["topico"] for r in progresso.revisoesPendentes("ana", date(2026, 3, 1))] == ["listas"] * 4


def test_outro_usuario_nao_corrige_e_nada_e_registrado():
    questao = registrar("ana")

    with pytest.raises(gabarito.ErroGabarito):
        gabarito.corrigirResposta("bia", questao.questaoId, 1, DIA)

    assert progresso.desempenhoPorTopico("bia") == []
    assert gabarito.corrigirResposta("ana", questao.questaoId, 1, DIA).acertou is True


def test_segunda_correcao_e_recusada_e_nao_conta_duas_vezes():
    questao = registrar()
    gabarito.corrigirResposta("ana", questao.questaoId, 0, DIA)

    with pytest.raises(gabarito.ErroGabarito):
        gabarito.corrigirResposta("ana", questao.questaoId, 1, DIA)

    assert progresso.desempenhoPorTopico("ana")[0]["total"] == 1


@pytest.mark.parametrize("alternativa", [3, -1])
def test_alternativa_fora_da_lista_e_recusada_sem_gastar_a_questao(alternativa):
    questao = registrar()

    with pytest.raises(gabarito.ErroGabarito):
        gabarito.corrigirResposta("ana", questao.questaoId, alternativa, DIA)

    assert progresso.desempenhoPorTopico("ana") == []
    assert gabarito.corrigirResposta("ana", questao.questaoId, 2, DIA).resposta == 2


def test_falha_no_progresso_sobe_e_a_questao_pode_ser_corrigida_de_novo(monkeypatch):
    questao = registrar(certa=1)
    registrarOriginal = progresso.registrarResposta

    def falha(*args, **kwargs):
        raise RuntimeError("banco indisponível")

    monkeypatch.setattr(progresso, "registrarResposta", falha)
    with pytest.raises(RuntimeError, match="banco indisponível"):
        gabarito.corrigirResposta("ana", questao.questaoId, 0, DIA)
    assert progresso.desempenhoPorTopico("ana") == []

    monkeypatch.setattr(progresso, "registrarResposta", registrarOriginal)
    correcao = gabarito.corrigirResposta("ana", questao.questaoId, 1, DIA)

    assert correcao.acertou is True and correcao.resposta == 1
    assert progresso.desempenhoPorTopico("ana") == [{"topico": "listas", "acertos": 1, "total": 1, "taxa": 1.0}]


def test_questao_inexistente_e_recusada():
    with pytest.raises(gabarito.ErroGabarito):
        gabarito.corrigirResposta("ana", "0" * 32, 0, DIA)


@pytest.mark.parametrize("certa", [3, -1])
def test_registrar_com_gabarito_fora_do_range_e_recusado(certa):
    with pytest.raises(gabarito.ErroGabarito):
        registrar(certa=certa)


def test_registrar_recusa_alternativas_insuficientes_ou_vazias():
    with pytest.raises(gabarito.ErroGabarito):
        registrar(certa=0, alternativas=["a"])
    with pytest.raises(gabarito.ErroGabarito):
        registrar(certa=0, alternativas=["a", "  "])


def test_ferramentas_mcp_devolvem_dict_e_texto_de_erro():
    registrada = ferramentas.registrarQuestao("ana", "listas", "Enunciado", ["a", "b"], 0, "e", "f")
    assert isinstance(registrada, dict) and "gabarito" not in registrada

    correcao = ferramentas.corrigirResposta("ana", registrada["questaoId"], 0)
    assert correcao["acertou"] is True and correcao["gabarito"] == 0

    assert isinstance(ferramentas.corrigirResposta("ana", registrada["questaoId"], 0), str)
    assert isinstance(ferramentas.registrarQuestao("ana", "listas", "E", ["a", "b"], 5, "e", "f"), str)
