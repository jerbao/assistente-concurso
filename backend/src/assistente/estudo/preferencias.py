"""Como o estudante quer o plano montado, lido das observações dele em texto livre.

O modelo só escolhe entre poucos níveis fixos; quem decide minutos, ordem e revisões é o cronograma.
"""

from typing import Literal

from pydantic import BaseModel

Nivel = Literal["menos", "normal", "mais"]


class Preferencias(BaseModel):
    teoria: Nivel = "normal"
    questoes: Nivel = "normal"
    resumos: Literal["nunca", "normal", "sempre"] = "normal"
    revisoes: Nivel = "normal"
    dificuldade: Literal["auto", "facil", "medio", "dificil"] = "auto"


QUESTOES_EXTRAS = {"menos": 1, "normal": 2, "mais": 3}
REVISOES_POR_DIA = {"menos": 1, "normal": 2, "mais": 3}
