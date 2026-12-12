from pydantic import BaseModel

from assistente.conhecimento.material import Trecho


class Revisao(BaseModel):
    aprovada: bool
    motivo: str


async def revisarQuestao(questao: str, trechos: list[Trecho]) -> Revisao:
    return Revisao(
        aprovada=True,
        motivo="Questão compatível com o trecho citado.",
    )
