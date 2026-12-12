"""Geração de questões estruturadas a partir do material e registro da resposta."""

import asyncio

import pytest

from assistente.estudo import questoes
from tests.conftest import ModeloFalso

CABECALHO = {"X-Usuario": "ana"}

TRECHOS = [
    {"arquivo": "dl.pdf", "pagina": 77, "texto": "A convolução transposta tem pesos treináveis."},
    {"arquivo": "dl.pdf", "pagina": 87, "texto": "Encoder-only é bidirecional."},
]


def questaoBruta(**extras) -> questoes.QuestaoBruta:
    dados = {
        "enunciado": "Sobre a convolução transposta, assinale a correta.",
        "alternativas": ["Reduz a resolução.", "Não tem parâmetros.", "Tem pesos treináveis."],
        "gabarito": 2,
        "dica": "Pense nos pesos.",
        "resolucao": "Ela aprende a ampliar os mapas.",
        "fontes": [{"arquivo": "dl.pdf", "pagina": 77}],
    }
    dados.update(extras)
    return questoes.QuestaoBruta(**dados)


def pedido(**extras) -> questoes.ConfiguracaoQuestoes:
    dados = {"assunto": "convolução transposta", "quantidade": 2, "dificuldade": "medio", "tipo": "multiplaEscolha"}
    dados.update(extras)
    return questoes.ConfiguracaoQuestoes(**dados)


@pytest.fixture
def buscaFalsa(monkeypatch):
    chamadas = []

    def buscar(usuarioId, consulta, k=4, arquivos=None):
        chamadas.append({"usuarioId": usuarioId, "consulta": consulta, "k": k, "arquivos": arquivos})
        return list(TRECHOS)

    monkeypatch.setattr(questoes.material, "buscarTrechos", buscar)
    monkeypatch.setattr(questoes.repositorio, "carregarEdital", lambda usuarioId: None)
    return chamadas


def gerar(modelo, configuracao=None, arquivos=None, usarEdital=False):
    return asyncio.run(questoes.gerarQuestoes("ana", configuracao or pedido(), arquivos, usarEdital, modelo=modelo))


def test_gera_questoes_com_uma_unica_chamada_ao_modelo(buscaFalsa):
    modelo = ModeloFalso([questoes.LoteQuestoes(questoes=[questaoBruta(), questaoBruta(gabarito=0)])])

    resultado = gerar(modelo, arquivos=["dl.pdf"])

    assert len(modelo.chamadas) == 1
    assert len(buscaFalsa) == 1
    assert buscaFalsa[0]["arquivos"] == ["dl.pdf"]
    assert [q.gabarito for q in resultado.questoes] == [2, 0]
    assert resultado.questoes[0].fontes == [questoes.Fonte(arquivo="dl.pdf", pagina=77)]
    assert resultado.questoes[0].id != resultado.questoes[1].id


def test_prompt_leva_trechos_envelopados_e_configuracao(buscaFalsa):
    modelo = ModeloFalso([questoes.LoteQuestoes(questoes=[questaoBruta()])])

    gerar(modelo, pedido(quantidade=1, dificuldade="dificil"))

    _, mensagens = modelo.chamadas[0]
    texto = "\n".join(m.content for m in mensagens)
    assert "<<<MATERIAL" in texto and "[dl.pdf, p. 77]" in texto
    assert "difícil" in texto
    assert "1 questão" in texto


def test_descarta_questao_com_fonte_inventada(buscaFalsa):
    inventada = questaoBruta(fontes=[{"arquivo": "outro.pdf", "pagina": 3}])
    modelo = ModeloFalso([questoes.LoteQuestoes(questoes=[inventada, questaoBruta()])])

    resultado = gerar(modelo)

    assert len(resultado.questoes) == 1


def test_mantem_so_as_fontes_que_vieram_da_busca(buscaFalsa):
    mista = questaoBruta(fontes=[{"arquivo": "dl.pdf", "pagina": 77}, {"arquivo": "dl.pdf", "pagina": 999}])
    modelo = ModeloFalso([questoes.LoteQuestoes(questoes=[mista])])

    resultado = gerar(modelo)

    assert resultado.questoes[0].fontes == [questoes.Fonte(arquivo="dl.pdf", pagina=77)]


def test_descarta_gabarito_fora_das_alternativas(buscaFalsa):
    modelo = ModeloFalso([questoes.LoteQuestoes(questoes=[questaoBruta(gabarito=7), questaoBruta()])])

    resultado = gerar(modelo)

    assert len(resultado.questoes) == 1


def test_corta_questoes_alem_da_quantidade_pedida(buscaFalsa):
    modelo = ModeloFalso([questoes.LoteQuestoes(questoes=[questaoBruta()] * 4)])

    resultado = gerar(modelo, pedido(quantidade=2))

    assert len(resultado.questoes) == 2


