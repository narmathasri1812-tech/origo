import math
import re
from collections import Counter

import httpx
from fastapi import HTTPException
from pydantic import BaseModel, Field, FiniteFloat
from app.services.provider import local_request


LOCAL = "local-tfidf-v1"
STOP = set("a an and as at by for from in into is of on or the to with this that are using".split())


def tokens(text):
    return [word for word in re.findall(r"\w+", text.casefold()) if word not in STOP]


def cosine(left, right):
    if len(left) != len(right) or not all(math.isfinite(x) for x in [*left, *right]):
        raise ValueError("Incompatible or non-finite vectors")
    a, b = math.hypot(*left), math.hypot(*right)
    if not a or not b:
        return None
    score = math.fsum((x / a) * (y / b) for x, y in zip(left, right))
    return max(-1.0, min(1.0, score))


def tfidf(texts):
    counts = [Counter(tokens(t)) for t in texts]
    frequency = Counter(word for row in counts for word in row)
    weights = {word: 1 + math.log((1 + len(texts)) / (1 + n)) for word, n in frequency.items()}
    return [[row[word] * weight for word, weight in weights.items()] for row in counts]


class Embedding(BaseModel):
    values: list[FiniteFloat] = Field(min_length=1, max_length=8192)


class Batch(BaseModel):
    embeddings: list[Embedding]


class LocalBatch(BaseModel):
    model: str
    embeddings: list[list[FiniteFloat]]


def local_embeddings(texts, config):
    # Embed all windows in a single model call. Average windows per document.
    windows, counts = [], []
    for text in texts:
        words = text.split()
        pieces = [" ".join(words[i:i+96]) for i in range(0, len(words), 96)]
        windows.extend(pieces)
        counts.append(len(pieces))
    if not windows:
        return [[] for _ in texts]
    for _ in range(config.provider_retries + 1):
        try:
            batch = LocalBatch.model_validate(local_request(config, "embed", {
                "model": config.embedding_model, "input": windows, "truncate": False,
                "keep_alive": "5m", "options": {"num_thread": 4},
            }))
            vectors = batch.embeddings
            if batch.model != config.embedding_model or len(vectors) != len(windows):
                continue
            size = len(vectors[0])
            if not 1 <= size <= 8192 or any(len(v) != size for v in vectors):
                continue
            result, offset = [], 0
            for count in counts:
                group = vectors[offset:offset+count]
                result.append([math.fsum(column) / count for column in zip(*group)]
                              if count else [0.0] * size)
                offset += count
            return result
        except (ValueError, OverflowError):
            continue
    raise HTTPException(502, "Local embedding model returned invalid vectors. Try again.")


def embed(texts, config):
    if config.mock_ai or not config.embedding_model:
        return LOCAL, tfidf(texts)
    name = config.embedding_model
    if config.llm_provider == "ollama":
        return "ollama/" + name, local_embeddings(texts, config)
    if not config.llm_api_key or not re.fullmatch(r"[a-zA-Z0-9.-]{1,100}", name):
        raise HTTPException(503, "Configure the embedding model and server key.")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{name}:batchEmbedContents"
    requests = [{"model": "models/" + name, "content": {"parts": [{"text": t}]}} for t in texts]
    for _ in range(config.provider_retries + 1):
        try:
            response = httpx.post(url, json={"requests": requests}, timeout=config.provider_timeout,
                                  headers={"x-goog-api-key": config.llm_api_key})
            if response.status_code == 429:
                raise HTTPException(429, "Embedding quota reached. Try later.")
            response.raise_for_status()
            batch = Batch.model_validate_json(response.content)
            vectors = [item.values for item in batch.embeddings]
            if len(vectors) == len(texts) and len({len(v) for v in vectors}) == 1:
                return "gemini/" + name, vectors
        except (httpx.HTTPError, ValueError):
            continue
    raise HTTPException(502, "Embedding request failed or returned invalid vectors.")


def compare(brief, records, config):
    project = " ".join([brief["title"], brief["abstract"], brief["problem"], *brief["features"]])
    candidates = [row.title + " " + row.excerpt for row in records]
    model, vectors = embed([project, *candidates], config)
    ranked = []
    for record, text, vector in zip(records, candidates, vectors[1:]):
        score = cosine(vectors[0], vector)
        band = ("unknown" if score is None else "high" if score >= .8
                else "moderate" if score >= .6 else "low")
        words = set(tokens(text))
        matched, differences = [], []
        for feature in brief["features"]:
            required = set(tokens(feature))
            target = matched if required and required <= words else differences
            target.append(feature)
        ranked.append(dict(source_id=record.source_id, score=score, band=band, matched=matched,
                           differences=differences, overlap=sorted(words & set(tokens(project)))[:12]))
    ranked.sort(key=lambda r: r["score"] if r["score"] is not None else -2, reverse=True)
    return model, {"ranked": ranked}
