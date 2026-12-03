"""Embedding backends used by index.py and retrieve.py.

Gemini = hosted API (no local model download, nothing extra to install).
Local  = the old sentence-transformers model.

Both expose the same `.encode(texts, normalize_embeddings=True, task_type=...)`, so the rest
of the code does not care which provider is active.

Gemini requests are sent in batches (default 100 texts per HTTP request). That keeps the
number of API calls small, which matters for free-tier rate limits. 429/5xx responses are
retried with exponential backoff.
"""
import os
import random
import time

import numpy as np
import requests

BATCH = int(os.getenv("EMBED_BATCH_SIZE") or "100")       # Gemini allows max 100 per request
RETRIES = int(os.getenv("EMBED_MAX_RETRIES") or "5")
DELAY = float(os.getenv("EMBED_DELAY") or "0.2")          # small gap between batches
TIMEOUT = int(os.getenv("EMBED_TIMEOUT") or "60")
RETRY_CODES = {429, 500, 502, 503, 504}


def _normalize(vectors):
    vectors = np.asarray(vectors, dtype=np.float32)
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return vectors / norms


class LocalEmbedder:
    """sentence-transformers wrapper (downloads a model to disk)."""

    def __init__(self, model):
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(model)

    def encode(self, texts, normalize_embeddings=True, task_type=None, batch_size=None):
        return self.model.encode(texts, normalize_embeddings=normalize_embeddings)


class GeminiEmbedder:
    """Google Gemini embeddings through the REST API (models/gemini-embedding-001)."""

    def __init__(self, api_key, model, dim, batch_size=BATCH,
                 base_url="https://generativelanguage.googleapis.com/v1beta"):
        self.api_key = (api_key or "").strip()
        self.model = (model or "gemini-embedding-001").split("/")[-1]
        self.dim = int(dim)
        self.batch_size = max(1, min(int(batch_size), 100))
        self.base_url = base_url.rstrip("/")

    # -- public API, same shape as SentenceTransformer.encode --
    def encode(self, texts, normalize_embeddings=True, task_type="RETRIEVAL_DOCUMENT", batch_size=None):
        single = isinstance(texts, str)
        items = [texts] if single else list(texts)
        if not items:
            return np.zeros((0, self.dim), dtype=np.float32)

        size = max(1, min(int(batch_size or self.batch_size), 100))
        rows = []
        for start in range(0, len(items), size):
            rows.extend(self._batch(items[start:start + size], task_type))
            if start + size < len(items) and DELAY > 0:
                time.sleep(DELAY)       # gentle on free-tier per-minute limits

        vectors = np.asarray(rows, dtype=np.float32)
        if normalize_embeddings:
            vectors = _normalize(vectors)
        return vectors[0] if single else vectors

    # -- internals --
    def _request(self, text, task_type):
        body = {"model": f"models/{self.model}", "content": {"parts": [{"text": text}]}}
        if task_type:
            body["taskType"] = task_type
        # outputDimensionality is only supported by the newer gemini-embedding-* models.
        if self.model.startswith("gemini-embedding") and self.dim:
            body["outputDimensionality"] = self.dim
        return body

    def _batch(self, texts, task_type):
        url = f"{self.base_url}/models/{self.model}:batchEmbedContents"
        data = self._post(url, {"requests": [self._request(t, task_type) for t in texts]})
        return [e["values"] for e in data["embeddings"]]

    def _post(self, url, body):
        headers = {"x-goog-api-key": self.api_key, "Content-Type": "application/json"}
        last = None
        for attempt in range(RETRIES + 1):
            retry_after = None
            try:
                r = requests.post(url, headers=headers, json=body, timeout=TIMEOUT)
                if r.ok:
                    return r.json()
                last = RuntimeError(self._error(r))
                if r.status_code not in RETRY_CODES:
                    raise last
                retry_after = r.headers.get("Retry-After")
            except requests.RequestException as e:
                last = e
            if attempt < RETRIES:
                time.sleep(self._wait(attempt, retry_after))
        raise last

    @staticmethod
    def _wait(attempt, retry_after):
        if retry_after:
            try:
                return min(60.0, max(0.0, float(retry_after)))
            except ValueError:
                pass
        return min(60.0, 2 ** attempt) + random.random()

    @staticmethod
    def _error(response):
        detail = (response.text or "")[:500]
        message = f"Gemini embedding API error {response.status_code}: {detail}"
        if response.status_code == 404:
            message += " | Model not found: try EMBED_MODEL=embedding-001"
        elif response.status_code == 400 and "dimension" in detail.lower():
            message += " | Try EMBED_DIM=768"
        elif response.status_code == 403:
            message += " | Check that the key is valid and the Generative Language API is enabled"
        return message
