"""Registra as ferramentas chamadas num caso e o que cada uma devolveu, para o juiz ver os dados reais."""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.tracers.context import register_configure_hook

from assistente.agentes.base import extrairTexto

TAMANHO_MAXIMO_SAIDA = 5000
TAMANHO_MAXIMO_REGISTRO = 20000


class RegistroFerramentas(BaseCallbackHandler):
    """Guarda (nome, saída) de cada ferramenta executada, inclusive dentro de subgrafos."""

    def __init__(self) -> None:
        self.chamadas: list[tuple[str, str]] = []

    def on_tool_end(self, output: Any, **kwargs: Any) -> None:
        nome = str(kwargs.get("name") or getattr(output, "name", None) or "ferramenta")
        chamada = (nome, extrairTexto(getattr(output, "content", output)))
        # O invólucro que fixa o usuário chama a ferramenta MCP por dentro: a mesma chamada termina duas vezes.
        if self.chamadas and self.chamadas[-1] == chamada:
            return
        self.chamadas.append(chamada)


registroAtual: ContextVar[RegistroFerramentas | None] = ContextVar("registroFerramentas", default=None)
register_configure_hook(registroAtual, inheritable=True)


@contextmanager
def registrarFerramentas() -> Iterator[RegistroFerramentas]:
    registro = RegistroFerramentas()
    token = registroAtual.set(registro)
    try:
        yield registro
    finally:
        registroAtual.reset(token)


def cortar(texto: str, limite: int) -> str:
    texto = texto.strip()
    if len(texto) <= limite:
        return texto
    return f"{texto[: limite - 3]}..."


def formatarRegistro(chamadas: list[tuple[str, str]]) -> str:
    if not chamadas:
        return "nenhuma ferramenta foi chamada"
    linhas = [f"- {nome}: {cortar(saida, TAMANHO_MAXIMO_SAIDA)}" for nome, saida in chamadas]
    return cortar("\n".join(linhas), TAMANHO_MAXIMO_REGISTRO)
