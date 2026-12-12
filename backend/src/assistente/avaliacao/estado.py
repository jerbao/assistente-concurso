"""Estado inicial fixo da avaliação (plano, seção 9.3): edital, material e progresso iguais a cada caso."""

import uuid
from datetime import date, timedelta
from pathlib import Path

from assistente.conhecimento import edital, material
from assistente.estudo import progresso

PASTA_MATERIAL = Path(__file__).resolve().parents[4] / "exemplos" / "material"

# (tópico, acertou, dias atrás). Atos Administrativos fica com o pior desempenho e com revisões pendentes.
RESPOSTAS_INICIAIS = (
    ("Princípios Fundamentais", True, 6),
    ("Princípios Fundamentais", True, 5),
    ("Princípios Fundamentais", False, 4),
    ("Princípios Fundamentais", True, 2),
    ("Atos Administrativos", False, 6),
    ("Atos Administrativos", True, 5),
    ("Atos Administrativos", False, 3),
    ("Atos Administrativos", False, 1),
)


def jaIndexado(usuarioId: str, arquivo: str) -> bool:
    colecao = material.obterColecao()
    encontrados = colecao.get(
        where={"$and": [{"usuarioId": usuarioId}, {"arquivo": arquivo}]}, limit=1, include=["metadatas"]
    )
    # Índices antigos, sem "parte", eram cortados por tamanho; reindexa para dividir por artigo.
    return bool(encontrados["ids"]) and "parte" in encontrados["metadatas"][0]


def prepararMaterial(usuarioId: str) -> int:
    """Indexa os PDFs de exemplos/material que ainda não estão na base do usuário. Devolve os trechos novos."""
    total = 0
    for caminho in sorted(PASTA_MATERIAL.glob("*.pdf")):
        if not jaIndexado(usuarioId, caminho.name):
            print(f"Indexando {caminho.name} para {usuarioId}...")
            total += material.indexarPdf(usuarioId, caminho)
    return total


def recriarProgresso(usuarioId: str, hoje: date | None = None) -> None:
    dia = hoje or date.today()
    progresso.apagarProgresso(usuarioId)
    for topico, acertou, diasAtras in RESPOSTAS_INICIAIS:
        progresso.registrarResposta(usuarioId, topico, acertou, dia - timedelta(days=diasAtras))


def prepararBase(usuarioId: str) -> None:
    edital.salvarEdital(usuarioId, edital.EDITAL_EXEMPLO)
    prepararMaterial(usuarioId)


def novaConversa(nomeArquitetura: str, idCaso: int) -> str:
    return f"eval-{nomeArquitetura}-{idCaso}-{uuid.uuid4().hex[:8]}"
