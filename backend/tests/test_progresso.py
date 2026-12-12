"""Progresso do estudo: desempenho por tópico, revisões espaçadas e isolamento por usuário."""

from datetime import date, timedelta

import pytest

from assistente.estudo import progresso

DIA = date(2026, 3, 1)


def dias(n: int) -> date:
    return DIA + timedelta(days=n)


@pytest.fixture(autouse=True)
def banco(tmp_path, monkeypatch):
    monkeypatch.setattr(progresso, "ARQUIVO_BANCO", tmp_path / "estudo.db")


def revisoes(usuario: str, ate: int) -> list[dict]:
    return progresso.revisoesPendentes(usuario, dias(ate))


def test_erro_agenda_revisoes_em_1_3_7_e_15_dias():
    progresso.registrarResposta("alice", "listas", False, DIA)

    assert revisoes("alice", 0) == []
    assert revisoes("alice", 7) == [{"topico": "listas", "dia": dias(n)} for n in (1, 3, 7)]
    assert revisoes("alice", 20) == [{"topico": "listas", "dia": dias(n)} for n in (1, 3, 7, 15)]


def test_acerto_conclui_as_revisoes_vencidas():
    progresso.registrarResposta("alice", "listas", False, DIA)

    progresso.registrarResposta("alice", "listas", True, dias(5))
    assert revisoes("alice", 20) == [{"topico": "listas", "dia": dias(n)} for n in (7, 15)]

    progresso.registrarResposta("alice", "listas", True, dias(7))
    assert revisoes("alice", 20) == [{"topico": "listas", "dia": dias(15)}]


def test_acerto_sem_erro_anterior_nao_cria_revisao():
    progresso.registrarResposta("alice", "grafos", True, DIA)

    assert revisoes("alice", 30) == []


def test_desempenho_por_topico_ordenado_com_taxa_arredondada():
    progresso.registrarResposta("alice", "listas", False, DIA)
    progresso.registrarResposta("alice", "listas", True, dias(5))
    progresso.registrarResposta("alice", "listas", True, dias(7))
    progresso.registrarResposta("alice", "grafos", True, DIA)

    assert progresso.desempenhoPorTopico("alice") == [
        {"topico": "grafos", "acertos": 1, "total": 1, "taxa": 1.0},
        {"topico": "listas", "acertos": 2, "total": 3, "taxa": 0.67},
    ]


def test_desempenho_sem_respostas_e_vazio():
    assert progresso.desempenhoPorTopico("ninguem") == []


def test_usuarios_nao_enxergam_o_progresso_um_do_outro():
    progresso.registrarResposta("alice", "listas", False, DIA)
    progresso.registrarResposta("bob", "listas", True, DIA)

    assert progresso.desempenhoPorTopico("bob") == [{"topico": "listas", "acertos": 1, "total": 1, "taxa": 1.0}]
    assert revisoes("bob", 30) == []
    assert len(revisoes("alice", 30)) == 4


def test_apagar_remove_so_os_dados_do_usuario_e_conta_as_linhas():
    progresso.registrarResposta("alice", "listas", False, DIA)  # 1 resposta + 4 revisões
    progresso.registrarResposta("bob", "listas", False, DIA)

    assert progresso.apagarProgresso("alice") == 5
    assert progresso.desempenhoPorTopico("alice") == []
    assert revisoes("alice", 30) == []
    assert progresso.apagarProgresso("alice") == 0

    assert len(revisoes("bob", 30)) == 4
    assert progresso.apagarProgresso("bob") == 5
