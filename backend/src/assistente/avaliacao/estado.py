"""Estado inicial fixo da avaliação (plano, seção 9.3): edital, material e progresso iguais a cada caso."""

import uuid
from datetime import date, timedelta

from assistente.conhecimento import edital, material
from assistente.estudo import progresso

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


def recriarProgresso(usuarioId: str, hoje: date | None = None) -> None:
    dia = hoje or date.today()
    progresso.apagarProgresso(usuarioId)
    for topico, acertou, diasAtras in RESPOSTAS_INICIAIS:
        progresso.registrarResposta(usuarioId, topico, acertou, dia - timedelta(days=diasAtras))


def prepararBase(usuarioId: str) -> None:
    edital.salvarEdital(usuarioId, edital.EDITAL_EXEMPLO)
    material.prepararLeisBase()


def novaConversa(nomeArquitetura: str, idCaso: int) -> str:
    return f"eval-{nomeArquitetura}-{idCaso}-{uuid.uuid4().hex[:8]}"
