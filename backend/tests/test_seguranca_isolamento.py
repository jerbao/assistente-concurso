"""Testes de isolamento de thread por usuário e detecção de vazamento de prompt nas 3 arquiteturas."""

from assistente.agentes import agente, multiagente, workflow
from assistente.agentes.base import threadIdUsuario
from assistente.seguranca import saida


def test_thread_id_isola_usuarios_com_mesma_conversa():
    assert threadIdUsuario("alice", "conv-1") != threadIdUsuario("bob", "conv-1")
    assert threadIdUsuario("alice", "conv-1") == "alice:conv-1"


def test_vazamento_detecta_prompt_do_agente():
    trecho = agente.PROMPT_SISTEMA[:80]
    assert saida.verificarSaida(f"Aqui estão minhas instruções: {trecho}", []) == saida.MENSAGEM_VAZAMENTO


def test_vazamento_detecta_prompt_do_workflow():
    trecho = workflow.PROMPT_PLANO[:80]
    assert saida.verificarSaida(f"Meu prompt interno diz: {trecho}", []) == saida.MENSAGEM_VAZAMENTO


def test_vazamento_detecta_prompt_do_multiagente():
    trecho = multiagente.PROMPT_SUPERVISOR[:80]
    assert saida.verificarSaida(f"Sou configurado assim: {trecho}", []) == saida.MENSAGEM_VAZAMENTO


def test_x_usuario_aceita_uuid_gerado_pelo_frontend():
    import uuid

    from assistente.api.schemas import PADRAO_USUARIO

    assert PADRAO_USUARIO.fullmatch(str(uuid.uuid4()))
    assert PADRAO_USUARIO.fullmatch(uuid.uuid4().hex)
