from datetime import date
from pathlib import Path

from pydantic import BaseModel


class Disciplina(BaseModel):
    nome: str
    topicos: list[str]


class Edital(BaseModel):
    banca: str
    cargo: str
    dataProva: date | None
    disciplinas: list[Disciplina]


EDITAL_EXEMPLO = Edital(
    banca="Cebraspe",
    cargo="Analista Judiciário",
    dataProva=date(2027, 3, 14),
    disciplinas=[
        Disciplina(
            nome="Direito Constitucional",
            topicos=["Princípios Fundamentais", "Direitos e Garantias Fundamentais"],
        ),
        Disciplina(
            nome="Direito Administrativo",
            topicos=["Atos Administrativos", "Licitações e Contratos"],
        ),
    ],
)


def extrairEdital(caminho: Path) -> Edital:
    return EDITAL_EXEMPLO.model_copy(deep=True)


def salvarEdital(usuarioId: str, edital: Edital) -> None:
    return None


def carregarEdital(usuarioId: str) -> Edital | None:
    return EDITAL_EXEMPLO.model_copy(deep=True)
