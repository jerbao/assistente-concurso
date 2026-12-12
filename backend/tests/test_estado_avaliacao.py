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


def test_avaliacao_prepara_base_compartilhada(monkeypatch):
    chamadas = []
    monkeypatch.setattr(estado.edital, "salvarEdital", lambda *_: None)
    monkeypatch.setattr(estado.material, "prepararLeisBase", lambda: chamadas.append("base"))
    estado.prepararBase("avaliacao")
    assert chamadas == ["base"]


def test_conversa_nova_a_cada_execucao():
    primeira = estado.novaConversa("agente", 5)
    segunda = estado.novaConversa("agente", 5)

    assert primeira != segunda
    assert primeira.startswith("eval-agente-5-")
