import aiosqlite
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver


async def abrirMemoria() -> AsyncSqliteSaver:
    conexao = await aiosqlite.connect(":memory:")
    memoria = AsyncSqliteSaver(conexao)
    await memoria.setup()
    return memoria
