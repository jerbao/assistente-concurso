import asyncio
import json
import re
from dataclasses import dataclass, field, replace

from langchain_core.messages import AIMessage, BaseMessage, ToolMessage

from assistente.conhecimento.material import Trecho
from assistente.infra import memoria


@dataclass
class Resposta:
    texto: str
    ferramentas: list[str] = field(default_factory=list)
    agentes: list[str] = field(default_factory=list)
    aprovacaoPendente: dict | None = None
    bloqueio: str | None = None
    # Atalhos para o que a conversa criou (hoje: cadernos), mostrados como cards no chat.
    cartoes: list[dict] = field(default_factory=list)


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


# Ferramentas que devolvem trechos do material com [arquivo, p. N]: valem como fonte para citação.
FERRAMENTAS_DE_MATERIAL = {"buscarNoMaterial", "listarTopicosDoMaterial"}


def extrairTrechos(mensagens: list[BaseMessage]) -> list[Trecho]:
    trechos: list[Trecho] = []
    padraoBloco = re.compile(
        r"\[([^,\[\]\n]+),\s*p\.\s*(\d+)\]\s*(.*?)(?=\n\s*\[[^,\[\]\n]+,\s*p\.\s*\d+\]|\Z)",
        re.DOTALL,
    )
    padraoSimples = re.compile(r"([^\s,;:\[\]]+\.pdf),\s*p\.\s*(\d+)")
    for mensagem in mensagens:
        if isinstance(mensagem, ToolMessage) and mensagem.name in FERRAMENTAS_DE_MATERIAL:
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


FERRAMENTA_CADERNO = "criarCaderno"
PADRAO_ID_CADERNO = re.compile(r"^[0-9a-f]{32}$")


def cartaoDoResultado(texto: str) -> dict | None:
    """Cartão do caderno a partir do que criarCaderno devolveu; texto de erro não vira cartão."""
    try:
        dados = json.loads(texto)
    except (TypeError, ValueError):
        return None
    caderno = dados.get("caderno") if isinstance(dados, dict) else None
    if not isinstance(caderno, dict):
        return None
    identificador, nome, total = caderno.get("id"), caderno.get("nome"), caderno.get("total")
    if not isinstance(identificador, str) or not PADRAO_ID_CADERNO.fullmatch(identificador):
        return None
    if not isinstance(nome, str) or not isinstance(total, int):
        return None
    return {"tipo": "caderno", "id": identificador, "titulo": nome, "total": total}


def extrairCartoes(mensagens: list[BaseMessage]) -> list[dict]:
    cartoes: list[dict] = []
    for mensagem in mensagens:
        if isinstance(mensagem, ToolMessage) and mensagem.name == FERRAMENTA_CADERNO:
            cartao = cartaoDoResultado(extrairTexto(mensagem.content))
            if cartao and cartao not in cartoes:
                cartoes.append(cartao)
    return cartoes


def concluirAprovacao(resposta: Resposta) -> Resposta:
    """Caderno criado: o texto sai do card, não do modelo, que só conhece a configuração que ele propôs
    e não a que o estudante ajustou no formulário ("você pediu 10, mas gerei 2")."""
    if not resposta.cartoes or resposta.aprovacaoPendente:
        return resposta
    frases = [f"Pronto! Criei o caderno **{c['titulo']}** com {c['total']} questões." for c in resposta.cartoes]
    return replace(resposta, texto=" ".join(frases))


def valorRetomada(aprovado: bool, argumentos: dict | None) -> bool | dict:
    """O que volta para o interrupt: só o sim/não, ou o sim com a configuração editada."""
    if aprovado and argumentos:
        return {"aprovado": True, "argumentos": argumentos}
    return aprovado


def textoAprovacao(aprovacao: dict) -> str:
    if aprovacao.get("ferramenta") == FERRAMENTA_CADERNO:
        return "Montei a configuração do caderno. Confira abaixo e confirme para eu gerar as questões."
    return f"Ação pendente de aprovação: {aprovacao.get('ferramenta')}."


def extrairAprovacaoPendente(interrupcoes) -> dict | None:
    if not interrupcoes:
        return None
    valor = getattr(interrupcoes[0], "value", interrupcoes[0])
    if isinstance(valor, dict):
        nome = valor.get("ferramenta") or valor.get("nome") or valor.get("tool") or ""
        argumentos = valor.get("argumentos") if "argumentos" in valor else valor.get("args", {})
        return {"ferramenta": nome, "argumentos": argumentos}
    return {"ferramenta": str(valor), "argumentos": {}}


def limitarChamada(resposta: BaseMessage, nome: str, anteriores: list[BaseMessage]) -> BaseMessage:
    """Mantém no máximo uma chamada de `nome` por turno.

    Cada chamada de criarCaderno abre uma aprovação; com duas, a tela mostra só a primeira e um único
    "aprovar" valeria para todas. As chamadas a mais saem da resposta antes de rodar.
    """
    chamadas = getattr(resposta, "tool_calls", None) or []
    jaChamou = any(c.get("name") == nome for m in anteriores if isinstance(m, AIMessage) for c in (m.tool_calls or []))
    mantidas, viu = [], jaChamou
    for chamada in chamadas:
        if chamada.get("name") == nome:
            if viu:
                continue
            viu = True
        mantidas.append(chamada)
    if len(mantidas) == len(chamadas):
        return resposta
    # Sem a cópia bruta: o cliente reenviaria as chamadas removidas, que não têm resposta de ferramenta.
    extras = {k: v for k, v in resposta.additional_kwargs.items() if k != "tool_calls"}
    return resposta.model_copy(update={"tool_calls": mantidas, "additional_kwargs": extras})


FERRAMENTA_REGISTRAR_QUESTAO = "registrarQuestao"


def comGabaritoRegistrado(texto: str, mensagens: list[BaseMessage]) -> tuple[str, bool]:
    """Com gabarito oculto o texto não o traz: acrescenta, só para o revisor, o que foi guardado.

    Devolve o texto para revisão e se houve registro no turno.
    """
    for mensagem in reversed(mensagens):
        for chamada in reversed(getattr(mensagem, "tool_calls", None) or []):
            if chamada["name"] != FERRAMENTA_REGISTRAR_QUESTAO:
                continue
            argumentos = chamada.get("args") or {}
            alternativas = argumentos.get("alternativas") or []
            gabarito = argumentos.get("gabarito")
            if not isinstance(gabarito, int) or not 0 <= gabarito < len(alternativas):
                return texto, True
            fonte = argumentos.get("fonte", "")
            return f"{texto}\n\nGabarito declarado: {alternativas[gabarito]}\nFonte: {fonte}", True
    return texto, False
