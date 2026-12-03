"""Settings and shared helpers. Models are loaded lazily so importing this file is cheap."""
import os
from functools import lru_cache
from dotenv import load_dotenv

load_dotenv(override=True)

# On Streamlit Community Cloud the keys live in "Secrets", not in .env: copy them into the environment.
try:
    import streamlit as st
    for _k in ("LLM_API_KEY", "UPLOAD_PASSWORD", "LLM_MODEL", "OPENROUTER_API_KEY", "OPENROUTER_MODEL",
               "OPENROUTER_API_URL", "GEMINI_API_KEY", "GOOGLE_API_KEY", "GEMINI_API_URL",
               "EMBED_PROVIDER", "EMBED_MODEL", "EMBED_DIM", "EMBED_BATCH_SIZE"):
        if not os.environ.get(_k) and _k in st.secrets:
            os.environ[_k] = str(st.secrets[_k])
except Exception:
    pass                                   # no Streamlit or no secrets: just use .env / environment

# Embeddings: Gemini (hosted, no local download) or local sentence-transformers.
# Provider auto-switches to Gemini as soon as GEMINI_API_KEY is present; set EMBED_PROVIDER=local to override.
_embed_provider = (os.getenv("EMBED_PROVIDER") or "").strip().lower()
if not _embed_provider:
    _embed_provider = "gemini" if (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")) else "local"
EMBED_PROVIDER = _embed_provider
EMBED_MODEL = os.getenv("EMBED_MODEL") or (
    "gemini-embedding-001" if EMBED_PROVIDER == "gemini" else "sentence-transformers/all-MiniLM-L6-v2")
EMBED_DIM = int(os.getenv("EMBED_DIM") or ("768" if EMBED_PROVIDER == "gemini" else "384"))
EMBED_BATCH_SIZE = int(os.getenv("EMBED_BATCH_SIZE") or "100")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
GEMINI_API_URL = os.getenv("GEMINI_API_URL") or "https://generativelanguage.googleapis.com/v1beta"
RERANK_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
# Primary LLM: hosted Groq API (or local Ollama if no keys provided).
LLM_API_KEY = os.getenv("LLM_API_KEY")
LLM_API_URL = os.getenv("LLM_API_URL", "https://api.groq.com/openai/v1")
LLM_MODEL = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile" if LLM_API_KEY else "llama3.2")

# Fallback LLM: OpenRouter (used when Groq requests exceed rate limits)
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_API_URL = os.getenv("OPENROUTER_API_URL", "https://openrouter.ai/api/v1")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct")
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", 200))            # words per chunk
OVERLAP = int(os.getenv("OVERLAP", 30))                   # words shared between chunks

DOCS_DIR = "data/docs"
INDEX_DIR = "data/index"        # chunks and vectors are saved here (local, no database)
QUESTIONS = "data/eval/questions.csv"

ROLES = ["intern", "staff", "hr", "admin"]
# access level -> roles allowed to read it
ACCESS = {
    "public": ["intern", "staff", "hr", "admin"],
    "internal": ["staff", "hr", "admin"],
    "confidential": ["hr", "admin"],
}


@lru_cache
def embedder():
    from src.embeddings import GeminiEmbedder, LocalEmbedder
    if EMBED_PROVIDER == "gemini":
        if not GEMINI_API_KEY:
            raise RuntimeError(
                "GEMINI_API_KEY is not set. Get a free key at https://aistudio.google.com/apikey, "
                "add it to .env (or Streamlit Secrets), then run: python -m src.index"
            )
        return GeminiEmbedder(GEMINI_API_KEY, EMBED_MODEL, EMBED_DIM, EMBED_BATCH_SIZE, GEMINI_API_URL)
    return LocalEmbedder(EMBED_MODEL)


@lru_cache
def reranker():
    from sentence_transformers import CrossEncoder
    return CrossEncoder(RERANK_MODEL)
