"""Shared settings for ingest.py and ask.py."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()  # reads OPENAI_API_KEY etc. from .env

BASE_DIR = Path(__file__).parent
DOCS_DIR = BASE_DIR / "docs"
DB_DIR = BASE_DIR / "chroma_db"          # local vector store, not committed
COLLECTION = "mes_docs"

EMBED_MODEL = os.getenv("OPENAI_EMBED_MODEL", "text-embedding-3-small")
CHAT_MODEL = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")
TOP_K = int(os.getenv("RAG_TOP_K", "3"))  # how many chunks to retrieve


def require_api_key() -> None:
    """Stop with a clear message if the OpenAI key is missing."""
    if not os.getenv("OPENAI_API_KEY"):
        raise SystemExit("OPENAI_API_KEY is not set. Copy .env.example to .env and add your key.")


def default_embeddings():
    from langchain_openai import OpenAIEmbeddings
    return OpenAIEmbeddings(model=EMBED_MODEL)


def default_llm():
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(model=CHAT_MODEL, temperature=0)
