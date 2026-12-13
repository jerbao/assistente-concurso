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


# ---------- nomes de arquivo com espaço ----------

AULA = "Aula 09 - Encoder-Decoder e Transformers.pdf"


def test_citacao_de_arquivo_com_espaco_no_nome_e_mantida():
    texto = f"Os tópicos estão no sumário ({AULA}, p. 1) e a atenção em [{AULA}, p. 7]."
    trechos = [{"arquivo": AULA, "pagina": 1, "texto": "x"}, {"arquivo": AULA, "pagina": 7, "texto": "y"}]

    assert saida.verificarSaida(texto, trechos) == texto


def test_citacao_de_arquivo_com_espaco_e_pagina_errada_sai_inteira():
    texto = f"Veja {AULA}, p. 99 para detalhes."
    trechos = [{"arquivo": AULA, "pagina": 1, "texto": "x"}]

    resultado = saida.verificarSaida(texto, trechos)

    assert "Aula 09" not in resultado and "Transformers.pdf" not in resultado
    assert saida.AVISO_CITACAO in resultado


def test_nul_no_texto_nao_quebra_nem_duplica_citacao():
    trechos = [{"arquivo": AULA, "pagina": 1, "texto": "x"}]
    texto = f"Veja ({AULA}, p. 1). Lixo \x00999\x00 e \x000\x00 no meio."

    resultado = saida.verificarSaida(texto, trechos)

    assert resultado.count(f"{AULA}, p. 1") == 1
    assert "\x00" not in resultado
