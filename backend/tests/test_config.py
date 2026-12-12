import pytest
from pydantic import SecretStr, ValidationError

from assistente.infra import config


def test_modelo_tem_limite_de_tokens_de_saida(monkeypatch):
    chamadas = {}
    monkeypatch.setattr(config, "init_chat_model", lambda modelo, **kwargs: chamadas.update(kwargs))

    config.criarModelo()
    assert chamadas["max_tokens"] == config.MAX_TOKENS_SAIDA

    config.criarModelo(maxTokens=16000)
    assert chamadas["max_tokens"] == 16000


def test_settings_ignora_env_vazio_usando_padroes(monkeypatch):
    monkeypatch.setenv("MODELO", "")
    monkeypatch.setenv("MODELO_EMBEDDING", "")
    monkeypatch.setenv("ARQUITETURA", "")
    monkeypatch.setenv("MAX_TOKENS_SAIDA", "")
    monkeypatch.setenv("PRECO_ENTRADA_POR_MILHAO", "")

    cfg = config.Settings(_env_file=None)
    assert cfg.MODELO == "openrouter:google/gemma-4-26b-a4b-it"
    assert cfg.MODELO_EMBEDDING == "openai:openai/text-embedding-3-small"
    assert cfg.ARQUITETURA == "agente"
    assert cfg.MAX_TOKENS_SAIDA == 4096
    assert cfg.PRECO_ENTRADA_POR_MILHAO is None


def test_settings_mascara_segredos_com_secret_str(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-segredo-123")
    cfg = config.Settings(_env_file=None)
    assert isinstance(cfg.OPENROUTER_API_KEY, SecretStr)
    assert "sk-or-segredo-123" not in repr(cfg)
    assert cfg.OPENROUTER_API_KEY.get_secret_value() == "sk-or-segredo-123"


def test_settings_rejeita_arquitetura_invalida(monkeypatch):
    monkeypatch.setenv("ARQUITETURA", "inexistente")
    with pytest.raises(ValidationError):
        config.Settings(_env_file=None)


def test_settings_rejeita_max_tokens_invalido(monkeypatch):
    monkeypatch.setenv("MAX_TOKENS_SAIDA", "0")
    with pytest.raises(ValidationError):
        config.Settings(_env_file=None)


def test_env_example_e_valido_para_settings(monkeypatch):
    for var in (
        "OPENROUTER_API_KEY",
        "OPENAI_API_KEY",
        "MODELO",
        "MODELO_EMBEDDING",
        "ARQUITETURA",
        "MAX_TOKENS_SAIDA",
        "DATA_DIR",
        "PRECO_ENTRADA_POR_MILHAO",
        "PRECO_SAIDA_POR_MILHAO",
        "LANGFUSE_PUBLIC_KEY",
        "LANGFUSE_SECRET_KEY",
    ):
        monkeypatch.delenv(var, raising=False)

    cfg = config.Settings(_env_file=config.ROOT_DIR / ".env.example")
    assert cfg.ARQUITETURA == "agente"
    assert cfg.MAX_TOKENS_SAIDA == 4096
    assert cfg.PRECO_ENTRADA_POR_MILHAO == 0.0675
    assert cfg.PRECO_SAIDA_POR_MILHAO == 0.2025
    assert cfg.OPENROUTER_API_KEY is None


def test_criar_modelo_aceita_outro_modelo(monkeypatch):
    nomes = []
    monkeypatch.setattr(config, "init_chat_model", lambda modelo, **kwargs: nomes.append(modelo))

    config.criarModelo()
    config.criarModelo(modelo="openrouter:openai/gpt-oss-120b")

    assert nomes == [config.MODELO, "openrouter:openai/gpt-oss-120b"]


def test_juiz_padrao_e_de_outra_familia(monkeypatch):
    monkeypatch.setenv("MODELO_JUIZ", "")
    cfg = config.Settings(_env_file=None)
    assert cfg.MODELO_JUIZ == "openrouter:openai/gpt-oss-120b"
    assert cfg.MODELO_JUIZ != cfg.MODELO
