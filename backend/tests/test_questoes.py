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


def comoVarios(buscar):
    """Simula `material.buscarVarios` a partir de uma busca de uma consulta só."""

    def buscarVarios(usuarioId, consultas, k, arquivos=None, distanciaMaxima=None):
        return [buscar(usuarioId, consulta, k, arquivos) for consulta in consultas]

    return buscarVarios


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

    monkeypatch.setattr(questoes.material, "buscarVarios", comoVarios(buscar))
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
    monkeypatch.setattr(
        questoes.material, "buscarVarios", lambda usuarioId, consultas, *a, **k: [[] for _ in consultas]
    )
    monkeypatch.setattr(questoes.repositorio, "carregarEdital", lambda usuarioId: None)
    modelo = ModeloFalso([])

    with pytest.raises(questoes.ErroQuestoes, match="material"):
        gerar(modelo)
    assert modelo.chamadas == []


def test_falha_na_busca_vira_erro_amigavel_sem_chamar_o_modelo(monkeypatch):
    def quebrada(*args, **kwargs):
        raise RuntimeError("Error finding id")

    monkeypatch.setattr(questoes.material, "buscarVarios", quebrada)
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


def test_assunto_com_varios_topicos_um_por_linha():
    assunto = "  Crase \n\n Regência   verbal\nConcordância"
    assert questoes.topicosDoAssunto(assunto) == ["Crase", "Regência verbal", "Concordância"]
    assert questoes.topicosDoAssunto("Crase") == ["Crase"]
    assert questoes.resumoAssunto(assunto) == "Crase e mais 2 tópico(s)"
    assert questoes.resumoAssunto("  Crase  ") == "Crase"


def test_busca_por_topicos_intercala_e_nao_repete(monkeypatch):
    def buscarFalso(usuarioId, consulta, k, arquivos):
        return [{"arquivo": "a.pdf", "pagina": n, "texto": f"{consulta} {n}"} for n in range(k)] + [
            {"arquivo": "comum.pdf", "pagina": 1, "texto": "igual"}
        ]

    monkeypatch.setattr(questoes.material, "buscarVarios", comoVarios(buscarFalso))

    trechos = questoes.buscarPorTopicos("ana", "Crase\nRegência", 4, None).trechos

    assert [t["texto"] for t in trechos] == ["Crase 0", "Regência 0", "Crase 1", "Regência 1"]


def test_pedido_com_varios_topicos_pede_para_distribuir():
    texto = questoes.montarPedido(pedido(assunto="Crase\nRegência"), TRECHOS, None)
    assert "distribuindo as questões entre eles" in texto
    assert "- Crase\n- Regência" in texto


def test_aceita_ate_trinta_questoes_e_assunto_longo():
    assert pedido(quantidade=30, assunto="x" * 1500).quantidade == 30
    with pytest.raises(ValueError):
        pedido(quantidade=31)


def test_topico_da_questao_so_aceita_um_dos_pedidos():
    topicos = ["Emprego da crase", "Concordância verbal e nominal"]
    assert questoes.escolherTopico("emprego da CRASE.", topicos) == "Emprego da crase"
    assert questoes.escolherTopico("Concordância verbal", topicos) == "Concordância verbal e nominal"
    assert questoes.escolherTopico("Regência", topicos) is None
    assert questoes.escolherTopico("", topicos) is None
    assert questoes.escolherTopico("qualquer", ["Crase"]) == "Crase"


def test_normalizar_guarda_o_topico():
    fontes = {("dl.pdf", 77)}
    q = questoes.normalizar(questaoBruta(topico="Crase"), "multiplaEscolha", fontes, ["Crase", "Regência"])
    assert q is not None and q.topico == "Crase"
    semTopico = questoes.normalizar(questaoBruta(), "multiplaEscolha", fontes)
    assert semTopico is not None and semTopico.topico is None


def test_esquema_enviado_ao_modelo_exige_fonte_topico_e_comentarios():
    from langchain_core.utils.function_calling import convert_to_openai_tool

    esquema = convert_to_openai_tool(questoes.LoteQuestoes)["function"]["parameters"]
    exigidos = esquema["properties"]["questoes"]["items"]["required"]
    assert {"fontes", "topico", "comentarios", "explicacao", "alternativas", "gabarito"} <= set(exigidos)
    assert "resolucao" not in exigidos
    # No Python continua tolerante: questão sem comentários ainda é aceita.
    assert questoes.QuestaoBruta(enunciado="x", alternativas=["a", "b"], gabarito=0, dica="").fontes == []


def test_dividir_pedido_em_partes_de_ate_dez_com_trechos_intercalados():
    trechos = [{"arquivo": "a.pdf", "pagina": i} for i in range(6)]

    assert questoes.dividirPedido(8, trechos) == [(8, trechos)]
    partes = questoes.dividirPedido(25, trechos)
    assert [q for q, _ in partes] == [9, 8, 8]
    assert [[t["pagina"] for t in ts] for _, ts in partes] == [[0, 3], [1, 4], [2, 5]]
    # Nunca mais partes do que trechos.
    assert len(questoes.dividirPedido(30, trechos[:2])) == 2


def test_prova_grande_vira_chamadas_paralelas_e_junta_as_questoes(buscaFalsa):
    lote = questoes.LoteQuestoes(questoes=[questaoBruta()] * 10)
    modelo = ModeloFalso([lote, lote])

    resultado = gerar(modelo, pedido(quantidade=20))

    assert len(modelo.chamadas) == 2
    assert len(resultado.questoes) == 20
    assert all("Escreva 10 questões" in str(mensagens[1].content) for _, mensagens in modelo.chamadas)


def test_parte_que_falha_nao_derruba_as_outras(buscaFalsa):
    modelo = ModeloFalso([questoes.LoteQuestoes(questoes=[questaoBruta()] * 10), RuntimeError("fora do ar")])

    resultado = gerar(modelo, pedido(quantidade=20))

    assert len(resultado.questoes) == 10
