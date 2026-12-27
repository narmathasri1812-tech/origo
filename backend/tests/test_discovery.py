import httpx
import pytest
from sqlalchemy import select
from app.models.discovery import Evidence, Revision, Run
from app.integrations.research import fetch
from app.core.config import get_settings

ROOT = "/api/v1"
PROJECTS = ROOT + "/projects"
IDEAS = ROOT + "/recommendations"


def signup(client, email="one@example.com"):
    assert client.post(ROOT + "/auth/register", json={
        "full_name": "Student One", "email": email, "password": "Private_Test_123"
    }).status_code == 201


@pytest.fixture(autouse=True)
def local(monkeypatch):
    monkeypatch.setattr(get_settings(), "mock_ai", True)
    monkeypatch.setattr(get_settings(), "github_token", "")


def create(client):
    signup(client)
    assert client.post(IDEAS).status_code == 422
    client.put(ROOT + "/profile", json={"interests": ["History"], "domains": ["Learning"],
               "skills": [{"name": "Python", "proficiency": "Advanced"}],
               "weekly_hours": 2, "deadline": "2020-01-01"})
    batch = client.post(IDEAS).json()
    assert batch["model"] == "mock-v1" and len(batch["ideas"]) == 4
    assert batch == client.get(IDEAS).json()[0]
    idea = batch["ideas"][0]
    assert "History" in idea["title"] and "Python" in idea["matched"]
    assert idea["capacity"] == 0 and idea["components"][2] == 0
    brief = {k: idea[k] for k in ("title", "features", "domain", "sdg", "problem", "abstract")}
    assert client.post(PROJECTS, json=dict(**brief, user_id=9)).status_code == 422
    saved = client.post(PROJECTS, json=brief).json()
    return PROJECTS + "/" + str(saved["id"]), brief


def test_ownership(client):
    assert client.get(PROJECTS).status_code == client.post(IDEAS).status_code == 401
    path, brief = create(client)
    client.post(ROOT + "/auth/logout")
    signup(client, "two@example.com")
    assert client.get(PROJECTS).json() == client.get(IDEAS).json() == []
    assert client.get(path).status_code == client.delete(path).status_code == 404
    assert client.patch(path, json=dict(**brief, version=1)).status_code == 404
    assert client.get(path + "/research").status_code == 404
    assert client.post(path + "/research", json={"query": "abc", "version": 1}).status_code == 404


def test_persistence_cache_and_revision(client, database, monkeypatch):
    path, brief = create(client)
    calls = []

    def provider(url, **kwargs):
        calls.append(url)
        if "github" in url:
            entry = {"full_name": "example/demo", "description": "Sample"}
            payload = {"items": [entry, entry]}
        else:
            payload = {"message": {"items": [{"title": ["Sample paper"], "DOI": "10.1234/DEMO"}]}}
        return httpx.Response(200, json=payload, request=httpx.Request("GET", url))

    monkeypatch.setattr(httpx, "get", provider)
    endpoint = path + "/research"
    data = {"query": "History", "version": 1}
    report = client.post(endpoint, json=data).json()
    assert len(report["results"]) == 2
    assert report["results"][1]["url"] == "https://doi.org/10.1234/demo"
    assert client.post(endpoint, json=data).json()["cached"] and len(calls) == 2
    assert client.get(endpoint).json()["results"] == report["results"]
    brief.update(version=1, title="Updated")
    assert client.patch(path, json=brief).json()["version"] == 2
    assert client.get(endpoint).json()["version"] == 1
    assert client.post(endpoint, json=data).status_code == 409
    assert client.patch(path, json=brief).status_code == 409
    assert client.delete(path).status_code == 204
    with database() as db:
        assert db.scalar(select(Revision)) is None
        assert db.scalar(select(Evidence)) is None


def test_provider_failures(monkeypatch):
    for code, status in [(200, "no results"), (429, "quota reached"), (503, "unavailable")]:
        monkeypatch.setattr(httpx, "get", lambda url, **kw: httpx.Response(
            code, json={"items": []}, request=httpx.Request("GET", url)))
        assert fetch("GitHub", "test", 1, "") == (status, [])

    def timeout(*args, **kwargs):
        raise httpx.ReadTimeout("timeout")

    monkeypatch.setattr(httpx, "get", timeout)
    assert fetch("Crossref", "test", 1, "") == ("timed out", [])


def test_malformed_generation(client, database, monkeypatch):
    signup(client)
    client.put(ROOT + "/profile", json={"domains": ["Learning"]})
    config = get_settings()
    monkeypatch.setattr(config, "mock_ai", False)
    monkeypatch.setattr(config, "llm_model", "fixture")
    monkeypatch.setattr(config, "llm_api_key", "fixture")
    monkeypatch.setattr(httpx, "post", lambda url, **kw: httpx.Response(
        200, json={"candidates": []}, request=httpx.Request("POST", url)))
    assert client.post(IDEAS).status_code == 502
    assert client.get(IDEAS).json() == []
    with database() as db:
        assert db.scalar(select(Run)).status == "failed"
