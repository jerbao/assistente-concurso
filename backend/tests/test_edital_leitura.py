import pytest

from assistente.conhecimento.edital import leitura
from tests.conftest import CAMINHO_EDITAL_EXEMPLO


def test_localiza_conteudo_programatico_entre_anexos():
    paginas = [
        "1. DAS DISPOSIÇÕES PRELIMINARES",
        "10.1 As provas serão realizadas no dia 24 de janeiro de 2027",
        "ANEXO I – CONTEÚDO PROGRAMÁTICO\nLÍNGUA PORTUGUESA 1. Compreensão",
        "Direito Constitucional - 1. Princípios fundamentais",
        "ANEXO II – REQUISITOS E ATRIBUIÇÕES DOS CARGOS",
    ]

    trecho = leitura.localizarConteudoProgramatico(paginas)

    assert "LÍNGUA PORTUGUESA" in trecho
    assert "Direito Constitucional" in trecho
    assert "REQUISITOS" not in trecho
    assert "DISPOSIÇÕES PRELIMINARES" not in trecho


def test_ignora_mencao_ao_anexo_no_corpo_do_edital():
    paginas = [
        "10.8.2 As questões serão elaboradas com base nos conteúdos programáticos constantes do Anexo I deste Edital.",
        "ANEXO I – CONTEÚDO PROGRAMÁTICO\nRACIOCÍNIO LÓGICO",
    ]

    trecho = leitura.localizarConteudoProgramatico(paginas)

    assert trecho.startswith("[página 2]")
    assert "10.8.2" not in trecho


def test_sem_anexo_usa_o_texto_todo():
    paginas = ["Disciplinas: Português", "Matemática"]

    trecho = leitura.localizarConteudoProgramatico(paginas)

    assert "Português" in trecho and "Matemática" in trecho


def test_paginas_gerais_trazem_inicio_data_e_quadro_de_questoes():
    paginas = [
        "EDITAL Nº 01/2026",
        "3. DOS CARGOS",
        "4. DAS INSCRIÇÕES",
        "5. DA ISENÇÃO",
        "10.1 As provas serão realizadas no dia 24 de janeiro de 2027",
        "6. DAS COTAS",
        "DISCIPLINAS QUESTÕES\nLíngua Portuguesa 10",
        "ANEXO I – CONTEÚDO PROGRAMÁTICO",
    ]

    trecho = leitura.selecionarPaginasGerais(paginas)

    assert "EDITAL Nº 01/2026" in trecho
    assert "24 de janeiro de 2027" in trecho
    assert "Língua Portuguesa 10" in trecho
    assert "DAS COTAS" not in trecho
    assert "CONTEÚDO PROGRAMÁTICO" not in trecho


def test_corta_texto_muito_longo():
    paginas = ["ANEXO I – CONTEÚDO PROGRAMÁTICO\n" + "x" * (leitura.LIMITE_CARACTERES + 500)]

    trecho = leitura.localizarConteudoProgramatico(paginas)

    assert len(trecho) <= leitura.LIMITE_CARACTERES


@pytest.mark.skipif(not CAMINHO_EDITAL_EXEMPLO.exists(), reason="edital de exemplo ausente")
def test_edital_tjpb_real():
    paginas = leitura.lerPaginas(CAMINHO_EDITAL_EXEMPLO)

    gerais = leitura.selecionarPaginasGerais(paginas)
    conteudo = leitura.localizarConteudoProgramatico(paginas)

    assert len(paginas) == 55
    assert "24 de janeiro de 2027" in gerais
    assert "Língua Portuguesa 10" in gerais
    assert "Direito Constitucional" in conteudo
    assert "ANEXO II" not in conteudo
    assert "REQUISITOS E ATRIBUIÇÕES" not in conteudo


def test_ignora_sumario_que_lista_os_anexos():
    paginas = [
        "SUMÁRIO\nANEXO I – CONTEÚDO PROGRAMÁTICO\nANEXO II – REQUISITOS\nANEXO III – MODELO",
        "10.1 As provas serão realizadas no dia 24 de janeiro de 2027",
        "ANEXO I – CONTEÚDO PROGRAMÁTICO\nDireito Constitucional",
        "ANEXO II – REQUISITOS",
    ]

    conteudo = leitura.localizarConteudoProgramatico(paginas)
    gerais = leitura.selecionarPaginasGerais(paginas)

    assert "Direito Constitucional" in conteudo
    assert "24 de janeiro" in gerais


def test_paginas_gerais_incluem_anexos_depois_do_conteudo():
    paginas = [
        "EDITAL",
        "a",
        "b",
        "c",
        "ANEXO I – CONTEÚDO PROGRAMÁTICO\nPortuguês",
        "ANEXO II – QUADRO DE VAGAS E QUESTÕES\nAnalista 10 vagas",
    ]

    gerais = leitura.selecionarPaginasGerais(paginas)

    assert "QUADRO DE VAGAS" in gerais
    assert "Português" not in gerais


def test_aceita_variacoes_do_titulo_do_anexo():
    paginas = ["corpo do edital", "ANEXO II - DOS CONTEÚDOS PROGRAMÁTICOS\nMatemática", "ANEXO III – MODELO"]

    conteudo = leitura.localizarConteudoProgramatico(paginas)

    assert conteudo.startswith("[página 2]")
    assert "MODELO" not in conteudo


def test_pdf_invalido_vira_erro_de_extracao(tmp_path):
    caminho = tmp_path / "ruim.pdf"
    caminho.write_bytes(b"%PDF-1.4 lixo")

    with pytest.raises(leitura.ErroExtracao):
        leitura.lerPaginas(caminho)


def test_paginas_gerais_trazem_data_da_prova_objetiva_no_singular():
    paginas = [
        "EDITAL Nº 01/2026",
        "3. DOS CARGOS",
        "4. DAS INSCRIÇÕES",
        "5. DA ISENÇÃO",
        "9.1 A Prova Objetiva de múltipla escolha, para todos os cargos/perfis, será realizada no dia "
        "11 de outubro de 2026, das 13h às 17h.",
        "6. DAS COTAS",
        "ANEXO I – CONTEÚDO PROGRAMÁTICO",
    ]

    trecho = leitura.selecionarPaginasGerais(paginas)

    assert "11 de outubro de 2026" in trecho
    assert "DAS COTAS" not in trecho


def test_objetos_de_avaliacao_no_corpo_e_cronograma_apos_limite(monkeypatch):
    paginas = [
        "Edital",
        "Cargos",
        "Inscrições",
        "Recurso de questões " * 100,
        "PROVA/TIPO NÚMERO DE QUESTÕES 100",
        "17 DOS OBJETOS DE AVALIAÇÃO (HABILIDADES E CONHECIMENTOS)\nDIREITO CIVIL: contratos",
        "Direito Eleitoral: eleições",
        "ANEXO I\nAplicação da prova objetiva (P1) 30/4/2023",
    ]
    monkeypatch.setattr(leitura, "LIMITE_GERAIS", 250)
    conteudo = leitura.localizarConteudoProgramatico(paginas)
    assert "DIREITO CIVIL" in conteudo and "Direito Eleitoral" in conteudo
    assert "ANEXO I" not in conteudo
    gerais = leitura.selecionarPaginasGerais(paginas)
    assert "NÚMERO DE QUESTÕES 100" in gerais and "30/4/2023" in gerais
