from assistente.infra import config


def test_modelo_tem_limite_de_tokens_de_saida(monkeypatch):
    chamadas = {}
    monkeypatch.setattr(config, "init_chat_model", lambda modelo, **kwargs: chamadas.update(kwargs))

    config.criarModelo()
    assert chamadas["max_tokens"] == config.MAX_TOKENS_SAIDA

    config.criarModelo(maxTokens=16000)
    assert chamadas["max_tokens"] == 16000
