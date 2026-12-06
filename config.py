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
PASTA_DADOS = Path(__file__).parent / "dados"


def criarModelo() -> BaseChatModel:
    return init_chat_model(MODELO, temperature=0)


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
