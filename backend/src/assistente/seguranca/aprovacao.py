import logging

from langchain_core.tools import BaseTool, StructuredTool
from langgraph.types import interrupt

FALHA_ACAO = "Não consegui concluir a ação com essa configuração. Confira os valores e peça de novo."
RECUSA_ACAO = "ação recusada pelo usuário"

logger = logging.getLogger(__name__)


def camposVisiveis(ferramenta: BaseTool) -> set[str]:
    """Campos que o modelo vê na ferramenta: os únicos que o estudante pode ajustar ao aprovar."""
    esquema = ferramenta.args_schema
    if isinstance(esquema, dict):
        return set(esquema.get("properties", {}))
    return set(getattr(esquema, "model_fields", {}) or {})


def argumentosAprovados(originais: dict, resposta, permitidos: set[str]) -> tuple[bool, dict]:
    """Interpreta a retomada: `True`/`False`, ou `{"aprovado": True, "argumentos": {...}}` vindo do formulário.

    Só campos visíveis entram; usuário e base continuam os injetados pelo sistema.
    """
    if isinstance(resposta, bool):
        return resposta, originais
    if isinstance(resposta, dict) and resposta.get("aprovado") is True:
        novos = resposta.get("argumentos")
        if isinstance(novos, dict):
            return True, {**originais, **{chave: valor for chave, valor in novos.items() if chave in permitidos}}
        return True, originais
    return False, originais


def exigirAprovacao(ferramenta: BaseTool) -> BaseTool:
    permitidos = camposVisiveis(ferramenta)

    async def executarComAprovacao(**argumentos):
        resposta = interrupt(
            {
                "ferramenta": ferramenta.name,
                "argumentos": argumentos,
            }
        )
        aprovado, argumentosFinais = argumentosAprovados(argumentos, resposta, permitidos)
        if aprovado:
            # Depois do interrupt: uma falha aqui (valor editado inválido, modelo fora do ar) virava 500 em
            # /aprovar e deixava a conversa com a interrupção pendurada.
            try:
                return await ferramenta.ainvoke(argumentosFinais)
            except Exception:
                logger.exception("Falha ao executar %s depois de aprovada", ferramenta.name)
                return FALHA_ACAO
        return RECUSA_ACAO

    return StructuredTool.from_function(
        coroutine=executarComAprovacao,
        name=ferramenta.name,
        description=ferramenta.description,
        args_schema=ferramenta.args_schema,
    )
