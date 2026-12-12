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
