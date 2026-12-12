import logging

from assistente.infra import config

log = logging.getLogger(__name__)


def ativa() -> bool:
    s = config.get_settings()
    return bool(s.LANGFUSE_PUBLIC_KEY and s.LANGFUSE_SECRET_KEY)


def callbacks(usuarioId: str, conversaId: str, arquitetura: str) -> list:
    """Handlers LangChain a passar em `config["callbacks"]`; vazio se o Langfuse não estiver configurado."""
    if not ativa():
        return []
    s = config.get_settings()
    try:
        from langfuse import Langfuse
        from langfuse.langchain import CallbackHandler

        # O SDK só lê as chaves de os.environ; aqui elas vêm do .env via Settings.
        kwargs = {"public_key": s.LANGFUSE_PUBLIC_KEY, "secret_key": s.LANGFUSE_SECRET_KEY.get_secret_value()}
        if s.LANGFUSE_BASE_URL:
            kwargs["base_url"] = s.LANGFUSE_BASE_URL
        Langfuse(**kwargs)  # registra o cliente (reaproveitado nas chamadas seguintes)
        return [CallbackHandler(public_key=s.LANGFUSE_PUBLIC_KEY)]
    except Exception:  # observabilidade nunca pode derrubar o chat
        log.warning("Langfuse indisponível; seguindo sem rastreamento.", exc_info=True)
        return []


def metadados(usuarioId: str, conversaId: str, arquitetura: str, operacao: str = "chat") -> dict:
    """Metadados do config do LangChain que o Langfuse usa para agrupar e filtrar.

    O nome do trace é estável (sem valores dinâmicos), como o Langfuse recomenda,
    porque avaliadores e dashboards filtram por ele. `operacao` é "chat" ou "aprovacao".
    """
    return {
        "langfuse_trace_name": f"{operacao}-{arquitetura}",
        "langfuse_user_id": usuarioId,
        "langfuse_session_id": f"{usuarioId}:{conversaId}",
        "langfuse_tags": [f"arquitetura:{arquitetura}"],
        "arquitetura": arquitetura,
    }


def rastreio(usuarioId: str, conversaId: str, arquitetura: str, operacao: str = "chat") -> dict:
    """Trecho do config do LangGraph com tudo do Langfuse: handler, metadados e nome da execução raiz."""
    return {
        "callbacks": callbacks(usuarioId, conversaId, arquitetura),
        "metadata": metadados(usuarioId, conversaId, arquitetura, operacao),
        "run_name": f"{operacao}-{arquitetura}",
    }


def descarregar() -> None:
    """Envia o que ainda está em memória (chamar ao encerrar a API)."""
    if not ativa():
        return
    try:
        from langfuse import get_client

        get_client().flush()
    except Exception:
        log.warning("Falha ao descarregar o Langfuse.", exc_info=True)
