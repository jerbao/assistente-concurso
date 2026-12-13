"""Questões feitas no chat com gabarito oculto: o gabarito fica no servidor e a correção é feita em código.

Fica em `DATA_DIR/estudo.db`, sempre filtrado por `usuarioId`. Cada questão é corrigida uma vez só.
"""

import json
import sqlite3
import uuid
from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path

from pydantic import BaseModel

from assistente.estudo import progresso
from assistente.infra import config

ARQUIVO_BANCO = config.PASTA_DADOS / "estudo.db"


class ErroGabarito(ValueError):
    """Pedido inválido: questão inexistente, de outro usuário, já corrigida ou alternativa fora da lista."""


class QuestaoRegistrada(BaseModel):
    questaoId: str
    enunciado: str
    alternativas: list[str]


class CorrecaoChat(BaseModel):
    questaoId: str
    resposta: int
    acertou: bool
    gabarito: int
    explicacao: str
    fonte: str


def abrirBanco() -> sqlite3.Connection:
    caminho = Path(ARQUIVO_BANCO)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    conexao = sqlite3.connect(caminho)
    conexao.execute(
        """
        CREATE TABLE IF NOT EXISTS questoes_chat (
            id TEXT PRIMARY KEY,
            usuarioId TEXT NOT NULL,
            topico TEXT NOT NULL,
            enunciado TEXT NOT NULL,
            alternativas TEXT NOT NULL,
            gabarito INTEGER NOT NULL,
            explicacao TEXT NOT NULL,
            fonte TEXT NOT NULL,
            criadaEm TEXT NOT NULL,
            resposta INTEGER,
            respondidaEm TEXT
        )
        """
    )
    return conexao


def registrarQuestao(
    usuarioId: str, topico: str, enunciado: str, alternativas: list[str], gabarito: int, explicacao: str, fonte: str
) -> QuestaoRegistrada:
    alternativas = [a.strip() for a in alternativas]
    if not topico.strip() or not enunciado.strip():
        raise ErroGabarito("A questão precisa de tópico e enunciado.")
    if len(alternativas) < 2 or not all(alternativas):
        raise ErroGabarito("A questão precisa de pelo menos duas alternativas preenchidas.")
    if not 0 <= gabarito < len(alternativas):
        raise ErroGabarito("O gabarito precisa apontar para uma das alternativas.")
    questaoId = uuid.uuid4().hex
    with closing(abrirBanco()) as conexao, conexao:
        conexao.execute(
            "INSERT INTO questoes_chat (id, usuarioId, topico, enunciado, alternativas, gabarito, explicacao, fonte,"
            " criadaEm) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                questaoId,
                usuarioId,
                topico.strip(),
                enunciado.strip(),
                json.dumps(alternativas, ensure_ascii=False),
                gabarito,
                explicacao.strip(),
                fonte.strip(),
                datetime.now(timezone.utc).isoformat(),
            ),
        )
    return QuestaoRegistrada(questaoId=questaoId, enunciado=enunciado.strip(), alternativas=alternativas)


def corrigirResposta(usuarioId: str, questaoId: str, resposta: int, dia: date | None = None) -> CorrecaoChat:
    with closing(abrirBanco()) as conexao, conexao:
        linha = conexao.execute(
            "SELECT topico, alternativas, gabarito, explicacao, fonte, resposta FROM questoes_chat"
            " WHERE id = ? AND usuarioId = ?",
            (questaoId, usuarioId),
        ).fetchone()
        # Questão de outro usuário responde igual à inexistente: não confirma que o id existe.
        if linha is None:
            raise ErroGabarito("Questão não encontrada.")
        topico, alternativas, gabarito, explicacao, fonte, respondida = linha
        if respondida is not None:
            raise ErroGabarito("Esta questão já foi corrigida.")
        if not 0 <= resposta < len(json.loads(alternativas)):
            raise ErroGabarito("Alternativa inexistente.")
        cursor = conexao.execute(
            "UPDATE questoes_chat SET resposta = ?, respondidaEm = ? WHERE id = ? AND usuarioId = ? AND resposta IS NULL",
            (resposta, datetime.now(timezone.utc).isoformat(), questaoId, usuarioId),
        )
        if cursor.rowcount == 0:
            raise ErroGabarito("Esta questão já foi corrigida.")
    acertou = resposta == gabarito
    try:
        progresso.registrarResposta(usuarioId, topico, acertou, dia or date.today())
    except Exception:
        # Sem o progresso, a questão volta a ficar em branco para a correção poder ser refeita.
        with closing(abrirBanco()) as conexao, conexao:
            conexao.execute(
                "UPDATE questoes_chat SET resposta = NULL, respondidaEm = NULL WHERE id = ? AND usuarioId = ?",
                (questaoId, usuarioId),
            )
        raise
    return CorrecaoChat(
        questaoId=questaoId, resposta=resposta, acertou=acertou, gabarito=gabarito, explicacao=explicacao, fonte=fonte
    )
