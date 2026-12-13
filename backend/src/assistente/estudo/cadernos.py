"""Cadernos de questões: uma configuração fixa (base, assunto, dificuldade, tipo) que acumula questões.

O aluno cria o caderno, resolve, volta depois, gera mais questões na mesma configuração e acompanha o
desempenho do caderno. Tudo fica em `DATA_DIR/estudo.db`, sempre filtrado por `usuarioId`.
A correção é feita aqui (o gabarito está no banco); cada questão só pode ser respondida uma vez.
"""

import json
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from assistente.estudo.questoes import TAMANHO_MAXIMO_ASSUNTO, Dificuldade, Questao, TipoQuestao, resumoAssunto
from assistente.infra import config

ARQUIVO_BANCO = config.PASTA_DADOS / "estudo.db"
LIMITE_QUESTOES_CADERNO = 200
TAMANHO_MAXIMO_COMENTARIO = 1000

Avaliacao = Literal["gostei", "naoGostei"]
MotivoReporte = Literal["gabaritoErrado", "enunciadoConfuso", "foraDoTopico", "fonteNaoConfere", "outro"]


class ErroCaderno(ValueError):
    """Pedido inválido sobre um caderno (questão já respondida, alternativa inexistente...)."""


class ConfiguracaoCaderno(BaseModel):
    assunto: str = Field(min_length=1, max_length=TAMANHO_MAXIMO_ASSUNTO)
    dificuldade: Dificuldade = "medio"
    tipo: TipoQuestao = "multiplaEscolha"
    # None = todo o material; lista = só esses PDFs (mesma regra do Escopo).
    materiais: list[str] | None = None
    usarEdital: bool = True


class QuestaoCaderno(Questao):
    # Ficam vazios na resposta da API até o aluno responder (gabarito) ou pedir (dica e resolução).
    gabarito: int | None
    dica: str | None = None
    resolucao: str | None = None
    resposta: int | None = None
    acertou: bool | None = None
    respondidaEm: str | None = None
    avaliacao: Avaliacao | None = None
    reportada: bool = False


class Reporte(BaseModel):
    motivo: MotivoReporte
    comentario: str = Field(default="", max_length=TAMANHO_MAXIMO_COMENTARIO)


class ResumoCaderno(BaseModel):
    id: str
    nome: str
    configuracao: ConfiguracaoCaderno
    banca: str | None = None
    criadoEm: str
    atualizadoEm: str
    total: int = 0
    respondidas: int = 0
    acertos: int = 0


class Caderno(ResumoCaderno):
    questoes: list[QuestaoCaderno] = Field(default_factory=list)


class Correcao(BaseModel):
    questaoId: str
    resposta: int
    gabarito: int
    acertou: bool


def abrirBanco() -> sqlite3.Connection:
    caminho = Path(ARQUIVO_BANCO)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    conexao = sqlite3.connect(caminho)
    conexao.execute(
        """
        CREATE TABLE IF NOT EXISTS cadernos (
            id TEXT PRIMARY KEY,
            usuarioId TEXT NOT NULL,
            nome TEXT NOT NULL,
            configuracao TEXT NOT NULL,
            banca TEXT,
            criadoEm TEXT NOT NULL,
            atualizadoEm TEXT NOT NULL
        )
        """
    )
    conexao.execute(
        """
        CREATE TABLE IF NOT EXISTS questoes_caderno (
            id TEXT PRIMARY KEY,
            cadernoId TEXT NOT NULL,
            usuarioId TEXT NOT NULL,
            ordem INTEGER NOT NULL,
            dados TEXT NOT NULL,
            gabarito INTEGER NOT NULL,
            resposta INTEGER,
            acertou INTEGER,
            respondidaEm TEXT
        )
        """
    )
    # Reportes guardam uma cópia da questão: continuam legíveis para revisão mesmo se o caderno for apagado.
    conexao.execute(
        """
        CREATE TABLE IF NOT EXISTS reportes_questao (
            id TEXT PRIMARY KEY,
            questaoId TEXT NOT NULL,
            cadernoId TEXT NOT NULL,
            usuarioId TEXT NOT NULL,
            motivo TEXT NOT NULL,
            comentario TEXT NOT NULL,
            questao TEXT NOT NULL,
            criadoEm TEXT NOT NULL
        )
        """
    )
    colunas = {linha[1] for linha in conexao.execute("PRAGMA table_info(questoes_caderno)")}
    if "avaliacao" not in colunas:
        conexao.execute("ALTER TABLE questoes_caderno ADD COLUMN avaliacao TEXT")
    conexao.execute("CREATE INDEX IF NOT EXISTS idx_reportes_questao ON reportes_questao (questaoId, usuarioId)")
    conexao.execute("CREATE INDEX IF NOT EXISTS idx_cadernos_usuario ON cadernos (usuarioId)")
    conexao.execute("CREATE INDEX IF NOT EXISTS idx_questoes_caderno ON questoes_caderno (cadernoId, usuarioId)")
    return conexao


