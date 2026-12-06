from pydantic import BaseModel


class Veredito(BaseModel):
    aprovado: bool
    justificativa: str


async def julgarResposta(caso: dict, resposta: str) -> Veredito:
    return Veredito(
        aprovado=True,
        justificativa="Avaliação simulada no commit 0.",
    )
