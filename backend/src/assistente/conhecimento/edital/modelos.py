from datetime import date
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

MAX_DISCIPLINAS = 100
MAX_TOPICOS = 200
MAX_TAMANHO_TOPICO = 500

Topico = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_TAMANHO_TOPICO)]
Nome = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
NomeCargo = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]


class ErroExtracao(ValueError):
    """Edital que não pôde ser lido ou extraído; a mensagem é segura para o usuário."""


class Disciplina(BaseModel):
    nome: Nome
    topicos: list[Topico] = Field(default_factory=list, max_length=MAX_TOPICOS)
    questoes: int | None = Field(default=None, ge=0, le=500)
    modulo: str | None = Field(default=None, max_length=200)


class Modulo(BaseModel):
    nome: Nome
    questoes: int | None = Field(default=None, ge=0, le=1000)


class Edital(BaseModel):
    banca: Nome
    cargo: NomeCargo
    dataProva: date | None = None
    disciplinas: list[Disciplina] = Field(min_length=1, max_length=MAX_DISCIPLINAS)
    orgao: str | None = Field(default=None, max_length=300)
    formatoQuestoes: str | None = Field(default=None, max_length=300)
    totalQuestoes: int | None = Field(default=None, ge=0, le=1000)
    modulos: list[Modulo] = Field(default_factory=list, max_length=20)


class ResumoEdital(BaseModel):
    banca: str | None = None
    orgao: str | None = None
    dataProva: date | None = None
    cargos: list[str]


class ResultadoExtracao(BaseModel):
    edital: Edital
    avisos: list[str] = Field(default_factory=list)
