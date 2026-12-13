"""Origem de cada arquivo lida do índice; material de outro usuário não aparece."""

from assistente.conhecimento import material


class ColecaoFalsa:
    def __init__(self, metadados):
        self.metadados = metadados

    def get(self, where, include):
        usuarios, arquivos = (next(iter(c.values()))["$in"] for c in where["$and"])
        return {"metadatas": [m for m in self.metadados if m["usuarioId"] in usuarios and m["arquivo"] in arquivos]}


def test_origem_por_dono_do_arquivo(monkeypatch):
    metadados = [
        {"usuarioId": material.USUARIO_BASE, "arquivo": "lei.pdf"},
        {"usuarioId": "u1", "arquivo": "notas.pdf"},
        {"usuarioId": "u1", "arquivo": "pagina.html", "url": "https://exemplo.org"},
        {"usuarioId": "outro", "arquivo": "secreto.pdf"},
    ]
    monkeypatch.setattr(material, "obterColecao", lambda: ColecaoFalsa(metadados))

    origens = material.origensDosArquivos("u1", ["lei.pdf", "notas.pdf", "pagina.html", "secreto.pdf"])

    assert origens == {
        "lei.pdf": ("lei", None),
        "notas.pdf": ("material", None),
        "pagina.html": ("web", "https://exemplo.org"),
    }
