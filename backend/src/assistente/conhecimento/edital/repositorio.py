import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from assistente.conhecimento.edital.modelos import Edital
from assistente.infra import config

ARQUIVO_BANCO = config.PASTA_DADOS / "estudo.db"


def abrirBanco() -> sqlite3.Connection:
    caminho = Path(ARQUIVO_BANCO)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    conexao = sqlite3.connect(caminho)
    conexao.execute(
        """
        CREATE TABLE IF NOT EXISTS editais (
            usuarioId TEXT PRIMARY KEY,
            dados TEXT NOT NULL,
            atualizadoEm TEXT NOT NULL
        )
        """
    )
    conexao.execute(
        """
        CREATE TABLE IF NOT EXISTS rascunhos_edital (
            usuarioId TEXT PRIMARY KEY,
            paginas TEXT NOT NULL,
            criadoEm TEXT NOT NULL
        )
        """
    )
    return conexao


def agora() -> str:
    return datetime.now(timezone.utc).isoformat()


def salvarEdital(usuarioId: str, edital: Edital) -> None:
    with closing(abrirBanco()) as conexao, conexao:
        conexao.execute(
            "INSERT OR REPLACE INTO editais (usuarioId, dados, atualizadoEm) VALUES (?, ?, ?)",
            (usuarioId, edital.model_dump_json(), agora()),
        )
        conexao.execute("DELETE FROM rascunhos_edital WHERE usuarioId = ?", (usuarioId,))


def carregarEdital(usuarioId: str) -> Edital | None:
    with closing(abrirBanco()) as conexao:
        linha = conexao.execute("SELECT dados FROM editais WHERE usuarioId = ?", (usuarioId,)).fetchone()
    return Edital.model_validate_json(linha[0]) if linha else None


def apagarEdital(usuarioId: str) -> bool:
    with closing(abrirBanco()) as conexao, conexao:
        cursor = conexao.execute("DELETE FROM editais WHERE usuarioId = ?", (usuarioId,))
        return cursor.rowcount > 0


def salvarRascunho(usuarioId: str, paginas: list[str]) -> None:
    with closing(abrirBanco()) as conexao, conexao:
        conexao.execute(
            "INSERT OR REPLACE INTO rascunhos_edital (usuarioId, paginas, criadoEm) VALUES (?, ?, ?)",
            (usuarioId, json.dumps(paginas, ensure_ascii=False), agora()),
        )


def carregarRascunho(usuarioId: str) -> list[str] | None:
    with closing(abrirBanco()) as conexao:
        linha = conexao.execute("SELECT paginas FROM rascunhos_edital WHERE usuarioId = ?", (usuarioId,)).fetchone()
    return json.loads(linha[0]) if linha else None


def apagarRascunho(usuarioId: str) -> None:
    with closing(abrirBanco()) as conexao, conexao:
        conexao.execute("DELETE FROM rascunhos_edital WHERE usuarioId = ?", (usuarioId,))
