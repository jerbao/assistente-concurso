"""Aprovação com argumentos editados: o estudante ajusta a configuração no formulário antes de gerar."""

from fastapi.testclient import TestClient

from assistente.agentes.base import Resposta
from assistente.api import main as api
from assistente.seguranca.aprovacao import argumentosAprovados

ORIGINAIS = {"assunto": "Atos", "quantidade": 10}
PERMITIDOS = {"assunto", "quantidade", "tipo", "dificuldade", "nome"}


def test_resposta_booleana_mantem_os_argumentos():
    assert argumentosAprovados(ORIGINAIS, True, PERMITIDOS) == (True, ORIGINAIS)
    assert argumentosAprovados(ORIGINAIS, False, PERMITIDOS) == (False, ORIGINAIS)


def test_edicao_troca_so_campos_permitidos():
    resposta = {
        "aprovado": True,
        "argumentos": {"quantidade": 5, "tipo": "certoErrado", "usuarioId": "bia", "arquivos": ["x.pdf"], "extra": 1},
    }

    aprovado, argumentos = argumentosAprovados(ORIGINAIS, resposta, PERMITIDOS)

    assert aprovado is True
    assert argumentos == {"assunto": "Atos", "quantidade": 5, "tipo": "certoErrado"}


def test_resposta_estranha_e_recusa():
    assert argumentosAprovados(ORIGINAIS, "sim", PERMITIDOS) == (False, ORIGINAIS)
    assert argumentosAprovados(ORIGINAIS, {"aprovado": "true"}, PERMITIDOS)[0] is False


def test_rota_aprovar_repassa_os_argumentos(monkeypatch):
    recebido = {}

    class ArquiteturaFalsa:
        async def aprovar(self, usuarioId, conversaId, aprovado, escopo=None, argumentos=None):
            recebido.update(aprovado=aprovado, argumentos=argumentos)
            return Resposta(texto="ok")

    monkeypatch.setattr(api, "obterArquitetura", lambda: ArquiteturaFalsa())
    cliente = TestClient(api.app)

    corpo = {"conversaId": "c", "aprovado": True, "argumentos": {"quantidade": 5}}
    assert cliente.post("/aprovar", headers={"X-Usuario": "ana"}, json=corpo).status_code == 200
    assert recebido == {"aprovado": True, "argumentos": {"quantidade": 5}}

    cliente.post("/aprovar", headers={"X-Usuario": "ana"}, json={"conversaId": "c", "aprovado": False})
    assert recebido == {"aprovado": False, "argumentos": None}
