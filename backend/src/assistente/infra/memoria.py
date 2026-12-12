from pathlib import Path

import aiosqlite
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from assistente.infra.config import PASTA_DADOS

ARQUIVO_CONVERSAS = PASTA_DADOS / "conversas.db"


def criarConexao() -> aiosqlite.Connection:
    caminho = Path(ARQUIVO_CONVERSAS)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    conexao = aiosqlite.connect(caminho)
    conexao._thread.daemon = True
    return conexao


async def garantirTabelaConversas(conexao: aiosqlite.Connection) -> None:
    await conexao.execute(
        """
        CREATE TABLE IF NOT EXISTS conversas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuarioId TEXT NOT NULL,
            conversaId TEXT NOT NULL,
            UNIQUE(usuarioId, conversaId)
        )
        """
    )


async def abrirMemoria() -> AsyncSqliteSaver:
    conexao = await criarConexao()
    memoria = AsyncSqliteSaver(conexao)
    await memoria.setup()
    return memoria


async def registrarConversa(usuarioId: str, conversaId: str) -> None:
    async with criarConexao() as conexao:
        await garantirTabelaConversas(conexao)
        await conexao.execute(
            "INSERT OR IGNORE INTO conversas (usuarioId, conversaId) VALUES (?, ?)",
            (usuarioId, conversaId),
        )
        await conexao.commit()


async def listarConversas(usuarioId: str) -> list[str]:
    async with criarConexao() as conexao:
        await garantirTabelaConversas(conexao)
        async with conexao.execute(
            "SELECT conversaId FROM conversas WHERE usuarioId = ? ORDER BY id DESC",
            (usuarioId,),
        ) as cursor:
            linhas = await cursor.fetchall()
        return [linha[0] for linha in linhas]


async def lerHistorico(checkpointer, conversaId: str) -> list:
    tupla = await checkpointer.aget_tuple({"configurable": {"thread_id": conversaId}})
    if tupla is None:
        return []
    return list(tupla.checkpoint.get("channel_values", {}).get("mensagens", []))
