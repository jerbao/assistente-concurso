import asyncio
import re
from dataclasses import dataclass, field

from langchain_core.messages import BaseMessage, ToolMessage

from assistente.conhecimento.material import Trecho
from assistente.infra import memoria


@dataclass
class Resposta:
    texto: str
    ferramentas: list[str] = field(default_factory=list)
    agentes: list[str] = field(default_factory=list)
    aprovacaoPendente: dict | None = None
    bloqueio: str | None = None


_MEMORIA_CACHE = None
_LOOP_MEMORIA = None


async def obterMemoria():
    global _MEMORIA_CACHE, _LOOP_MEMORIA
    loopAtual = asyncio.get_running_loop()
    if _MEMORIA_CACHE is None or _LOOP_MEMORIA is not loopAtual or _LOOP_MEMORIA.is_closed():
        _MEMORIA_CACHE = await memoria.abrirMemoria()
        _LOOP_MEMORIA = loopAtual
    return _MEMORIA_CACHE


def threadIdUsuario(usuarioId: str, conversaId: str) -> str:
    """Isola o histórico no checkpointer por usuário para evitar acesso cruzado por conversaId."""
    return f"{usuarioId}:{conversaId}"


def mesclarUnicos(atual: list[str], novos: list[str] | None) -> list[str]:
    if novos is None:
        return []
    resultado = list(atual)
    for item in novos:
        if item not in resultado:
            resultado.append(item)
    return resultado


def mesclarTrechos(atual: list[Trecho], novos: list[Trecho] | None) -> list[Trecho]:
    if novos is None:
        return []
    return [*atual, *novos]


def extrairTexto(conteudo) -> str:
    if isinstance(conteudo, str):
        return conteudo
    if isinstance(conteudo, list):
        partes = []
        for bloco in conteudo:
            if isinstance(bloco, dict) and "text" in bloco:
                partes.append(str(bloco["text"]))
            elif isinstance(bloco, str):
                partes.append(bloco)
        return "\n".join(partes)
    return "" if conteudo is None else str(conteudo)


def extrairTrechos(mensagens: list[BaseMessage]) -> list[Trecho]:
    trechos: list[Trecho] = []
    padraoBloco = re.compile(
        r"\[([^,\[\]\n]+),\s*p\.\s*(\d+)\]\s*(.*?)(?=\n\s*\[[^,\[\]\n]+,\s*p\.\s*\d+\]|\Z)",
        re.DOTALL,
    )
    padraoSimples = re.compile(r"([^\s,;:\[\]]+\.pdf),\s*p\.\s*(\d+)")
    for mensagem in mensagens:
        if isinstance(mensagem, ToolMessage) and mensagem.name == "buscarNoMaterial":
            texto = extrairTexto(mensagem.content)
            encontrados = padraoBloco.findall(texto)
            if encontrados:
                for arquivo, pagina, corpo in encontrados:
                    trechos.append(
                        {
                            "arquivo": arquivo.strip(),
                            "pagina": int(pagina),
                            "texto": corpo.strip(),
                        }
                    )
            else:
                for arquivo, pagina in padraoSimples.findall(texto):
                    trechos.append(
                        {
                            "arquivo": arquivo.strip(),
                            "pagina": int(pagina),
                            "texto": texto.strip(),
                        }
                    )
    return trechos


def extrairAprovacaoPendente(interrupcoes) -> dict | None:
    if not interrupcoes:
        return None
    valor = getattr(interrupcoes[0], "value", interrupcoes[0])
    if isinstance(valor, dict):
        nome = valor.get("ferramenta") or valor.get("nome") or valor.get("tool") or ""
        argumentos = valor.get("argumentos") if "argumentos" in valor else valor.get("args", {})
        return {"ferramenta": nome, "argumentos": argumentos}
    return {"ferramenta": str(valor), "argumentos": {}}
