import pytest

from assistente.conhecimento.edital import manual


def test_cada_linha_vira_disciplina_com_topicos():
    texto = """
    Língua Portuguesa (10): Interpretação de textos; Crase
    Direito Constitucional: Princípios fundamentais; Direitos e garantias

    Raciocínio Lógico
    """

    disciplinas = manual.lerDisciplinas(texto)

    assert [d.nome for d in disciplinas] == ["Língua Portuguesa", "Direito Constitucional", "Raciocínio Lógico"]
    assert disciplinas[0].questoes == 10
    assert disciplinas[0].topicos == ["Interpretação de textos", "Crase"]
    assert disciplinas[1].questoes is None
    assert disciplinas[2].topicos == []


def test_texto_vazio_falha():
    with pytest.raises(ValueError):
        manual.lerDisciplinas("  \n ")


def test_limite_de_linhas():
    texto = "\n".join(f"Disciplina {i}" for i in range(manual.MAX_DISCIPLINAS + 1))

    with pytest.raises(ValueError):
        manual.lerDisciplinas(texto)


def test_questoes_fora_do_limite_tem_mensagem_clara():
    with pytest.raises(ValueError, match="questões"):
        manual.lerDisciplinas("Português (999): Crase")


def test_disciplinas_repetidas_sao_juntadas():
    disciplinas = manual.lerDisciplinas("Português: Crase\nportuguês (10): Regência")

    assert len(disciplinas) == 1
    assert disciplinas[0].topicos == ["Crase", "Regência"]
    assert disciplinas[0].questoes == 10
