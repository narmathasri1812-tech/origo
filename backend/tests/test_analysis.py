import math

import httpx
import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app.core.config import get_settings
from app.models.discovery import Analysis
from app.services.innovation import validate_links
from app.services.similarity import cosine, tfidf, embed


def test_vectors():
    assert cosine([1, 2], [1, 2]) == pytest.approx(1)
    assert cosine([1], [-1]) == -1
    assert cosine([], []) is None
    assert cosine([0], [1]) is None
    for vector in ([1, 2], [math.nan], [math.inf]):
        with pytest.raises(ValueError):
            cosine([1], vector)
    a, b, c = tfidf(["quiz practice schedule", "quiz practice planner", "weather radar"])
    assert cosine(a, b) > cosine(a, c) == 0


def test_remote_contract(monkeypatch):
    config = get_settings()
    monkeypatch.setattr(config, "mock_ai", False)
    monkeypatch.setattr(config, "embedding_model", "fixture-v1")
    monkeypatch.setattr(config, "llm_api_key", "fixture")

    def provider(url, **kwargs):
        assert len(kwargs["json"]["requests"]) == 2
        return httpx.Response(200, request=httpx.Request("POST", url),
                              json={"embeddings": [{"values": [1, 0]}, {"values": [0, 1]}]})

    monkeypatch.setattr(httpx, "post", provider)
    assert embed(["a", "b"], config) == ("gemini/fixture-v1", [[1, 0], [0, 1]])
    with pytest.raises(HTTPException):
        validate_links(["real", "invented"], {"real"})


@pytest.fixture
def scenario(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "mock_ai", True)
    client.post("/api/v1/auth/register", json={"full_name": "Test Student", "email": "a@example.com",
                                               "password": "Strong_Test_123"})
    client.put("/api/v1/profile", json={"skills": [{"name": "Python", "proficiency": "Advanced"}]})
    brief = dict(title="Practice planner", domain="Education", problem="Practice scheduling",
                 abstract="Plan quiz practice", features=["Weekly review", "Study reminders"], sdg=4)
    project = client.post("/api/v1/projects", json=brief).json()
    base = "/api/v1/projects/" + str(project["id"]) + "/"
    records = [dict(source_type="GitHub", source_id="github:demo/" + name, title=name,
                    excerpt="Weekly review for quiz practice including scheduled quizzes.",
                    url="https://github.com/demo/" + name, details={}) for name in ["one", "two"]]
    monkeypatch.setattr("app.routers.discovery.search",
                        lambda *args: ({"GitHub": "live", "Crossref": "no results"}, records))
    report = client.post(base + "research", json={"query": "practice", "version": 1}).json()
    return base, {"version": 1, "search_id": report["search_id"]}, records


def test_full_workflow(client, database, scenario):
    base, target, records = scenario
    assert client.post(base + "innovation", json=target).status_code == 409
    sim = client.post(base + "similarity", json=target).json()
    assert sim["ranked"][0]["matched"] == ["Weekly review"]
    assert sim["ranked"][0]["differences"] == ["Study reminders"]
    assert client.get(base + "similarity").json() == sim
    target["parent_id"] = sim["id"]
    assessment = client.post(base + "innovation", json=target).json()
    assert assessment["score"] == pytest.approx(2.90)
    assert set(assessment["evidence_ids"]) == {r["source_id"] for r in records}
    target["parent_id"] = assessment["id"]
    options = client.post(base + "ideas", json=target).json()
    assert client.get(base + "analysis").json()["ideas"] == options
    target.update(parent_id=options["id"], alternative=1)
    result = client.post(base + "revisions", json=target)
    assert result.status_code == 201
    saved = client.get(base[:-1]).json()
    assert saved["version"] == 2
    assert saved["features"][-1] == options["alternatives"][1]["feature"]
    assert len(saved["refinement"]["sources"]) == 2
    assert client.get(base + "analysis").json()["outdated"]
    assert client.post(base + "revisions", json=target).status_code == 409
    assert client.delete(base[:-1]).status_code == 204
    with database() as db:
        assert db.scalar(select(Analysis)) is None


def test_incomplete_and_stale(client, scenario):
    base, target, rows = scenario
    rows.pop()
    report = client.post(base + "research", json={"query": "practice", "version": 1, "refresh": True}).json()
    assert client.post(base + "similarity", json=target).status_code == 409
    target["search_id"] = report["search_id"]
    sim = client.post(base + "similarity", json=target).json()
    target["parent_id"] = sim["id"]
    finding = client.post(base + "innovation", json=target).json()
    assert finding["score"] is None and finding["ratings"] is None
    client.post(base + "similarity", json=target)
    assert client.post(base + "innovation", json=target).status_code == 409
    assert client.get(base + "innovation").json() is None
    rows.clear()
    report = client.post(base + "research", json={"query": "empty", "version": 1}).json()
    target["search_id"] = report["search_id"]
    assert client.post(base + "similarity", json=target).status_code == 422


def test_reports_private(client, scenario):
    base, target, _ = scenario
    client.post(base + "similarity", json=target)
    client.post("/api/v1/auth/logout")
    assert client.get(base + "analysis").status_code == 401
    client.post("/api/v1/auth/register", json={"full_name": "Other Student", "email": "b@example.com",
                                               "password": "Strong_Test_123"})
    for name in ["similarity", "innovation", "ideas", "revisions"]:
        body = dict(target, alternative=0) if name == "revisions" else target
        assert client.post(base + name, json=body).status_code == 404
    for name in ["similarity", "innovation", "analysis"]:
        assert client.get(base + name).status_code == 404
