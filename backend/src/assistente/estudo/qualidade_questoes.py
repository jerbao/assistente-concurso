"""Ajustes e checagens de qualidade das questões, sem chamar modelo.

- Sorteia a posição da alternativa correta: sozinho, o modelo concentra o gabarito em A e B.
- Monta a resolução com as letras já na ordem final (o modelo comenta cada alternativa sem citar letra).
- Aponta vícios de prova: a certa bem mais longa que as erradas, enunciado que depende do material
  ("segundo o texto", "o profissional relatou") e pergunta sobre a lista do edital em vez do conteúdo.
"""

import random
import re
from dataclasses import dataclass

LETRAS = "ABCDEFGH"

# A certa é "longa demais" quando passa disso vezes a média das erradas e é a maior de todas.
RAZAO_MAXIMA_TAMANHO = 1.5

# Letra citada no texto: depois de sortear, a letra não vale mais.
CITA_LETRA = re.compile(r"\b(alternativas?|letras?|op[çc](?:ão|ões))\s+[A-H]\b|\b[A-H]\)", re.IGNORECASE)

# Alternativa que depende das outras ("todas as anteriores"): não pode mudar de lugar.
DEPENDE_DE_OUTRAS = re.compile(
    r"\b(todas|nenhuma)\s+(das|as)\s+(alternativas\s+)?(anteriores|acima)\b|\bambas\b|\bapenas\s+[A-H]\s+e\s+[A-H]\b",
    re.IGNORECASE,
)

# Enunciado que só faz sentido com a fonte na mão; a banca nunca escreve assim.
DEPENDE_DO_MATERIAL = re.compile(
    r"\b(segundo|conforme|de acordo com|com base n[oa]s?)\s+(o|a|os|as)?\s*"
    r"(material|texto|trecho|relato|autor|artigo|entrevista|profissional|fonte)\b"
    r"|\b(o|do|no|pelo)\s+(material|relato|profissional|entrevistado)\b",
    re.IGNORECASE,
)

# Pergunta sobre a lista de conteúdos (item 5 do programa...) e não sobre o assunto.
SOBRE_O_PROGRAMA = re.compile(
    r"conte[úu]do\s+program[áa]tico|\bitem\s+\d+\s+d[oa]\s+(programa|edital|conte[úu]do)", re.IGNORECASE
)


# O modelo costuma abrir o comentário com "Incorreta:"; a linha já diz "Errada.", então sai.
SITUACAO_REPETIDA = re.compile(r"^(?:(?:in)?corret[ao]|certa|errada)\s*[:.,;—–-]\s*", re.IGNORECASE)


@dataclass(frozen=True)
class Ordem:
    alternativas: list[str]
    gabarito: int
    comentarios: list[str]


def posicoesEquilibradas(quantidade: int, opcoes: int, sorteio: random.Random) -> list[int]:
    """Posição-alvo da correta em cada questão: todas as letras aparecem o mesmo tanto (±1), em ordem sorteada."""
    posicoes: list[int] = []
    while len(posicoes) < quantidade:
        rodada = list(range(opcoes))
        sorteio.shuffle(rodada)
        posicoes += rodada
    return posicoes[:quantidade]


def podeEmbaralhar(alternativas: list[str], textos: list[str]) -> bool:
    """Falso quando mudar a ordem estragaria a questão (alternativa que cita outra, texto que cita letra)."""
    if any(DEPENDE_DE_OUTRAS.search(a) for a in alternativas):
        return False
    return not any(CITA_LETRA.search(t) for t in textos if t)


def embaralhar(ordem: Ordem, alvo: int, sorteio: random.Random) -> Ordem:
    """Põe a correta na posição `alvo` e sorteia a ordem das erradas; os comentários acompanham."""
    total = len(ordem.alternativas)
    alvo = min(max(alvo, 0), total - 1)
    erradas = [i for i in range(total) if i != ordem.gabarito]
    sorteio.shuffle(erradas)
    indices = erradas[:alvo] + [ordem.gabarito] + erradas[alvo:]
    return Ordem(
        alternativas=[ordem.alternativas[i] for i in indices],
        gabarito=alvo,
        comentarios=[ordem.comentarios[i] for i in indices] if ordem.comentarios else [],
    )


def montarResolucao(explicacao: str, ordem: Ordem) -> str:
    """Explicação geral e, abaixo, uma linha por alternativa com a letra final."""
    linhas = [explicacao.strip()] if explicacao.strip() else []
    for i, comentario in enumerate(ordem.comentarios):
        situacao = "Correta" if i == ordem.gabarito else "Errada"
        texto = SITUACAO_REPETIDA.sub("", comentario.strip(), count=1)
        linhas.append(f"{LETRAS[i]}) {situacao}. {texto[:1].upper()}{texto[1:]}")
    return "\n".join(linhas)


def certaMaisLonga(alternativas: list[str], gabarito: int) -> bool:
    erradas = [len(a) for i, a in enumerate(alternativas) if i != gabarito]
    if not erradas:
        return False
    certa = len(alternativas[gabarito])
    return certa > max(erradas) and certa > RAZAO_MAXIMA_TAMANHO * (sum(erradas) / len(erradas))


def problemas(enunciado: str, alternativas: list[str], gabarito: int, multiplaEscolha: bool) -> list[str]:
    """Vícios que deixam a questão pior, mas não errada: ela vai para o fim da fila."""
    achados = []
    if multiplaEscolha and certaMaisLonga(alternativas, gabarito):
        achados.append("certaMaisLonga")
    if DEPENDE_DO_MATERIAL.search(enunciado):
        achados.append("dependeDoMaterial")
    if SOBRE_O_PROGRAMA.search(enunciado) or any(SOBRE_O_PROGRAMA.search(a) for a in alternativas):
        achados.append("sobreOPrograma")
    return achados


def alternativasRepetidas(alternativas: list[str]) -> bool:
    chaves = [" ".join(a.casefold().split()).strip(" .") for a in alternativas]
    return len(set(chaves)) != len(chaves)
