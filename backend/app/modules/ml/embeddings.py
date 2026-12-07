"""Multilingual embedding adapter (stub in dev/CI, local sentence-transformers in prod)."""

from __future__ import annotations

import hashlib
import math
import re
from functools import lru_cache
from typing import Any

from app.core.config import get_settings

EMBEDDING_DIM = 384


def _stub_embed_text(text: str) -> list[float]:
    """Deterministic 384-d unit vector via character n-gram hashing (supports UTF-8/Devanagari)."""
    vec = [0.0] * EMBEDDING_DIM
    cleaned = re.sub(r"\s+", " ", text.lower().strip())
    if not cleaned:
        vec[0] = 1.0
        return vec

    tokens = cleaned.split(" ")
    ngrams: list[str] = list(tokens)
    for tok in tokens:
        for n in (3, 4):
            if len(tok) >= n:
                for i in range(len(tok) - n + 1):
                    ngrams.append(tok[i : i + n])

    for gram in ngrams:
        digest = hashlib.sha256(gram.encode("utf-8")).digest()
        idx = int.from_bytes(digest[:2], "big") % EMBEDDING_DIM
        sign = 1.0 if (digest[2] & 1) == 0 else -1.0
        vec[idx] += sign

    norm = math.sqrt(sum(v * v for v in vec))
    if norm == 0.0:
        vec[0] = 1.0
        return vec
    return [round(v / norm, 6) for v in vec]


@lru_cache(maxsize=1)
def _load_local_model(model_name: str) -> Any:
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(model_name)


def embed_texts(texts: list[str]) -> tuple[str, list[list[float]]]:
    """Embed texts using configured EMBEDDING_PROVIDER (`stub` or `local`)."""
    settings = get_settings()
    if settings.EMBEDDING_PROVIDER == "local":
        model = _load_local_model(settings.EMBEDDING_MODEL)
        vectors = model.encode(texts, normalize_embeddings=True)
        return settings.EMBEDDING_MODEL, [[float(x) for x in row] for row in vectors]

    return f"stub:{settings.EMBEDDING_MODEL}", [_stub_embed_text(t) for t in texts]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return float(dot / (na * nb))