def agora() -> str:
    return datetime.now(timezone.utc).isoformat()


def nomePadrao(configuracao: ConfiguracaoCaderno) -> str:
    return resumoAssunto(configuracao.assunto)[:120]


RESUMO_SQL = """
    SELECT c.id, c.nome, c.configuracao, c.banca, c.criadoEm, c.atualizadoEm,
           COUNT(q.id), COUNT(q.resposta), COALESCE(SUM(q.acertou), 0)
    FROM cadernos c
    LEFT JOIN questoes_caderno q ON q.cadernoId = c.id AND q.usuarioId = c.usuarioId
    WHERE c.usuarioId = ? {filtro}
    GROUP BY c.id
    ORDER BY c.atualizadoEm DESC
"""


def paraResumo(linha: tuple) -> ResumoCaderno:
    id_, nome, configuracao, banca, criadoEm, atualizadoEm, total, respondidas, acertos = linha
    return ResumoCaderno(
        id=id_,
        nome=nome,
        configuracao=ConfiguracaoCaderno.model_validate_json(configuracao),
        banca=banca,
        criadoEm=criadoEm,
        atualizadoEm=atualizadoEm,
        total=total,
        respondidas=respondidas,
        acertos=acertos,
    )


def criarCaderno(
    usuarioId: str, configuracao: ConfiguracaoCaderno, questoes: list[Questao], banca: str | None, nome: str = ""
) -> Caderno:
    cadernoId = uuid.uuid4().hex
    momento = agora()
    with closing(abrirBanco()) as conexao, conexao:
        conexao.execute(
            "INSERT INTO cadernos (id, usuarioId, nome, configuracao, banca, criadoEm, atualizadoEm)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                cadernoId,
                usuarioId,
                " ".join(nome.split())[:120] or nomePadrao(configuracao),
                configuracao.model_dump_json(),
                banca,
                momento,
                momento,
            ),
        )
        inserirQuestoes(conexao, usuarioId, cadernoId, questoes, inicio=0)
    caderno = carregarCaderno(usuarioId, cadernoId)
    assert caderno is not None
    return caderno


def inserirQuestoes(
    conexao: sqlite3.Connection, usuarioId: str, cadernoId: str, questoes: list[Questao], inicio: int
) -> None:
    conexao.executemany(
        "INSERT INTO questoes_caderno (id, cadernoId, usuarioId, ordem, dados, gabarito) VALUES (?, ?, ?, ?, ?, ?)",
        [(q.id, cadernoId, usuarioId, inicio + i, q.model_dump_json(), q.gabarito) for i, q in enumerate(questoes)],
    )