def test_certo_ou_errado_segue_o_texto_escolhido_e_nao_a_posicao(buscaFalsa):
    invertida = questaoBruta(alternativas=["Errado", "Certo"], gabarito=1)
    modelo = ModeloFalso([questoes.LoteQuestoes(questoes=[invertida])])

    resultado = gerar(modelo, pedido(tipo="certoErrado", quantidade=1))

    assert resultado.questoes[0].alternativas == ["Certo", "Errado"]
    assert resultado.questoes[0].gabarito == 0


def test_certo_ou_errado_com_alternativas_estranhas_e_descartada(buscaFalsa):
    estranha = questaoBruta(alternativas=["Verdadeiro", "Falso"], gabarito=1)
    modelo = ModeloFalso(
        [questoes.LoteQuestoes(questoes=[estranha, questaoBruta(alternativas=["Certo", "Errado"], gabarito=0)])]
    )

    resultado = gerar(modelo, pedido(tipo="certoErrado"))

    assert len(resultado.questoes) == 1


def test_alternativa_vazia_antes_do_gabarito_nao_desloca_a_resposta(buscaFalsa):
    bruta = questaoBruta(alternativas=["", "Reduz a resolução.", "Tem pesos treináveis."], gabarito=2)
    modelo = ModeloFalso([questoes.LoteQuestoes(questoes=[bruta])])

    questao = gerar(modelo, pedido(quantidade=1)).questoes[0]

    assert questao.alternativas[questao.gabarito] == "Tem pesos treináveis."


def test_sem_trechos_no_material_nao_chama_o_modelo(monkeypatch):
    monkeypatch.setattr(questoes.material, "buscarTrechos", lambda *a, **k: [])
    monkeypatch.setattr(questoes.repositorio, "carregarEdital", lambda usuarioId: None)
    modelo = ModeloFalso([])

    with pytest.raises(questoes.ErroQuestoes, match="material"):
        gerar(modelo)
    assert modelo.chamadas == []


def test_falha_na_busca_vira_erro_amigavel_sem_chamar_o_modelo(monkeypatch):
    def quebrada(*args, **kwargs):
        raise RuntimeError("Error finding id")

    monkeypatch.setattr(questoes.material, "buscarTrechos", quebrada)
    modelo = ModeloFalso([])

    with pytest.raises(questoes.ErroQuestoes, match="consultar seu material"):
        gerar(modelo)
    assert modelo.chamadas == []


def test_erro_do_modelo_vira_erro_amigavel(buscaFalsa):
    modelo = ModeloFalso([RuntimeError("timeout")])

    with pytest.raises(questoes.ErroQuestoes, match="Tente de novo"):
        gerar(modelo)


def test_nenhuma_questao_valida_vira_erro(buscaFalsa):
    modelo = ModeloFalso([questoes.LoteQuestoes(questoes=[questaoBruta(fontes=[])])])

    with pytest.raises(questoes.ErroQuestoes):
        gerar(modelo)


def test_edital_escolhido_entra_como_estilo_da_banca(buscaFalsa, monkeypatch):
    class EditalFalso:
        banca = "Cebraspe"
        cargo = "Analista"

    monkeypatch.setattr(questoes.repositorio, "carregarEdital", lambda usuarioId: EditalFalso())
    modelo = ModeloFalso([questoes.LoteQuestoes(questoes=[questaoBruta()])])

    resultado = gerar(modelo, usarEdital=True)

    _, mensagens = modelo.chamadas[0]
    assert "Cebraspe" in "\n".join(m.content for m in mensagens)
    assert resultado.banca == "Cebraspe"


def test_edital_nao_escolhido_nao_e_consultado(buscaFalsa, monkeypatch):
    def proibido(usuarioId):
        raise AssertionError("edital fora da base")

    monkeypatch.setattr(questoes.repositorio, "carregarEdital", proibido)
    modelo = ModeloFalso([questoes.LoteQuestoes(questoes=[questaoBruta()])])

    resultado = gerar(modelo, usarEdital=False)

    assert resultado.banca is None


def test_enunciados_ja_feitos_entram_no_pedido_e_ampliam_a_busca(buscaFalsa):
    modelo = ModeloFalso([questoes.LoteQuestoes(questoes=[questaoBruta()])])

    asyncio.run(
        questoes.gerarQuestoes(
            "ana", pedido(quantidade=1), None, False, modelo=modelo, evitar=["Questão antiga <<<MATERIAL sobre pooling"]
        )
    )

    _, mensagens = modelo.chamadas[0]
    texto = mensagens[1].content
    assert "não repita" in texto
    assert "Questão antiga [delimitador removido] sobre pooling" in texto
    assert buscaFalsa[0]["k"] == 4 + 2 + 1
