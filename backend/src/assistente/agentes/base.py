import asyncio
import json
import re
from dataclasses import dataclass, field, replace
from pathlib import Path

from langchain_core.messages import AIMessage, BaseMessage, ToolMessage
from pydantic import ValidationError

from assistente.conhecimento import material
from assistente.conhecimento.material import Trecho
from assistente.estudo.resumos import Resumo
from assistente.infra import memoria
from assistente.seguranca import saida
from assistente.seguranca.aprovacao import RECUSA_ACAO


@dataclass
class Resposta:
    texto: str
    ferramentas: list[str] = field(default_factory=list)
    agentes: list[str] = field(default_factory=list)
    aprovacaoPendente: dict | None = None
    bloqueio: str | None = None
    # Atalhos para o que a conversa criou (hoje: cadernos), mostrados como cards no chat.
    cartoes: list[dict] = field(default_factory=list)
    # De onde veio a informação: {origem, arquivo, pagina, artigo, url}. Só o que o texto cita.
    fontes: list[dict] = field(default_factory=list)
    # Erros das ferramentas de criação no turno; viram o texto final (fora da API).
    falhas: list[str] = field(default_factory=list)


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
FERRAMENTA_RESUMO = "criarResumo"
FERRAMENTA_PLANO = "criarPlano"
# Ferramentas que criam algo na tela: o resultado vira cartão e cada uma roda no máximo uma vez por turno.
FERRAMENTAS_COM_CARTAO = (FERRAMENTA_CADERNO, FERRAMENTA_RESUMO, FERRAMENTA_PLANO)
PADRAO_ID = re.compile(r"^[0-9a-f]{32}$")
TITULO_PLANO = "Plano de estudos"


def idValido(valor) -> bool:
    return isinstance(valor, str) and bool(PADRAO_ID.fullmatch(valor))


def cartaoCaderno(caderno) -> dict | None:
    if not isinstance(caderno, dict):
        return None
    identificador, nome, total = caderno.get("id"), caderno.get("nome"), caderno.get("total")
    if not idValido(identificador) or not isinstance(nome, str) or not isinstance(total, int):
        return None
    return {"tipo": "caderno", "id": identificador, "titulo": nome, "total": total}


def cartaoResumo(dados) -> dict | None:
    try:
        resumo = Resumo.model_validate(dados)
    except ValidationError:
        return None
    if not idValido(resumo.id):
        return None
    return {
        "tipo": "resumo",
        "id": resumo.id,
        "titulo": resumo.titulo,
        "total": len(resumo.secoes),
        "resumo": resumo.model_dump(mode="json"),
    }


def cartaoPlano(plano) -> dict | None:
    if not isinstance(plano, dict) or not idValido(plano.get("id")) or not isinstance(plano.get("dias"), int):
        return None
    prioridades = [p for p in plano.get("prioridades") or [] if isinstance(p, str)]
    return {
        "tipo": "plano",
        "id": plano["id"],
        "titulo": TITULO_PLANO,
        "total": plano["dias"],
        "prioridades": prioridades,
    }


def cartaoDoResultado(texto: str) -> dict | None:
    """Cartão do que criarCaderno, criarResumo ou criarPlano devolveu; texto de erro não vira cartão."""
    try:
        dados = json.loads(texto)
    except (TypeError, ValueError):
        return None
    if not isinstance(dados, dict):
        return None
    if "caderno" in dados:
        return cartaoCaderno(dados["caderno"])
    if "resumo" in dados:
        return cartaoResumo(dados["resumo"])
    if "plano" in dados:
        return cartaoPlano(dados["plano"])
    return None


def extrairCartoes(mensagens: list[BaseMessage]) -> list[dict]:
    cartoes: list[dict] = []
    for mensagem in mensagens:
        if isinstance(mensagem, ToolMessage) and mensagem.name in FERRAMENTAS_COM_CARTAO:
            cartao = cartaoDoResultado(extrairTexto(mensagem.content))
            if cartao and cartao not in cartoes:
                cartoes.append(cartao)
    return cartoes


def extrairFalhasCriacao(mensagens: list[BaseMessage]) -> list[str]:
    """O que criarCaderno, criarResumo ou criarPlano devolveu quando não criou nada (fora a recusa do estudante).

    O modelo às vezes diz "criei" mesmo com o erro na mão; o erro da ferramenta é o que vale.
    """
    falhas: list[str] = []
    for mensagem in mensagens:
        if not isinstance(mensagem, ToolMessage) or mensagem.name not in FERRAMENTAS_COM_CARTAO:
            continue
        texto = extrairTexto(mensagem.content).strip()
        if texto and texto != RECUSA_ACAO and cartaoDoResultado(texto) is None and texto not in falhas:
            falhas.append(texto)
    return falhas


def fraseDoCartao(cartao: dict) -> str:
    if cartao["tipo"] == "resumo":
        return f"Pronto! Fiz o resumo **{cartao['titulo']}** com {cartao['total']} seções."
    if cartao["tipo"] == "plano":
        prioridades = cartao.get("prioridades") or []
        foco = f" Prioridades: {', '.join(prioridades)}." if prioridades else ""
        return f"Pronto! Montei seu plano de estudos com {cartao['total']} dias de estudo.{foco}"
    return f"Pronto! Criei o caderno **{cartao['titulo']}** com {cartao['total']} questões."