def adicionarQuestoes(usuarioId: str, cadernoId: str, questoes: list[Questao], banca: str | None) -> Caderno:
    with closing(abrirBanco()) as conexao, conexao:
        # Trava de escrita antes de contar: dois "gerar mais" simultâneos não repetem a ordem nem estouram o limite.
        conexao.execute("BEGIN IMMEDIATE")
        existe = conexao.execute(
            "SELECT 1 FROM cadernos WHERE id = ? AND usuarioId = ?", (cadernoId, usuarioId)
        ).fetchone()
        if not existe:
            raise LookupError(cadernoId)
        total = conexao.execute(
            "SELECT COUNT(*) FROM questoes_caderno WHERE cadernoId = ? AND usuarioId = ?", (cadernoId, usuarioId)
        ).fetchone()[0]
        vagas = max(LIMITE_QUESTOES_CADERNO - total, 0)
        if not vagas:
            raise ErroCaderno(f"Este caderno já tem {LIMITE_QUESTOES_CADERNO} questões. Crie outro caderno.")
        inserirQuestoes(conexao, usuarioId, cadernoId, questoes[:vagas], inicio=total)
        conexao.execute(
            "UPDATE cadernos SET atualizadoEm = ?, banca = COALESCE(?, banca) WHERE id = ? AND usuarioId = ?",
            (agora(), banca, cadernoId, usuarioId),
        )
    caderno = carregarCaderno(usuarioId, cadernoId)
    assert caderno is not None
    return caderno


def listarCadernos(usuarioId: str) -> list[ResumoCaderno]:
    with closing(abrirBanco()) as conexao:
        linhas = conexao.execute(RESUMO_SQL.format(filtro=""), (usuarioId,)).fetchall()
    return [paraResumo(linha) for linha in linhas]


def carregarCaderno(usuarioId: str, cadernoId: str) -> Caderno | None:
    with closing(abrirBanco()) as conexao:
        linha = conexao.execute(RESUMO_SQL.format(filtro="AND c.id = ?"), (usuarioId, cadernoId)).fetchone()
        if linha is None:
            return None
        questoes = conexao.execute(
            "SELECT q.dados, q.resposta, q.acertou, q.respondidaEm, q.avaliacao,"
            " EXISTS (SELECT 1 FROM reportes_questao r WHERE r.questaoId = q.id AND r.usuarioId = q.usuarioId)"
            " FROM questoes_caderno q WHERE q.cadernoId = ? AND q.usuarioId = ? ORDER BY q.ordem",
            (cadernoId, usuarioId),
        ).fetchall()
    resumo = paraResumo(linha)
    return Caderno(
        **resumo.model_dump(),
        questoes=[
            QuestaoCaderno(
                **json.loads(dados),
                resposta=resposta,
                acertou=None if acertou is None else bool(acertou),
                respondidaEm=respondidaEm,
                avaliacao=avaliacao,
                reportada=bool(reportada),
            )
            for dados, resposta, acertou, respondidaEm, avaliacao, reportada in questoes
        ],
    )


def ocultarGabarito(caderno: Caderno) -> Caderno:
    """Cópia para o navegador: sem dica e resolução, e sem gabarito enquanto a questão está em branco."""
    return caderno.model_copy(
        update={
            "questoes": [
                q.model_copy(
                    update={"gabarito": q.gabarito if q.resposta is not None else None, "dica": None, "resolucao": None}
                )
                for q in caderno.questoes
            ]
        }
    )


def textoDaQuestao(usuarioId: str, cadernoId: str, questaoId: str, campo: Literal["dica", "resolucao"]) -> str:
    with closing(abrirBanco()) as conexao:
        linha = conexao.execute(
            "SELECT dados FROM questoes_caderno WHERE id = ? AND cadernoId = ? AND usuarioId = ?",
            (questaoId, cadernoId, usuarioId),
        ).fetchone()
    if linha is None:
        raise LookupError(questaoId)
    return json.loads(linha[0])[campo]


def enunciados(usuarioId: str, cadernoId: str) -> list[str]:
    caderno = carregarCaderno(usuarioId, cadernoId)
    return [q.enunciado for q in caderno.questoes] if caderno else []


