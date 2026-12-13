"""Sorteio do gabarito, resolução com letras finais e vícios de prova."""

import random
from collections import Counter

from assistente.estudo import qualidade_questoes as qualidade
from assistente.estudo import questoes

FONTES = {("dl.pdf", 77)}


def bruta(**extras) -> questoes.QuestaoBruta:
    dados = {
        "enunciado": "A convolução transposta",
        "alternativas": [
            "reduz a resolução",
            "tem pesos treináveis",
            "não tem parâmetros",
            "é uma operação fixa",
            "é um pooling",
        ],
        "gabarito": 1,
        "dica": "Pense nos pesos.",
        "explicacao": "Ela aprende a ampliar os mapas.",
        "comentarios": ["amplia, não reduz", "aprende os pesos", "tem parâmetros", "é aprendida", "não é pooling"],
        "fontes": [{"arquivo": "dl.pdf", "pagina": 77}],
    }
    dados.update(extras)
    return questoes.QuestaoBruta(**dados)


def test_posicoes_equilibradas_usam_todas_as_letras():
    posicoes = qualidade.posicoesEquilibradas(20, 5, random.Random(1))
    assert Counter(posicoes) == {0: 4, 1: 4, 2: 4, 3: 4, 4: 4}
    assert len(qualidade.posicoesEquilibradas(7, 5, random.Random(1))) == 7


def test_embaralhar_leva_a_certa_e_o_comentario_juntos():
    q = questoes.normalizar(bruta(), "multiplaEscolha", FONTES, alvo=4, sorteio=random.Random(3))

    assert q is not None
    assert q.gabarito == 4
    assert q.alternativas[4] == "tem pesos treináveis"
    assert sorted(q.alternativas) == sorted(bruta().alternativas)
    assert "E) Correta. Aprende os pesos" in q.resolucao
    assert q.resolucao.startswith("Ela aprende a ampliar os mapas.")
    linhaDoPooling = next(linha for linha in q.resolucao.splitlines() if "Não é pooling" in linha)
    assert linhaDoPooling.startswith(f"{'ABCDE'[q.alternativas.index('é um pooling')]}) Errada.")


def test_nao_embaralha_quando_algum_texto_cita_letra_ou_outra_alternativa():
    citaLetra = bruta(dica="Compare com a alternativa C.")
    q = questoes.normalizar(citaLetra, "multiplaEscolha", FONTES, alvo=4, sorteio=random.Random(3))
    assert q is not None and q.gabarito == 1

    todas = bruta(alternativas=["a", "b", "c", "d", "Todas as anteriores"])
    q = questoes.normalizar(todas, "multiplaEscolha", FONTES, alvo=0, sorteio=random.Random(3))
    assert q is not None and q.gabarito == 1


def test_sem_comentarios_mantem_ordem_e_resolucao_do_modelo():
    q = questoes.normalizar(
        bruta(comentarios=[], resolucao="A B está certa."), "multiplaEscolha", FONTES, alvo=4, sorteio=random.Random(3)
    )
    assert q is not None and q.gabarito == 1 and q.resolucao == "A B está certa."


def test_comentario_de_alternativa_vazia_some_junto():
    q = questoes.normalizar(
        bruta(alternativas=["", "certa", "errada"], comentarios=["x", "porque sim", "porque não"], gabarito=1),
        "multiplaEscolha",
        FONTES,
    )
    assert q is not None
    assert q.alternativas == ["certa", "errada"]
    assert q.resolucao.splitlines()[1:] == ["A) Correta. Porque sim", "B) Errada. Porque não"]


def test_alternativas_repetidas_descartam_a_questao():
    assert (
        questoes.normalizar(bruta(alternativas=["Sim.", "sim", "não", "talvez", "nunca"]), "multiplaEscolha", FONTES)
        is None
    )


def test_certo_errado_nao_embaralha():
    q = questoes.normalizar(
        bruta(alternativas=["Errado", "Certo"], gabarito=1, comentarios=["", ""]), "certoErrado", FONTES, alvo=1
    )
    assert q is not None and q.alternativas == ["Certo", "Errado"] and q.gabarito == 0


def test_certa_mais_longa_e_vicios_do_enunciado():
    assert qualidade.certaMaisLonga(["curta", "uma alternativa bem mais longa que as outras todas", "curta"], 1)
    assert not qualidade.certaMaisLonga(["parecida um", "parecida dois", "parecida três"], 1)
    assert qualidade.problemas("Segundo o material, qual é...", ["a", "b"], 0, True) == ["dependeDoMaterial"]
    assert qualidade.problemas("Conforme o relato do profissional, ...", ["a", "b"], 0, True) == ["dependeDoMaterial"]
    assert qualidade.problemas("No conteúdo programático, o item 5 cita...", ["a", "b"], 0, True) == ["sobreOPrograma"]
    assert qualidade.problemas("O PCA serve para", ["reduzir dimensões", "agrupar dados"], 0, True) == []


def test_priorizar_manda_questao_com_vicio_para_o_fim():
    boa = questoes.normalizar(bruta(), "multiplaEscolha", FONTES)
    viciada = questoes.normalizar(bruta(enunciado="Segundo o texto, a convolução"), "multiplaEscolha", FONTES)
    assert questoes.priorizar([viciada, boa], "multiplaEscolha") == [boa, viciada]


def test_prompt_traz_as_regras_novas():
    prompt = questoes.PROMPT
    assert "NÃO pode ser a mais longa" in prompt
    assert "nunca cite letras" in prompt
    assert "segundo o material" in prompt
    assert "conteúdo programático" in prompt


def test_subtopicos_viram_consultas_com_o_titulo():
    assunto = "Aprendizado não supervisionado: PCA. K-Means. Regras de associação.\nCrase"
    assert questoes.consultasDoAssunto(assunto) == [
        "Aprendizado não supervisionado: PCA",
        "Aprendizado não supervisionado: K-Means",
        "Aprendizado não supervisionado: Regras de associação",
        "Crase",
    ]
    assert questoes.subtopicos("Lei 8.112/90. Art. 5") == ["Lei 8.112/90", "Art. 5"]
    assert questoes.subtopicos("Atos: requisitos; vícios") == ["Atos: requisitos", "Atos: vícios"]


def test_consultas_demais_se_juntam_sem_passar_do_teto():
    assunto = "\n".join(f"Tópico {n}" for n in range(60))
    consultas = questoes.consultasDoAssunto(assunto)
    assert len(consultas) <= questoes.MAX_CONSULTAS
    assert "Tópico 0; Tópico 1; Tópico 2" in consultas[0] or consultas[0].startswith("Tópico 0; Tópico 1")


def test_resolucao_nao_repete_correta_ou_incorreta():
    ordem = qualidade.Ordem(["x", "y"], 0, ["Correta: porque sim.", "Incorreta — porque não."])
    assert qualidade.montarResolucao("", ordem) == "A) Correta. Porque sim.\nB) Errada. Porque não."
