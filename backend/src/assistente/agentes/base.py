from dataclasses import dataclass, field


@dataclass
class Resposta:
    texto: str
    ferramentas: list[str] = field(default_factory=list)
    agentes: list[str] = field(default_factory=list)
    aprovacaoPendente: dict | None = None
    bloqueio: str | None = None
