"""Configurações centralizadas do backend (pydantic-settings)."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from langchain.chat_models import init_chat_model
from langchain.embeddings import init_embeddings
from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# Raiz do repositório (assistente-concurso/).
ROOT_DIR = Path(__file__).resolve().parents[4]


class Settings(BaseSettings):
    """Configurações da aplicação carregadas do ambiente e de .env."""

    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
        frozen=True,
    )

    # -- Provedores / Segredos --
    OPENROUTER_API_KEY: SecretStr | None = Field(default=None, description="Chave da API OpenRouter")
    OPENAI_API_KEY: SecretStr | None = Field(default=None, description="Chave da API OpenAI (opcional)")
    TAVILY_API_KEY: SecretStr | None = Field(default=None, description="Chave da Tavily (só com BUSCA_WEB=tavily)")

    # -- Busca na web --
    BUSCA_WEB: Literal["ddgs", "tavily"] = Field(
        default="ddgs",
        description="Provedor da busca na web: ddgs (sem chave) ou tavily (exige TAVILY_API_KEY)",
    )

    # -- Modelo e Execução --
    MODELO: str = Field(
        default="openrouter:qwen/qwen4-35b-a3b",
        description="Modelo de chat (formato provedor:modelo)",
    )
    MODELO_JUIZ: str = Field(
        default="openrouter:openai/gpt-oss-120b",
        description="Modelo do juiz da avaliação; de outra família para não julgar as próprias respostas",
    )
    MODELO_EMBEDDING: str = Field(
        default="openai:openai/text-embedding-3-small",
        description="Modelo de embeddings para o ChromaDB",
    )
    ARQUITETURA: Literal["agente", "workflow", "multiagente"] = Field(
        default="agente",
        description="Arquitetura ativa na API",
    )
    ROOT_PATH: str = Field(
        default="",
        description="Prefixo de proxy reverso (ex.: /api atrás do nginx)",
    )
    RACIOCINIO_PLANO_RESUMO: bool = Field(
        default=False,
        description=(
            "Raciocínio do modelo no plano e no resumo. Desligado: o Qwen gastava a cota de saída pensando "
            "e não devolvia nada. O resto (chat, questões, correção) segue com o raciocínio do modelo."
        ),
    )
    MAX_TOKENS_SAIDA: int = Field(
        default=4096,
        gt=0,
        description="Teto de tokens de saída por chamada (corta laços infinitos)",
    )

    # -- Persistência local (SQLite + Chroma) --
    DATA_DIR: Path = Field(
        default=ROOT_DIR / "dados",
        description="Diretório de dados; no Docker aponta para /data",
    )

    # -- Avaliação (custo estimado em US$ / 1M tokens) --
    PRECO_ENTRADA_POR_MILHAO: float | None = Field(default=None, ge=0)
    PRECO_SAIDA_POR_MILHAO: float | None = Field(default=None, ge=0)
    PRECO_JUIZ_ENTRADA_POR_MILHAO: float | None = Field(default=None, ge=0)
    PRECO_JUIZ_SAIDA_POR_MILHAO: float | None = Field(default=None, ge=0)

    # -- Observabilidade (Langfuse, opcional) --
    LANGFUSE_PUBLIC_KEY: str | None = Field(default=None)
    LANGFUSE_SECRET_KEY: SecretStr | None = Field(default=None)
    LANGFUSE_BASE_URL: str | None = Field(
        default=None,
        description="URL do Langfuse (ex.: https://us.cloud.langfuse.com); vazio usa a nuvem da UE",
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


# Atalhos de módulo mantidos para os pontos que importam constantes diretamente.
settings = get_settings()
MODELO = settings.MODELO
MODELO_EMBEDDING = settings.MODELO_EMBEDDING
ARQUITETURA = settings.ARQUITETURA
PASTA_DADOS = settings.DATA_DIR
MAX_TOKENS_SAIDA = settings.MAX_TOKENS_SAIDA


def criarModelo(
    maxTokens: int | None = None, modelo: str | None = None, raciocinio: bool | None = None
) -> BaseChatModel:
    """`raciocinio=False` desliga o raciocínio no OpenRouter; `None` deixa o padrão do modelo."""
    s = get_settings()
    nomeModelo = modelo or s.MODELO
    kwargs: dict = {
        "temperature": 0,
        "max_tokens": s.MAX_TOKENS_SAIDA if maxTokens is None else maxTokens,
    }
    if nomeModelo.startswith("openrouter:") and s.OPENROUTER_API_KEY:
        kwargs["api_key"] = s.OPENROUTER_API_KEY.get_secret_value()
        if raciocinio is False:
            kwargs["reasoning"] = {"enabled": False}
    elif nomeModelo.startswith("openai:") and s.OPENAI_API_KEY:
        kwargs["api_key"] = s.OPENAI_API_KEY.get_secret_value()
    return init_chat_model(nomeModelo, **kwargs)


def criarEmbeddings() -> Embeddings:
    s = get_settings()
    if s.OPENROUTER_API_KEY and not s.OPENAI_API_KEY and s.MODELO_EMBEDDING.startswith("openai:"):
        return init_embeddings(
            s.MODELO_EMBEDDING,
            api_key=s.OPENROUTER_API_KEY.get_secret_value(),
            base_url="https://openrouter.ai/api/v1",
        )
    kwargs: dict = {}
    if s.OPENAI_API_KEY and s.MODELO_EMBEDDING.startswith("openai:"):
        kwargs["api_key"] = s.OPENAI_API_KEY.get_secret_value()
    return init_embeddings(s.MODELO_EMBEDDING, **kwargs)
