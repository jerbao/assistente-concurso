"""O que o estudante escolheu como base de uma conversa: quais materiais e se o edital entra."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Escopo:
    # None = todos os materiais do estudante; tupla vazia = nenhum.
    arquivos: tuple[str, ...] | None = None
    usarEdital: bool = True
    usarLeis: bool = False

    def argumentosFixos(self, nomeFerramenta: str) -> dict:
        """Argumentos que o sistema injeta na ferramenta; o modelo não os vê nem pode trocá-los."""
        if nomeFerramenta == "buscarNoMaterial":
            fixos = {"arquivos": list(self.arquivos)} if self.arquivos is not None else {}
            if self.usarLeis:
                fixos["usarLeis"] = True
            return fixos
        if nomeFerramenta in ("listarTopicosDoMaterial", "criarResumo"):
            return {"arquivos": list(self.arquivos)} if self.arquivos is not None else {}
        if nomeFerramenta == "listarTopicos" and not self.usarEdital:
            return {"usarEdital": False}
        if nomeFerramenta in ("criarCaderno", "criarPlano"):
            fixos = {"arquivos": list(self.arquivos)} if self.arquivos is not None else {}
            if not self.usarEdital:
                fixos["usarEdital"] = False
            return fixos
        return {}