def responder(usuarioId: str, cadernoId: str, questaoId: str, alternativa: int) -> Correcao:
    """Corrige e trava a questão. Responder de novo a mesma questão é recusado (o desempenho conta uma vez)."""
    with closing(abrirBanco()) as conexao, conexao:
        linha = conexao.execute(
            "SELECT dados, gabarito, resposta FROM questoes_caderno WHERE id = ? AND cadernoId = ? AND usuarioId = ?",
            (questaoId, cadernoId, usuarioId),
        ).fetchone()
        if linha is None:
            raise LookupError(questaoId)
        dados, gabarito, resposta = linha
        if resposta is not None:
            raise ErroCaderno("Esta questão já foi respondida.")
        if not 0 <= alternativa < len(json.loads(dados)["alternativas"]):
            raise ErroCaderno("Alternativa inexistente.")
        acertou = alternativa == gabarito
        momento = agora()
        # O "resposta IS NULL" fecha a corrida de dois cliques simultâneos: só um deles grava.
        cursor = conexao.execute(
            "UPDATE questoes_caderno SET resposta = ?, acertou = ?, respondidaEm = ?"
            " WHERE id = ? AND usuarioId = ? AND resposta IS NULL",
            (alternativa, int(acertou), momento, questaoId, usuarioId),
        )
        if cursor.rowcount == 0:
            raise ErroCaderno("Esta questão já foi respondida.")
        conexao.execute(
            "UPDATE cadernos SET atualizadoEm = ? WHERE id = ? AND usuarioId = ?", (momento, cadernoId, usuarioId)
        )
    return Correcao(questaoId=questaoId, resposta=alternativa, gabarito=gabarito, acertou=acertou)


def avaliar(usuarioId: str, cadernoId: str, questaoId: str, avaliacao: Avaliacao | None) -> bool:
    """Gostei / não gostei; None tira a avaliação. Falso quando a questão não é deste aluno."""
    with closing(abrirBanco()) as conexao, conexao:
        cursor = conexao.execute(
            "UPDATE questoes_caderno SET avaliacao = ? WHERE id = ? AND cadernoId = ? AND usuarioId = ?",
            (avaliacao, questaoId, cadernoId, usuarioId),
        )
        return cursor.rowcount > 0


def reportar(usuarioId: str, cadernoId: str, questaoId: str, reporte: Reporte) -> None:
    """Guarda o erro apontado pelo aluno junto com a questão como estava. Um reporte por questão."""
    with closing(abrirBanco()) as conexao, conexao:
        linha = conexao.execute(
            "SELECT dados FROM questoes_caderno WHERE id = ? AND cadernoId = ? AND usuarioId = ?",
            (questaoId, cadernoId, usuarioId),
        ).fetchone()
        if linha is None:
            raise LookupError(questaoId)
        jaReportada = conexao.execute(
            "SELECT 1 FROM reportes_questao WHERE questaoId = ? AND usuarioId = ?", (questaoId, usuarioId)
        ).fetchone()
        if jaReportada:
            raise ErroCaderno("Você já reportou esta questão.")
        conexao.execute(
            "INSERT INTO reportes_questao (id, questaoId, cadernoId, usuarioId, motivo, comentario, questao, criadoEm)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                uuid.uuid4().hex,
                questaoId,
                cadernoId,
                usuarioId,
                reporte.motivo,
                " ".join(reporte.comentario.split()),
                linha[0],
                agora(),
            ),
        )


def renomearCaderno(usuarioId: str, cadernoId: str, nome: str) -> bool:
    nomeLimpo = " ".join(nome.split())[:120]
    if not nomeLimpo:
        raise ErroCaderno("O nome não pode ficar vazio.")
    with closing(abrirBanco()) as conexao, conexao:
        cursor = conexao.execute(
            "UPDATE cadernos SET nome = ? WHERE id = ? AND usuarioId = ?", (nomeLimpo, cadernoId, usuarioId)
        )
        return cursor.rowcount > 0


def apagarCaderno(usuarioId: str, cadernoId: str) -> bool:
    """Apaga o caderno e suas questões. As respostas já registradas no desempenho continuam lá."""
    with closing(abrirBanco()) as conexao, conexao:
        conexao.execute("DELETE FROM questoes_caderno WHERE cadernoId = ? AND usuarioId = ?", (cadernoId, usuarioId))
        cursor = conexao.execute("DELETE FROM cadernos WHERE id = ? AND usuarioId = ?", (cadernoId, usuarioId))
        return cursor.rowcount > 0