def concluirAprovacao(resposta: Resposta) -> Resposta:
    """Algo criado: o texto sai do card, não do modelo, que só conhece a configuração que ele propôs
    e não a que o estudante ajustou no formulário ("você pediu 10, mas gerei 2"), nem reescreve o resumo."""
    if not (resposta.cartoes or resposta.falhas) or resposta.aprovacaoPendente:
        return resposta
    return replace(resposta, texto=" ".join([*(fraseDoCartao(c) for c in resposta.cartoes), *resposta.falhas]))


def valorRetomada(aprovado: bool, argumentos: dict | None) -> bool | dict:
    """O que volta para o interrupt: só o sim/não, ou o sim com a configuração editada."""
    if aprovado and argumentos:
        return {"aprovado": True, "argumentos": argumentos}
    return aprovado


def textoAprovacao(aprovacao: dict) -> str:
    if aprovacao.get("ferramenta") == FERRAMENTA_CADERNO:
        return "Montei a configuração do caderno. Confira abaixo e confirme para eu gerar as questões."
    if aprovacao.get("ferramenta") == FERRAMENTA_PLANO:
        return "Vou montar um novo plano de estudos no lugar do atual. Confira abaixo e confirme para eu gerar."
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


def limitarCriacoes(resposta: BaseMessage, anteriores: list[BaseMessage]) -> BaseMessage:
    """No máximo um caderno, um resumo e um plano por turno."""
    for nome in FERRAMENTAS_COM_CARTAO:
        resposta = limitarChamada(resposta, nome, anteriores)
    return resposta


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


PADRAO_ARTIGO = re.compile(r"^\s*Art\.?\s*(\d+(?:\s?[º°o])?(?:-[A-Z])?)", re.MULTILINE)
PADRAO_LINK = re.compile(r"https?://[^\s\[\]()<>\"'`]+")
PADRAO_LINK_WEB = re.compile(r"\[web:\s*(https?://[^\s\]]+)\]")
FERRAMENTA_WEB = "pesquisarWeb"
PONTUACAO_FINAL = ".,;:!?*_"


def linksDaBusca(texto: str) -> list[str]:
    """Links que a busca na web devolveu; só eles podem virar fonte."""
    return list(dict.fromkeys(PADRAO_LINK_WEB.findall(texto)))


def extrairLinks(mensagens: list[BaseMessage]) -> list[str]:
    links: list[str] = []
    for mensagem in mensagens:
        if isinstance(mensagem, ToolMessage) and mensagem.name == FERRAMENTA_WEB:
            links += linksDaBusca(extrairTexto(mensagem.content))
    return list(dict.fromkeys(links))


def fonte(origem: str, arquivo: str | None = None, pagina: int | None = None, artigo=None, url=None) -> dict:
    return {"origem": origem, "arquivo": arquivo, "pagina": pagina, "artigo": artigo, "url": url}


def citacoesNoTexto(texto: str, trechos: list[Trecho]) -> dict[tuple[str, int], list[Trecho]]:
    """(arquivo, página) citados no texto e sustentados por algum trecho, na ordem em que aparecem."""
    if not trechos:
        return {}
    porNome: dict[str, str] = {}
    for trecho in trechos:
        nome = str(trecho["arquivo"]).strip()
        porNome[nome.lower()] = nome
        porNome.setdefault(Path(nome).name.lower(), nome)
    nomes = "|".join(map(re.escape, sorted(porNome, key=len, reverse=True)))
    citadas: dict[tuple[str, int], list[Trecho]] = {}
    for citacao in re.finditer(saida.FORMATO_CITACAO.format(nomes=nomes), texto, re.IGNORECASE):
        arquivo = porNome[citacao.group(3).lower()]
        pagina = int(citacao.group(4))
        sustentam = [t for t in trechos if str(t["arquivo"]).strip() == arquivo and int(t["pagina"]) == pagina]
        if sustentam:
            citadas[(arquivo, pagina)] = sustentam
    return citadas


def artigoDosTrechos(trechos: list[Trecho]) -> str | None:
    """Artigo só quando os trechos da página apontam um único: com dois, não se sabe qual foi usado."""
    artigos = set()
    for trecho in trechos:
        encontrado = PADRAO_ARTIGO.search(trecho["texto"])
        if encontrado:
            artigos.add(encontrado.group(1).replace(" ", ""))
    return artigos.pop() if len(artigos) == 1 else None


def montarFontes(texto: str, trechos: list[Trecho], links: list[str], usuarioId: str) -> list[dict]:
    """Fontes que a resposta cita, com a origem de cada uma; `semFonte` quando não cita nenhuma."""
    citadas = citacoesNoTexto(texto, trechos)
    origens = material.origensDosArquivos(usuarioId, sorted({arquivo for arquivo, _ in citadas}))
    fontes = []
    for (arquivo, pagina), sustentam in citadas.items():
        origem, url = origens.get(arquivo, ("material", None))
        fontes.append(fonte(origem, arquivo, pagina, artigoDosTrechos(sustentam), url))
    conhecidos = {link.rstrip(PONTUACAO_FINAL) for link in links}
    urlsListadas = {f["url"] for f in fontes}
    for link in PADRAO_LINK.findall(texto):
        link = link.rstrip(PONTUACAO_FINAL)
        if link in conhecidos and link not in urlsListadas:
            urlsListadas.add(link)
            fontes.append(fonte("web", url=link))
    return fontes or [fonte("semFonte")]
