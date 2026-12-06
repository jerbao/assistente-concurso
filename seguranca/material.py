from material import Trecho


def envelopar(trechos: list[Trecho]) -> str:
    partes = [
        f"[{trecho['arquivo']}, p. {trecho['pagina']}]\n{trecho['texto']}"
        for trecho in trechos
    ]
    return "\n\n".join(partes)
