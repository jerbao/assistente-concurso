from arquiteturas.base import Resposta
from material import buscarTrechos
from observabilidade import callbacks
from revisor import revisarQuestao
from seguranca.entrada import verificarEntrada
from seguranca.saida import verificarSaida

NOME = "multiagente"


async def responder(usuarioId: str, conversaId: str, mensagem: str) -> Resposta:
    statusEntrada = await verificarEntrada(mensagem, conversaId)
    if statusEntrada != "permitido":
        return Resposta(
            texto="Pedido bloqueado pelo guardrail de entrada.",
            bloqueio=statusEntrada,
        )
    configuracao = {
        "configurable": {"thread_id": conversaId},
        "callbacks": callbacks(usuarioId, conversaId, NOME),
    }
    _ = configuracao
    trechos = buscarTrechos(usuarioId, mensagem)
    textoBruto = (
        f"Resposta simulada ({NOME}) para '{mensagem}'. "
        "Baseado em constituicao.pdf, p. 1: "
        "A República Federativa do Brasil constitui-se em Estado Democrático de Direito."
    )
    revisao = await revisarQuestao(textoBruto, trechos)
    if not revisao.aprovada:
        textoBruto = f"{textoBruto}\n\nObservação da revisão: {revisao.motivo}"
    textoFinal = verificarSaida(textoBruto, trechos)
    return Resposta(
        texto=textoFinal,
        ferramentas=["buscarNoMaterial"],
        agentes=["supervisor", "elaborador"],
        aprovacaoPendente=None,
        bloqueio=None,
    )


async def aprovar(usuarioId: str, conversaId: str, aprovado: bool) -> Resposta:
    configuracao = {
        "configurable": {"thread_id": conversaId},
        "callbacks": callbacks(usuarioId, conversaId, NOME),
    }
    _ = configuracao
    texto = (
        f"Ação aprovada pelo usuário ({NOME})."
        if aprovado
        else f"Ação recusada pelo usuário ({NOME})."
    )
    return Resposta(
        texto=texto,
        ferramentas=[],
        agentes=["supervisor"],
        aprovacaoPendente=None,
        bloqueio=None,
    )
