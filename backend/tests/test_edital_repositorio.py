from datetime import date

from assistente.conhecimento.edital import repositorio
from assistente.conhecimento.edital.modelos import Disciplina, Edital


def editalFalso(cargo="Analista"):
    return Edital(
        banca="FGV",
        cargo=cargo,
        dataProva=date(2027, 1, 24),
        disciplinas=[Disciplina(nome="Português", topicos=["Crase"], questoes=10)],
    )


def test_sem_edital_retorna_none(bancoTemporario):
    assert repositorio.carregarEdital("ana") is None


def test_salva_e_carrega_por_usuario(bancoTemporario):
    repositorio.salvarEdital("ana", editalFalso("Analista"))
    repositorio.salvarEdital("bia", editalFalso("Técnico"))

    assert repositorio.carregarEdital("ana").cargo == "Analista"
    assert repositorio.carregarEdital("bia").cargo == "Técnico"


def test_salvar_de_novo_substitui(bancoTemporario):
    repositorio.salvarEdital("ana", editalFalso("Analista"))
    repositorio.salvarEdital("ana", editalFalso("Técnico"))

    assert repositorio.carregarEdital("ana").cargo == "Técnico"


def test_apagar_edital(bancoTemporario):
    repositorio.salvarEdital("ana", editalFalso())

    assert repositorio.apagarEdital("ana") is True
    assert repositorio.carregarEdital("ana") is None
    assert repositorio.apagarEdital("ana") is False


def test_rascunho_guarda_paginas_por_usuario(bancoTemporario):
    repositorio.salvarRascunho("ana", ["p1", "p2"])

    assert repositorio.carregarRascunho("ana") == ["p1", "p2"]
    assert repositorio.carregarRascunho("bia") is None


def test_salvar_edital_apaga_rascunho(bancoTemporario):
    repositorio.salvarRascunho("ana", ["p1"])
    repositorio.salvarEdital("ana", editalFalso())

    assert repositorio.carregarRascunho("ana") is None
