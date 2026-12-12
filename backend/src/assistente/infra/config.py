import os
from pathlib import Path

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain.embeddings import init_embeddings
from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel

load_dotenv()

MODELO = os.getenv("MODELO") or "openrouter:google/gemma-4-26b-a4b-it"
MODELO_EMBEDDING = os.getenv("MODELO_EMBEDDING") or "openai:openai/text-embedding-3-small"
# Onde ficam SQLite e Chroma. No Docker aponta para o volume (DATA_DIR=/data).
PASTA_DADOS = Path(os.getenv("DATA_DIR") or Path.cwd() / "dados")
# Teto de saída por chamada: corta laços de repetição do modelo, que podem gerar 100 mil+ tokens.
MAX_TOKENS_SAIDA = int(os.getenv("MAX_TOKENS_SAIDA") or 4096)


def criarModelo(maxTokens: int = MAX_TOKENS_SAIDA) -> BaseChatModel:
    return init_chat_model(MODELO, temperature=0, max_tokens=maxTokens)


def criarEmbeddings() -> Embeddings:
    chaveOpenRouter = os.getenv("OPENROUTER_API_KEY")
    chaveOpenAI = os.getenv("OPENAI_API_KEY")
    if chaveOpenRouter and not chaveOpenAI and MODELO_EMBEDDING.startswith("openai:"):
        return init_embeddings(
            MODELO_EMBEDDING,
            api_key=chaveOpenRouter,
            base_url="https://openrouter.ai/api/v1",
        )
    return init_embeddings(MODELO_EMBEDDING)
