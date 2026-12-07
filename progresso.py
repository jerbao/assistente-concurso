import sqlite3
import tempfile
from datetime import date, timedelta
from pathlib import Path

PASTA_DADOS = Path(__file__).parent / "dados"
ARQUIVO_BANCO = PASTA_DADOS / "estudo.db"
INTERVALOS_REVISAO = (1, 3, 7, 15)


def abrirBanco() -> sqlite3.Connection:
    caminho = Path(ARQUIVO_BANCO)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    conexao = sqlite3.connect(caminho)
    conexao.execute(
        """
        CREATE TABLE IF NOT EXISTS respostas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuarioId TEXT NOT NULL,
            topico TEXT NOT NULL,
            acertou INTEGER NOT NULL,
            dia TEXT NOT NULL
        )
        """
    )
    conexao.execute(
        """
        CREATE TABLE IF NOT EXISTS revisoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuarioId TEXT NOT NULL,
            topico TEXT NOT NULL,
            dia TEXT NOT NULL,
            feita INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    conexao.commit()
    return conexao


def registrarResposta(usuarioId: str, topico: str, acertou: bool, dia: date) -> None:
    diaTexto = dia.isoformat()
    conexao = abrirBanco()
    try:
        with conexao:
            conexao.execute(
                "INSERT INTO respostas (usuarioId, topico, acertou, dia) VALUES (?, ?, ?, ?)",
                (usuarioId, topico, int(bool(acertou)), diaTexto),
            )
            if acertou:
                conexao.execute(
                    "UPDATE revisoes SET feita = 1 WHERE usuarioId = ? AND topico = ? AND feita = 0 AND dia <= ?",
                    (usuarioId, topico, diaTexto),
                )
            else:
                revisoes = [
                    (usuarioId, topico, (dia + timedelta(days=deslocamento)).isoformat())
                    for deslocamento in INTERVALOS_REVISAO
                ]
                conexao.executemany(
                    "INSERT INTO revisoes (usuarioId, topico, dia, feita) VALUES (?, ?, ?, 0)",
                    revisoes,
                )
    finally:
        conexao.close()


def desempenhoPorTopico(usuarioId: str) -> list[dict]:
    conexao = abrirBanco()
    try:
        linhas = conexao.execute(
            """
            SELECT topico, SUM(acertou), COUNT(*)
            FROM respostas
            WHERE usuarioId = ?
            GROUP BY topico
            ORDER BY topico
            """,
            (usuarioId,),
        ).fetchall()
        return [
            {
                "topico": topico,
                "acertos": acertos,
                "total": total,
                "taxa": round(acertos / total, 2),
            }
            for topico, acertos, total in linhas
        ]
    finally:
        conexao.close()


def revisoesPendentes(usuarioId: str, dia: date) -> list[dict]:
    conexao = abrirBanco()
    try:
        linhas = conexao.execute(
            """
            SELECT DISTINCT topico, dia
            FROM revisoes
            WHERE usuarioId = ? AND feita = 0 AND dia <= ?
            ORDER BY dia, topico
            """,
            (usuarioId, dia.isoformat()),
        ).fetchall()
        return [
            {"topico": topico, "dia": date.fromisoformat(diaTexto)}
            for topico, diaTexto in linhas
        ]
    finally:
        conexao.close()


def apagarProgresso(usuarioId: str) -> int:
    conexao = abrirBanco()
    try:
        with conexao:
            cursorRespostas = conexao.execute(
                "DELETE FROM respostas WHERE usuarioId = ?",
                (usuarioId,),
            )
            cursorRevisoes = conexao.execute(
                "DELETE FROM revisoes WHERE usuarioId = ?",
                (usuarioId,),
            )
            return cursorRespostas.rowcount + cursorRevisoes.rowcount
    finally:
        conexao.close()


if __name__ == "__main__":
    caminhoOriginal = ARQUIVO_BANCO
    try:
        with tempfile.TemporaryDirectory() as pastaTemp:
            ARQUIVO_BANCO = Path(pastaTemp) / "teste.db"
            diaBase = date(2026, 3, 1)

            registrarResposta("alice", "listas", False, diaBase)
            assert revisoesPendentes("alice", diaBase) == []
            assert revisoesPendentes("alice", diaBase + timedelta(days=7)) == [
                {"topico": "listas", "dia": diaBase + timedelta(days=1)},
                {"topico": "listas", "dia": diaBase + timedelta(days=3)},
                {"topico": "listas", "dia": diaBase + timedelta(days=7)},
            ]
            assert revisoesPendentes("alice", diaBase + timedelta(days=20)) == [
                {"topico": "listas", "dia": diaBase + timedelta(days=1)},
                {"topico": "listas", "dia": diaBase + timedelta(days=3)},
                {"topico": "listas", "dia": diaBase + timedelta(days=7)},
                {"topico": "listas", "dia": diaBase + timedelta(days=15)},
            ]

            registrarResposta("alice", "listas", True, diaBase + timedelta(days=5))
            assert revisoesPendentes("alice", diaBase + timedelta(days=20)) == [
                {"topico": "listas", "dia": diaBase + timedelta(days=7)},
                {"topico": "listas", "dia": diaBase + timedelta(days=15)},
            ]

            registrarResposta("alice", "listas", True, diaBase + timedelta(days=7))
            assert revisoesPendentes("alice", diaBase + timedelta(days=20)) == [
                {"topico": "listas", "dia": diaBase + timedelta(days=15)},
            ]

            registrarResposta("alice", "grafos", True, diaBase)
            assert desempenhoPorTopico("alice") == [
                {"topico": "grafos", "acertos": 1, "total": 1, "taxa": 1.0},
                {"topico": "listas", "acertos": 2, "total": 3, "taxa": 0.67},
            ]

            registrarResposta("bob", "listas", False, diaBase)
            assert len(revisoesPendentes("bob", diaBase + timedelta(days=15))) == 4
            assert desempenhoPorTopico("bob") == [
                {"topico": "listas", "acertos": 0, "total": 1, "taxa": 0.0},
            ]
            assert len(revisoesPendentes("alice", diaBase + timedelta(days=20))) == 1

            totalApagado = apagarProgresso("alice")
            assert totalApagado == 8
            assert desempenhoPorTopico("alice") == []
            assert revisoesPendentes("alice", diaBase + timedelta(days=30)) == []
            assert apagarProgresso("alice") == 0

            assert len(revisoesPendentes("bob", diaBase + timedelta(days=15))) == 4
            assert apagarProgresso("bob") == 5
            assert desempenhoPorTopico("bob") == []
    finally:
        ARQUIVO_BANCO = caminhoOriginal

    print("progresso ok")
