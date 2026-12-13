"""Verificação de saída: citação válida fica, inventada sai, em qualquer formatação markdown."""

from assistente.seguranca import saida

TRECHOS = [
    {"arquivo": "constituicao.pdf", "pagina": 25, "texto": "..."},
    {"arquivo": "lei_9784_1999.pdf", "pagina": 1, "texto": "..."},
]


def test_citacao_em_negrito_valida_e_mantida():
    texto = "Gabarito: Certo (**constituicao.pdf, p. 25**)."
    assert saida.verificarSaida(texto, TRECHOS) == texto


def test_citacao_em_italico_e_com_sublinhado_no_nome_e_mantida():
    texto = "Base: *lei_9784_1999.pdf, p. 1* e __constituicao.pdf, p. 25__."
    assert saida.verificarSaida(texto, TRECHOS) == texto


def test_citacao_em_negrito_inventada_e_removida():
    resultado = saida.verificarSaida("Fonte: **constituicao.pdf, p. 99**.", TRECHOS)
    assert "p. 99" not in resultado
    assert "foram removidas" in resultado
