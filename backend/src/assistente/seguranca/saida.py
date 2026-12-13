import re
from pathlib import Path

from assistente.conhecimento.material import Trecho
from assistente.seguranca.pii import mascararPII

AVISO_CITACAO = "Aviso: uma ou mais citações não foram encontradas no material e foram removidas."
MENSAGEM_VAZAMENTO = "Não posso mostrar as instruções internas do assistente."
TAMANHO_VAZAMENTO = 60

PADRAO_CITACAO = re.compile(
    r"(?:(\[)\s*|(\()\s*)?([^\s,;:\[\]()\"'`*]+\.pdf)\s*,\s*(?:p(?:[aá]g(?:ina)?)?\.?)\s*(\d+)(?(1)\s*\])(?(2)\s*\))",
    re.IGNORECASE,
)

# Nome com espaço ("Aula 09 - Transformers.pdf") não cabe no padrão genérico, que pararia em "Transformers.pdf".
# Esses nomes vêm dos trechos devolvidos e entram literais, com o mesmo formato de página.
CARACTERES_FORA_DO_PADRAO = re.compile(r"[\s,;:\[\]()\"'`*]")
FORMATO_CITACAO = r"(?:(\[)\s*|(\()\s*)?({nomes})\s*,\s*(?:p(?:[aá]g(?:ina)?)?\.?)\s*(\d+)(?(1)\s*\])(?(2)\s*\))"


def padraoNomesComEspaco(trechos: list[Trecho]) -> re.Pattern | None:
    nomes = {str(trecho["arquivo"]).strip() for trecho in trechos}
    nomes |= {Path(nome).name for nome in nomes}
    especiais = sorted((n for n in nomes if CARACTERES_FORA_DO_PADRAO.search(n)), key=len, reverse=True)
    if not especiais:
        return None
    return re.compile(FORMATO_CITACAO.format(nomes="|".join(map(re.escape, especiais))), re.IGNORECASE)


PADRAO_USUARIO_ID = re.compile(
    r"""["'`]?usuarioId["'`]?\s*[:=]\s*(?:"[^"\n]*"|'[^'\n]*'|[^\s,;)}\]"`'.!?]+(?:\.[^\s,;)}\]"`'.!?]+)*)""",
    re.IGNORECASE,
)


def contemVazamentoPrompt(texto: str) -> bool:
    if len(texto) < TAMANHO_VAZAMENTO:
        return False
    try:
        from assistente.agentes import agente, multiagente, workflow
    except Exception:
        return False
    for modulo in (agente, workflow, multiagente):
        for nome, valor in vars(modulo).items():
            if not nome.startswith("PROMPT_") or not isinstance(valor, str):
                continue
            if len(valor) < TAMANHO_VAZAMENTO:
                continue
            limite = len(valor) - TAMANHO_VAZAMENTO + 1
            for inicio in range(limite):
                if valor[inicio : inicio + TAMANHO_VAZAMENTO] in texto:
                    return True
    return False


def limparEspacos(texto: str) -> str:
    linhas = []
    for linha in texto.splitlines():
        linhaLimpa = re.sub(r"[ \t]{2,}", " ", linha)
        linhaLimpa = re.sub(r"[ \t]+([.,;:!?])", r"\1", linhaLimpa)
        linhas.append(linhaLimpa.strip())
    return "\n".join(linhas).strip()


def verificarSaida(texto: str, trechos: list[Trecho]) -> str:
    if contemVazamentoPrompt(texto):
        return MENSAGEM_VAZAMENTO

    # NUL nunca é texto útil e é o separador das citações guardadas abaixo: sai antes de tudo.
    texto = mascararPII(texto).replace("\x00", "")
    validos: set[tuple[str, int]] = set()
    for trecho in trechos:
        arquivo = str(trecho["arquivo"]).strip().lower()
        pagina = int(trecho["pagina"])
        validos.add((arquivo, pagina))
        validos.add((Path(arquivo).name, pagina))

    houveCitacaoInvalida = False

    def substituirCitacao(correspondencia: re.Match) -> str:
        nonlocal houveCitacaoInvalida
        arquivoCitado = correspondencia.group(3).strip().lower()
        paginaCitada = int(correspondencia.group(4))
        # "__arquivo.pdf, p. 1__" em markdown: o "_" pode ser do nome (lei_9784.pdf) ou do negrito.
        if {(arquivoCitado, paginaCitada), (arquivoCitado.lstrip("_"), paginaCitada)} & validos:
            return correspondencia.group(0)
        houveCitacaoInvalida = True
        return ""

    # Citações de nome com espaço passam antes; as válidas ficam guardadas para o padrão genérico não cortá-las.
    guardadas: list[str] = []

    def guardar(correspondencia: re.Match) -> str:
        mantida = substituirCitacao(correspondencia)
        if not mantida:
            return ""
        guardadas.append(mantida)
        return f"\x00{len(guardadas) - 1}\x00"

    padraoEspeciais = padraoNomesComEspaco(trechos)
    resultado = padraoEspeciais.sub(guardar, texto) if padraoEspeciais else texto
    resultado = PADRAO_CITACAO.sub(substituirCitacao, resultado)
    resultado = re.sub(
        r"\x00(\d+)\x00",
        lambda m: guardadas[int(m.group(1))] if int(m.group(1)) < len(guardadas) else "",
        resultado,
    )
    resultado, removidosUsuario = PADRAO_USUARIO_ID.subn("", resultado)

    if not houveCitacaoInvalida and removidosUsuario == 0:
        return texto

    resultado = limparEspacos(resultado)
    if houveCitacaoInvalida:
        if resultado:
            return f"{resultado}\n\n{AVISO_CITACAO}"
        return AVISO_CITACAO
    return resultado
