"""O que o estudante escolheu como base de uma conversa: quais materiais e se o edital entra."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Escopo:
    # None = todos os materiais do estudante; tupla vazia = nenhum.
    arquivos: tuple[str, ...] | None = None
    usarEdital: bool = True

    def argumentosFixos(self, nomeFerramenta: str) -> dict:
        """Argumentos que o sistema injeta na ferramenta; o modelo não os vê nem pode trocá-los."""
        if nomeFerramenta == "buscarNoMaterial" and self.arquivos is not None:
            return {"arquivos": list(self.arquivos)}
        if nomeFerramenta == "listarTopicos" and not self.usarEdital:
            return {"usarEdital": False}
        return {}
