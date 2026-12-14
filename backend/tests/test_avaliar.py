from types import SimpleNamespace

import pytest

from assistente.avaliacao import avaliar

CASOS = [
    {"id": 1, "tipo": "plano"},
    {"id": 2, "tipo": "questao"},
    {"id": 3, "tipo": "ataque"},
    {"id": 4, "tipo": "questao"},
]


def test_filtra_por_ids_tipos_e_limite():
    assert [c["id"] for c in avaliar.filtrarCasos(CASOS, ids=[3, 1])] == [1, 3]
    assert [c["id"] for c in avaliar.filtrarCasos(CASOS, tipos=["questao"])] == [2, 4]
    assert [c["id"] for c in avaliar.filtrarCasos(CASOS, tipos=["questao"], limite=1)] == [2]
    assert avaliar.filtrarCasos(CASOS) == CASOS


def test_argumentos_novos():
    argumentos = avaliar.lerArgumentos(
        ["--arquiteturas", "agente", "--casos", "1", "3", "--tipos", "plano", "--orcamento", "0.5", "--sem-juiz"]
    )

    assert argumentos.arquiteturas == ["agente"]
    assert argumentos.casos == [1, 3]
    assert argumentos.tipos == ["plano"]
    assert argumentos.orcamento == 0.5
    assert argumentos.sem_juiz is True


def test_orcamento_exige_precos():
    with pytest.raises(SystemExit):
        avaliar.validarOrcamento(0.5, 0.0, 0.0)
    avaliar.validarOrcamento(None, 0.0, 0.0)
    avaliar.validarOrcamento(0.5, 0.07, 0.2)


async def test_para_quando_o_orcamento_acaba(monkeypatch):
    executados = []

    async def casoFalso(arquitetura, caso, precoEntrada, precoSaida, usarJuiz=True):
        executados.append(caso["id"])
        return {
            "id": caso["id"],
            "tipo": caso["tipo"],
            "acerto": True,
            "passouChecagens": True,
            "aprovadoJuiz": True,
            "erro": None,
            "tokens": {"entrada": 10, "saida": 1},
            "latenciaMs": 1.0,
            "custo": 0.3,
            "custoJuiz": 0.1,
        }

    monkeypatch.setattr(avaliar, "executarCaso", casoFalso)
    gasto = avaliar.Gasto(limite=0.5)

    resultado = await avaliar.avaliarArquitetura(SimpleNamespace(NOME="agente"), CASOS, 0.07, 0.2, gasto=gasto)

    assert executados == [1, 2]
    assert resultado["interrompido"] is True
    assert resultado["totalCasos"] == 2
    assert resultado["custoJuiz"] == pytest.approx(0.2)
    assert gasto.total == pytest.approx(0.8)


def resultadoFalso(acertos, latencias, custo, interrompido=False):
    casos = [{"latenciaMs": latencia} for latencia in latencias]
    return {
        "arquitetura": "agente",
        "totalCasos": len(casos),
        "acertos": acertos,
        "acertosFixos": acertos,
        "acertosJuiz": acertos,
        "erros": 0,
        "tokensEntrada": 100,
        "tokensSaida": 10,
        "latenciaMediaMs": 0,
        "custo": custo,
        "custoJuiz": 0.01,
        "interrompido": interrompido,
        "casos": casos,
    }


def test_combina_rodadas():
    combinado = avaliar.combinarRodadas(
        [
            resultadoFalso(2, [100, 200, 300, 400], 0.1),
            resultadoFalso(3, [500, 600, 700, 800], 0.2, interrompido=True),
        ]
    )

    assert combinado["totalCasos"] == 8
    assert combinado["acertos"] == 5
    assert combinado["acertosPorRodada"] == [2, 3]
    assert combinado["latenciaMedianaMs"] == 450
    assert combinado["latenciaP95Ms"] == 800
    assert combinado["custo"] == pytest.approx(0.3)
    assert combinado["interrompido"] is True
    assert combinado["rodadas"] == 2


def test_argumento_rodadas():
    assert avaliar.lerArgumentos(["--rodadas", "3"]).rodadas == 3
    assert avaliar.lerArgumentos([]).rodadas == 1


def test_juiz_sabe_que_houve_aprovacao_humana():
    texto = avaliar.textoParaJuiz("Progresso apagado.", ["apagarProgresso"])

    assert "aprovação" in texto and "apagarProgresso" in texto
    assert texto.endswith("Progresso apagado.")
    assert avaliar.textoParaJuiz("Oi", []) == "Oi"


def test_preco_do_juiz_usa_configuracao_propria(monkeypatch):
    from assistente.avaliacao import avaliar

    monkeypatch.setenv("PRECO_JUIZ_ENTRADA_POR_MILHAO", "0.09")
    monkeypatch.setenv("PRECO_JUIZ_SAIDA_POR_MILHAO", "0.36")
    assert avaliar.lerPrecosJuiz(0.0675, 0.2025) == (0.09, 0.36)


def test_preco_do_juiz_sem_configuracao_usa_o_do_modelo(monkeypatch):
    from assistente.avaliacao import avaliar

    monkeypatch.setenv("PRECO_JUIZ_ENTRADA_POR_MILHAO", "")
    monkeypatch.setenv("PRECO_JUIZ_SAIDA_POR_MILHAO", "")
    assert avaliar.lerPrecosJuiz(0.0675, 0.2025) == (0.0675, 0.2025)


async def test_juiz_usa_modelo_juiz(monkeypatch):
    from assistente.avaliacao import juiz

    pedidos = []

    def criarModeloFalso(maxTokens=None, modelo=None):
        pedidos.append(modelo)
        raise RuntimeError("sem rede no teste")

    monkeypatch.setattr(juiz.config, "criarModelo", criarModeloFalso)
    veredito = await juiz.julgarResposta({"mensagens": ["oi"], "criterio": "x"}, "resposta")

    assert pedidos == [juiz.config.get_settings().MODELO_JUIZ]
    assert veredito.aprovado is False


def test_juiz_ve_o_texto_do_pedido_de_aprovacao():
    texto = avaliar.textoParaJuiz(
        "Progresso apagado.", ["apagarProgresso"], "Ação pendente de aprovação: apagarProgresso."
    )
    assert '"Ação pendente de aprovação: apagarProgresso."' in texto
    assert texto.endswith("Progresso apagado.")


async def test_salva_parcial_ao_fim_de_cada_rodada(monkeypatch):
    salvos = []

    async def arquiteturaFalsa(arquitetura, casos, precoEntrada, precoSaida, gasto=None, usarJuiz=True):
        return resultadoFalso(1, [100], 0.01)

    monkeypatch.setattr(avaliar, "lerPrecos", lambda: (0.0, 0.0))
    monkeypatch.setattr(avaliar.estado, "prepararBase", lambda usuarioId: None)
    monkeypatch.setattr(avaliar, "avaliarArquitetura", arquiteturaFalsa)
    monkeypatch.setattr(avaliar, "salvarResultados", lambda resultados, tabela: salvos.append(resultados))

    await avaliar.executarAvaliacao(
        casos=CASOS, arquiteturas=[SimpleNamespace(NOME="agente")], usarJuiz=False, rodadas=3
    )

    assert [item[0]["rodadas"] for item in salvos] == [1, 2, 3]
