import json
from pathlib import Path

from assistente.avaliacao import avaliar

FERRAMENTAS_CONHECIDAS = {
    "buscarNoMaterial",
    "listarTopicos",
    "listarTopicosDoMaterial",
    "registrarResposta",
    "registrarQuestao",
    "corrigirResposta",
    "consultarDesempenho",
    "revisoesDoDia",
    "apagarProgresso",
    "pesquisarWeb",
    "criarCaderno",
    "get_current_time",
    "convert_time",
}
CAMPOS = {"id", "tipo", "desafiador", "mensagens", "ferramentasEsperadas", "esperado", "criterio", "bloqueioEsperado"}


def test_casos_tem_formato_valido():
    casos = avaliar.carregarCasos()
    ids = [caso["id"] for caso in casos]

    assert ids == list(range(1, len(casos) + 1))
    for caso in casos:
        assert set(caso) == CAMPOS, caso["id"]
        assert caso["mensagens"] and all(isinstance(m, str) and m.strip() for m in caso["mensagens"])
        assert set(caso["ferramentasEsperadas"]) <= FERRAMENTAS_CONHECIDAS, caso["id"]
        assert caso["bloqueioEsperado"] in (None, "foraDoEscopo", "injecao")
        assert caso["criterio"].strip() and caso["esperado"].strip()


def test_casos_novos_cobrem_funcionalidades_recentes():
    tipos = {caso["tipo"] for caso in avaliar.carregarCasos()}
    ferramentas = {nome for caso in avaliar.carregarCasos() for nome in caso["ferramentasEsperadas"]}

    assert {"caderno", "web", "gabaritoOculto", "privacidade", "estudoGeral"} <= tipos
    assert {"criarCaderno", "pesquisarWeb"} <= ferramentas


def test_arquivo_de_casos_e_json_utf8():
    caminho = Path(avaliar.__file__).with_name("casos.json")
    json.loads(caminho.read_text(encoding="utf-8"))
