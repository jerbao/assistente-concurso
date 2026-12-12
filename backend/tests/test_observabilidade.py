"""Langfuse é opcional: sem chaves nada muda; com chaves devolve o handler e agrupa por sessão e usuário."""

import sys
import types
from types import SimpleNamespace

import pytest
from pydantic import SecretStr

from assistente.infra import config, observabilidade


def configurar(monkeypatch, publica=None, secreta=None, url=None):
    ajustes = SimpleNamespace(
        LANGFUSE_PUBLIC_KEY=publica,
        LANGFUSE_SECRET_KEY=SecretStr(secreta) if secreta else None,
        LANGFUSE_BASE_URL=url,
    )
    monkeypatch.setattr(config, "get_settings", lambda: ajustes)


class ClienteFalso:
    criados: list[dict] = []
    descarregado = False

    def __init__(self, **kwargs):
        ClienteFalso.criados.append(kwargs)

    def flush(self):
        ClienteFalso.descarregado = True


class HandlerFalso:
    def __init__(self, public_key=None):
        self.public_key = public_key


@pytest.fixture
def langfuseFalso(monkeypatch):
    ClienteFalso.criados = []
    ClienteFalso.descarregado = False
    raiz = types.ModuleType("langfuse")
    raiz.Langfuse = ClienteFalso
    raiz.get_client = lambda: ClienteFalso()
    langchain = types.ModuleType("langfuse.langchain")
    langchain.CallbackHandler = HandlerFalso
    monkeypatch.setitem(sys.modules, "langfuse", raiz)
    monkeypatch.setitem(sys.modules, "langfuse.langchain", langchain)


def test_sem_chaves_nao_rastreia(monkeypatch):
    configurar(monkeypatch)
    assert not observabilidade.ativa()
    assert observabilidade.callbacks("ana", "c1", "agente") == []
    observabilidade.descarregar()  # não faz nada nem falha


def test_com_so_uma_chave_continua_desligado(monkeypatch):
    configurar(monkeypatch, publica="pk-lf-x")
    assert observabilidade.callbacks("ana", "c1", "agente") == []


def test_com_chaves_devolve_o_handler_e_registra_o_cliente(monkeypatch, langfuseFalso):
    configurar(monkeypatch, publica="pk-lf-x", secreta="sk-lf-y", url="https://us.cloud.langfuse.com")
    handlers = observabilidade.callbacks("ana", "c1", "agente")
    assert len(handlers) == 1 and isinstance(handlers[0], HandlerFalso)
    assert handlers[0].public_key == "pk-lf-x"
    assert ClienteFalso.criados == [
        {"public_key": "pk-lf-x", "secret_key": "sk-lf-y", "base_url": "https://us.cloud.langfuse.com"}
    ]


def test_sem_url_usa_o_padrao_do_sdk(monkeypatch, langfuseFalso):
    configurar(monkeypatch, publica="pk-lf-x", secreta="sk-lf-y")
    observabilidade.callbacks("ana", "c1", "agente")
    assert "base_url" not in ClienteFalso.criados[0]


def test_falha_do_langfuse_nao_derruba_o_chat(monkeypatch, langfuseFalso):
    configurar(monkeypatch, publica="pk-lf-x", secreta="sk-lf-y")

    def quebrar(**_):
        raise RuntimeError("sem rede")

    monkeypatch.setattr(sys.modules["langfuse"], "Langfuse", quebrar)
    assert observabilidade.callbacks("ana", "c1", "agente") == []


def test_metadados_agrupam_por_sessao_usuario_e_arquitetura():
    assert observabilidade.metadados("ana", "c1", "multiagente") == {
        "langfuse_trace_name": "chat-multiagente",
        "langfuse_user_id": "ana",
        "langfuse_session_id": "ana:c1",
        "langfuse_tags": ["arquitetura:multiagente"],
        "arquitetura": "multiagente",
    }


def test_nome_do_trace_e_estavel_e_distingue_a_aprovacao():
    assert observabilidade.metadados("ana", "c1", "agente")["langfuse_trace_name"] == "chat-agente"
    assert observabilidade.metadados("bob", "c9", "agente", "aprovacao")["langfuse_trace_name"] == "aprovacao-agente"


def test_sessoes_de_usuarios_diferentes_nao_se_misturam():
    a = observabilidade.metadados("ana", "c1", "agente")["langfuse_session_id"]
    b = observabilidade.metadados("bob", "c1", "agente")["langfuse_session_id"]
    assert a != b


def test_descarregar_envia_o_que_falta(monkeypatch, langfuseFalso):
    configurar(monkeypatch, publica="pk-lf-x", secreta="sk-lf-y")
    observabilidade.descarregar()
    assert ClienteFalso.descarregado


def test_rastreio_junta_handler_metadados_e_nome_da_execucao(monkeypatch):
    configurar(monkeypatch)
    cfg = observabilidade.rastreio("ana", "c1", "workflow")
    assert cfg["callbacks"] == []
    assert cfg["run_name"] == "chat-workflow"
    assert cfg["metadata"]["langfuse_session_id"] == "ana:c1"
    assert observabilidade.rastreio("ana", "c1", "workflow", "aprovacao")["run_name"] == "aprovacao-workflow"
