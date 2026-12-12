"""Perfil de estudo e plano salvo do estudante, em `DATA_DIR/estudo.db`, sempre filtrados por `usuarioId`."""

import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path
from typing import Annotated

from pydantic import BaseModel, Field, field_validator

from assistente.estudo.cronograma import DIAS_PADRAO, Duracoes, Objetivo
from assistente.infra import config

ARQUIVO_BANCO = config.PASTA_DADOS / "estudo.db"


class Perfil(BaseModel):
    horasSemana: int = Field(default=10, ge=1, le=60)
    objetivo: Objetivo = "prova"
    duracoes: Duracoes = Field(default_factory=Duracoes)
    dataProva: date | None = None
    dificuldades: str = Field(default="", max_length=300)
    # Texto livre de como quer o plano ("mais questões, resumo só às vezes..."); o modelo traduz em preferências.
    observacoes: str = Field(default="", max_length=500)
    # Dias da semana de estudo (0 = segunda ... 6 = domingo); os outros são folga.
    diasEstudo: list[Annotated[int, Field(ge=0, le=6)]] = Field(
        default_factory=lambda: list(DIAS_PADRAO), min_length=1, max_length=7
    )

    @field_validator("dificuldades", "observacoes", mode="before")
    @classmethod
    def aparar(cls, valor):
        return valor.strip() if isinstance(valor, str) else valor

    @field_validator("diasEstudo")
    @classmethod
    def ordenarDias(cls, dias: list[int]) -> list[int]:
        return sorted(set(dias))


def abrirBanco() -> sqlite3.Connection:
    caminho = Path(ARQUIVO_BANCO)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    conexao = sqlite3.connect(caminho)
    conexao.execute("CREATE TABLE IF NOT EXISTS perfis (usuarioId TEXT PRIMARY KEY, dados TEXT NOT NULL)")
    conexao.execute("CREATE TABLE IF NOT EXISTS planos (usuarioId TEXT PRIMARY KEY, dados TEXT NOT NULL)")
    return conexao


def ler(tabela: str, usuarioId: str) -> str | None:
    with closing(abrirBanco()) as conexao:
        linha = conexao.execute(f"SELECT dados FROM {tabela} WHERE usuarioId = ?", (usuarioId,)).fetchone()  # noqa: S608
    return linha[0] if linha else None


def gravar(tabela: str, usuarioId: str, dados: str) -> None:
    with closing(abrirBanco()) as conexao, conexao:
        conexao.execute(
            f"INSERT INTO {tabela} (usuarioId, dados) VALUES (?, ?) "  # noqa: S608
            "ON CONFLICT(usuarioId) DO UPDATE SET dados = excluded.dados",
            (usuarioId, dados),
        )


def carregarPerfil(usuarioId: str) -> Perfil:
    dados = ler("perfis", usuarioId)
    if not dados:
        return Perfil()
    try:
        return Perfil.model_validate_json(dados)
    except ValueError:
        return Perfil()


def salvarPerfil(usuarioId: str, perfil: Perfil) -> Perfil:
    gravar("perfis", usuarioId, perfil.model_dump_json())
    return perfil


def lerPlanoSalvo(usuarioId: str) -> str | None:
    return ler("planos", usuarioId)


def gravarPlano(usuarioId: str, dados: str) -> None:
    gravar("planos", usuarioId, dados)
