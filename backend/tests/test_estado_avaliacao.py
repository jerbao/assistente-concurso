from datetime import date

from assistente.avaliacao import estado
from assistente.estudo import progresso


def test_recria_progresso_igual_a_cada_caso(tmp_path, monkeypatch):
    monkeypatch.setattr(progresso, "ARQUIVO_BANCO", tmp_path / "estudo.db")
    hoje = date(2027, 1, 10)

    progresso.registrarResposta("avaliacao", "Lixo de rodada anterior", False, hoje)
    estado.recriarProgresso("avaliacao", hoje)
    primeiro = progresso.desempenhoPorTopico("avaliacao")
    estado.recriarProgresso("avaliacao", hoje)

    assert progresso.desempenhoPorTopico("avaliacao") == primeiro
    assert "Lixo de rodada anterior" not in [linha["topico"] for linha in primeiro]
    taxas = {linha["topico"]: linha["taxa"] for linha in primeiro}
    assert taxas["Atos Administrativos"] < taxas["Princípios Fundamentais"]
    assert progresso.revisoesPendentes("avaliacao", hoje)


def test_indexa_so_material_que_falta(monkeypatch, tmp_path):
    (tmp_path / "a.pdf").write_bytes(b"x")
    (tmp_path / "b.pdf").write_bytes(b"x")
    indexados = []
    monkeypatch.setattr(estado, "PASTA_MATERIAL", tmp_path)
    monkeypatch.setattr(estado, "jaIndexado", lambda usuarioId, arquivo: arquivo == "a.pdf")
    monkeypatch.setattr(estado.material, "indexarPdf", lambda usuarioId, caminho: indexados.append(caminho.name) or 3)

    total = estado.prepararMaterial("avaliacao")

    assert indexados == ["b.pdf"]
    assert total == 3


def test_conversa_nova_a_cada_execucao():
    primeira = estado.novaConversa("agente", 5)
    segunda = estado.novaConversa("agente", 5)

    assert primeira != segunda
    assert primeira.startswith("eval-agente-5-")
