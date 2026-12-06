from datetime import date


def registrarResposta(usuarioId: str, topico: str, acertou: bool, dia: date) -> None:
    return None


def desempenhoPorTopico(usuarioId: str) -> list[dict]:
    return [
        {
            "topico": "Princípios Fundamentais",
            "acertos": 4,
            "total": 5,
            "taxa": 0.8,
        },
        {
            "topico": "Direitos e Garantias Fundamentais",
            "acertos": 3,
            "total": 5,
            "taxa": 0.6,
        },
    ]


def revisoesPendentes(usuarioId: str, dia: date) -> list[dict]:
    return [
        {
            "topico": "Direitos e Garantias Fundamentais",
            "dia": dia.isoformat(),
        }
    ]


def apagarProgresso(usuarioId: str) -> int:
    return 2
