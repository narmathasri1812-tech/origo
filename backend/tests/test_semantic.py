"""Small, human-written ranking fixtures, independent of collected student data."""
import os
import pytest
from fastapi import HTTPException
from app.core.config import Settings
from app.services.similarity import cosine, embed, tfidf

CASES = [
    ("Recommend study topics using quiz mistakes", "Suggest revision subjects based on incorrect exam answers"),
    ("Identify crop diseases from leaf photos", "Detect plant infections in pictures of foliage"),
    ("Predict daily student attendance", "Forecast how many pupils will come to class each day"),
    ("Classify spam email", "Detect unwanted messages in an inbox"),
    ("Estimate electricity demand for campus buildings", "Forecast power usage at university facilities"),
    ("Accessible campus route planner for wheelchairs", "Find step-free paths for people with limited mobility"),
    ("Recommend jobs based on technical skills", "Match applicants to vacancies using programming experience"),
    ("Predict meals needed in the college canteen", "Forecast food portions in a university cafeteria"),
    ("Read handwritten invoices and extract totals", "Recognize amounts due on scanned bills"),
    ("Track books borrowed from a library", "Manage lending and returns of reading materials"),
]


def settings():
    return Settings(_env_file=None, llm_provider="ollama", mock_ai=False, ollama_port=11437,
                    embedding_model="all-minilm:22m")


def test_invalid_model_and_shape(monkeypatch):
    for response in [{"model": "wrong", "embeddings": [[1], [1]]},
                     {"model": "all-minilm:22m", "embeddings": [[1], [1, 2]]}]:
        monkeypatch.setattr("app.services.similarity.local_request", lambda *_: response)
        with pytest.raises(HTTPException) as exc:
            embed(["a", "b"], settings())
        assert exc.value.status_code == 502


def test_windows_and_empty_inputs(monkeypatch):
    def local(_, endpoint, body):
        assert endpoint == "embed" and len(body["input"]) == 3
        return {"model": body["model"], "embeddings": [[1, 0], [0, 1], [1, 0]]}
    monkeypatch.setattr("app.services.similarity.local_request", local)
    _, vectors = embed(["word " * 100, "other", ""], settings())
    assert vectors == [[.5, .5], [1, 0], [0, 0]]
    assert cosine(*vectors[1:]) is None


@pytest.mark.skipif(os.getenv("RUN_SEMANTIC") != "1", reason="requires local MiniLM")
def test_live_semantic_ranking():
    inputs, targets = zip(*CASES)
    texts = list(inputs + targets)
    name, vectors = embed(texts, settings())
    print(name, "dimensions", len(vectors[0]))
    assert len(vectors[0]) == 384
    for method, values in [("TF-IDF", tfidf(texts)), ("MiniLM", vectors)]:
        scores = [[cosine(x, y) for y in values[len(CASES):]] for x in values[:len(CASES)]]
        hits = sum(all(row[i] > score for j, score in enumerate(row) if i != j)
                   for i, row in enumerate(scores))
        print(method, "strict top-1", hits, "of", len(CASES))
        if method == "MiniLM":
            positive = [round(row[i], 3) for i, row in enumerate(scores)]
            negative = [s for i, row in enumerate(scores) for j, s in enumerate(row) if i != j]
            print("matching", positive, "max off-topic", round(max(negative), 3))
            assert hits >= 8
