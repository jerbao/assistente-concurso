import json
from unittest.mock import AsyncMock

from assistente.avaliacao import extracao as av
from assistente.conhecimento.edital.modelos import Disciplina, Edital, ResultadoExtracao, ResumoEdital


def test_amostra():
    casos = json.loads((av.AMOSTRA / "gabaritos.json").read_text())
    assert 5 <= len(casos) <= 6
    for nome, referencia in casos.items():
        assert (av.AMOSTRA / f"{nome}.pdf").read_bytes().startswith(b"%PDF-")
        assert set(av.CAMPOS) <= referencia.keys()
        assert all(referencia.values())


async def test_fluxo_e_taxas(monkeypatch, capsys):
    referencia = json.loads((av.AMOSTRA / "gabaritos.json").read_text())["maua-educacao-2024"]
    resumo = ResumoEdital(cargos=["Professor", referencia["cargo"][1]])
    edital = Edital(
        banca="Instituto Brasileiro de Administração Municipal (IBAM)",
        cargo=resumo.cargos[1],
        dataProva=referencia["dataProva"][0],
        totalQuestoes=40,
        disciplinas=[Disciplina(nome=nome) for nome in reversed(referencia["disciplinas"])],
    )
    monkeypatch.setattr(av.leitura, "lerPaginas", lambda _: ["texto"])
    monkeypatch.setattr(av.extracao, "extrairResumo", AsyncMock(return_value=resumo))
    cargo = AsyncMock(return_value=ResultadoExtracao(edital=edital, avisos=[]))
    monkeypatch.setattr(av.extracao, "extrairCargo", cargo)
    obtido = await av.extrair(av.AMOSTRA, referencia["cargo"])
    cargo.assert_awaited_once_with(["texto"], resumo.cargos[1])
    assert all(av.comparar(referencia, obtido).values())
    obtido["disciplinas"].append({"nome": "Outra disciplina"})
    assert not av.comparar(referencia, obtido)["disciplinas"]
    av.imprimir({"A": referencia, "B": referencia}, {"A": obtido, "B": {"erro": "Cargo ausente"}})
    saida = capsys.readouterr().out
    assert "A: 4/5 (80%)" in saida
    assert "B: 0/5 (0%)" in saida
    assert "banca: 1/2 (50%)" in saida
    assert "disciplinas: 0/2 (0%)" in saida


async def test_cargo_ausente_nao_chama_segunda_etapa(monkeypatch):
    monkeypatch.setattr(av.leitura, "lerPaginas", lambda _: ["texto"])
    monkeypatch.setattr(av.extracao, "extrairResumo", AsyncMock(return_value=ResumoEdital(cargos=["Professor"])))
    cargo = AsyncMock()
    monkeypatch.setattr(av.extracao, "extrairCargo", cargo)
    resultado = await av.extrair(av.AMOSTRA, ["Auditor"])
    assert resultado["cargosOferecidos"] == ["Professor"]
    cargo.assert_not_awaited()
