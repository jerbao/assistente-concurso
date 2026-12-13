from mcp.server.fastmcp import FastMCP

from assistente.conhecimento import material
from assistente.seguranca.material import envelopar

SEM_TRECHOS = "Nenhum trecho do material escolhido trata deste assunto."
SEM_MATERIAL = "Nenhum material foi escolhido como base desta conversa."
SEM_TITULOS = (
    "Não achei títulos de seção no material escolhido. Para saber do que ele trata, "
    "chame buscarNoMaterial com um assunto provável."
)
LIMITE_TOPICOS = 60


def buscarNoMaterial(
    usuarioId: str, consulta: str, k: int = 4, arquivos: list[str] | None = None, usarLeis: bool = False
) -> str:
    trechos = material.buscarTrechos(usuarioId, consulta, k, arquivos, usarLeis)
    if not trechos:
        # Dito com todas as letras: sem isso o agente recebia texto vazio e às vezes respondia de memória.
        return SEM_TRECHOS
    return envelopar(trechos)


def listarTopicosDoMaterial(usuarioId: str, arquivos: list[str] | None = None) -> str:
    """Sumário do material pelos títulos de página: responde "quais os tópicos desta aula?" sem edital.

    A busca semântica não serve aqui: "tópicos da aula" não se parece com nenhum trecho.
    """
    if arquivos == []:
        return SEM_MATERIAL
    inicio = material.inicioDosArquivos(usuarioId, arquivos)
    titulos = material.titulosDosArquivos(usuarioId, arquivos, LIMITE_TOPICOS)
    if not inicio and not titulos:
        return SEM_TITULOS
    partes = []
    if inicio:
        partes.append("Início do material (se houver um sumário, ele lista os tópicos):\n" + envelopar(inicio))
    if titulos:
        # Mesmo caminho dos trechos da busca: arquivo e texto passam pela máscara de dados pessoais.
        trechos = [material.paraTrecho(t["titulo"], t) for t in titulos]
        partes.append("Títulos de página, em ordem (podem ter ruído):\n" + envelopar(trechos))
    return "\n\n".join(partes)


def registrar(servidor: FastMCP) -> None:
    servidor.tool(
        description="Busca trechos relevantes no material de estudo do usuário e retorna os trechos envelopados com arquivo e página."
    )(buscarNoMaterial)
    servidor.tool(
        description=(
            "Lista os tópicos do material de estudo escolhido (títulos de seção, em ordem, com arquivo e página). "
            "Use para perguntas sobre do que trata o material, quais os tópicos ou o sumário de uma aula ou apostila."
        )
    )(listarTopicosDoMaterial)
