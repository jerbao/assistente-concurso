import re

CPF = re.compile(r"(?<!\d)(?:\d{3}\.\d{3}\.\d{3}-\d{2}|\d{11})(?!\d)")


def mascararPII(texto: str) -> str:
    return CPF.sub("[CPF oculto]", texto)
