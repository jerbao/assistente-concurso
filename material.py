from pathlib import Path
from typing import TypedDict


class Trecho(TypedDict):
    arquivo: str
    pagina: int
    texto: str


TRECHOS_EXEMPLO: list[Trecho] = [
    {
        "arquivo": "constituicao.pdf",
        "pagina": 1,
        "texto": "Art. 1º A República Federativa do Brasil, formada pela união indissolúvel dos Estados e Municípios e do Distrito Federal, constitui-se em Estado Democrático de Direito.",
    },
    {
        "arquivo": "constituicao.pdf",
        "pagina": 5,
        "texto": "Art. 5º Todos são iguais perante a lei, sem distinção de qualquer natureza, garantindo-se aos brasileiros e aos estrangeiros residentes no País a inviolabilidade do direito à vida, à liberdade, à igualdade, à segurança e à propriedade.",
    },
]


def indexarPdf(usuarioId: str, caminho: Path) -> int:
    return len(TRECHOS_EXEMPLO)


def buscarTrechos(usuarioId: str, consulta: str, k: int = 4) -> list[Trecho]:
    return [
        {
            "arquivo": trecho["arquivo"],
            "pagina": trecho["pagina"],
            "texto": trecho["texto"],
        }
        for trecho in TRECHOS_EXEMPLO[:k]
    ]
