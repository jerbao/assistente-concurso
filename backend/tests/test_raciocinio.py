"""Raciocínio desligado em plano e resumo: o Qwen gastava toda a cota de saída pensando e não devolvia nada."""

from pydantic import SecretStr

from assistente.estudo import geracao
from assistente.infra import config


def configurar(monkeypatch, **valores):
    padrao = {"MODELO": "openrouter:qwen/qwen4-35b-a3b", "OPENROUTER_API_KEY": SecretStr("chave-teste")}
    cfg = config.Settings(_env_file=None, **{**padrao, **valores})
    monkeypatch.setattr(config, "get_settings", lambda: cfg)
    chamadas = []
    monkeypatch.setattr(config, "init_chat_model", lambda modelo, **kwargs: chamadas.append(kwargs))
    return chamadas


def test_padrao_e_raciocinio_desligado_em_plano_e_resumo(monkeypatch):
    assert config.Settings(_env_file=None).RACIOCINIO_PLANO_RESUMO is False


def test_raciocinio_desligado_vai_para_o_openrouter(monkeypatch):
    chamadas = configurar(monkeypatch)
    config.criarModelo(maxTokens=100, raciocinio=False)
    assert chamadas[-1]["reasoning"] == {"enabled": False}


def test_sem_pedir_nada_o_raciocinio_continua_como_o_modelo_quiser(monkeypatch):
    chamadas = configurar(monkeypatch)
    config.criarModelo()
    assert "reasoning" not in chamadas[-1]


def test_modelo_fora_do_openrouter_nao_recebe_o_parametro(monkeypatch):
    chamadas = configurar(monkeypatch, MODELO="openai:gpt-4o-mini")
    config.criarModelo(raciocinio=False)
    assert "reasoning" not in chamadas[-1]


def test_geracao_estruturada_segue_a_variavel(monkeypatch):
    pedidos = []

    class Falso:
        def with_structured_output(self, esquema):
            return self

        async def ainvoke(self, mensagens):
            return {"x": 1}

    def criarFalso(maxTokens=None, modelo=None, raciocinio=None):
        pedidos.append(raciocinio)
        return Falso()

    from pydantic import BaseModel

    class Esquema(BaseModel):
        x: int

    import asyncio

    monkeypatch.setattr(geracao.config, "criarModelo", criarFalso)
    for valor in (False, True):
        cfg = config.Settings(_env_file=None, RACIOCINIO_PLANO_RESUMO=valor)
        monkeypatch.setattr(geracao.config, "get_settings", lambda cfg=cfg: cfg)
        asyncio.run(geracao.chamarEstruturado(None, Esquema, [], 100))

    assert pedidos == [False, None]
