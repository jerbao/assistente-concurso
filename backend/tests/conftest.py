from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]

CAMINHO_EDITAL_EXEMPLO = RAIZ / "exemplos" / "edital.pdf"


class EstruturadoFalso:
    def __init__(self, modelo, esquema):
        self.modelo = modelo
        self.esquema = esquema

    async def ainvoke(self, mensagens):
        self.modelo.chamadas.append((self.esquema, mensagens))
        if not self.modelo.respostas:
            raise AssertionError("ModeloFalso sem respostas programadas")
        resposta = self.modelo.respostas.pop(0)
        if isinstance(resposta, Exception):
            raise resposta
        return resposta


class ModeloFalso:
    def __init__(self, respostas):
        self.respostas = list(respostas)
        self.chamadas = []

    def with_structured_output(self, esquema, **_):
        return EstruturadoFalso(self, esquema)


@pytest.fixture
def bancoTemporario(tmp_path, monkeypatch):
    from assistente.conhecimento.edital import repositorio

    caminho = tmp_path / "estudo.db"
    monkeypatch.setattr(repositorio, "ARQUIVO_BANCO", caminho)
    return caminho


@pytest.fixture
def cliente(bancoTemporario, monkeypatch):
    from fastapi.testclient import TestClient

    from assistente.api import main as api

    monkeypatch.setattr(api.material, "prepararLeisBase", lambda: None)
    with TestClient(api.app) as c:
        yield c


@pytest.fixture
def extracaoFalsa(monkeypatch):
    from datetime import date

    from assistente.conhecimento.edital import extracao
    from assistente.conhecimento.edital.modelos import Disciplina, Edital, ResultadoExtracao, ResumoEdital

    chamadas = {}

    async def resumoFalso(paginas, modelo=None):
        chamadas["resumo"] = len(paginas)
        return ResumoEdital(banca="FGV", orgao="TJPB", dataProva=date(2027, 1, 24), cargos=["Analista Judiciário"])

    async def cargoFalso(paginas, cargo, modelo=None):
        chamadas["cargo"] = cargo
        edital = Edital(
            banca="FGV",
            cargo=cargo,
            dataProva=date(2027, 1, 24),
            disciplinas=[Disciplina(nome="Português", topicos=["Crase"])],
        )
        return ResultadoExtracao(edital=edital, avisos=["confira a data"])

    monkeypatch.setattr(extracao, "extrairResumo", resumoFalso)
    monkeypatch.setattr(extracao, "extrairCargo", cargoFalso)
    return chamadas


@pytest.fixture(autouse=True)
def tarefasLimpas():
    from assistente.api import tarefas

    tarefas._tarefas.clear()
    yield
    tarefas._tarefas.clear()


@pytest.fixture(autouse=True)
def revisorSemModelo(monkeypatch):
    """Nenhum teste chama o modelo de verdade pelo revisor: sem ele, a questão é aceita.

    Os testes do revisor trocam este `criarModelo` por um modelo simulado.
    """
    from assistente.agentes import revisor

    def indisponivel():
        raise RuntimeError("sem modelo nos testes")

    monkeypatch.setattr(revisor, "criarModelo", indisponivel)
