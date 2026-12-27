"""Opt-in local AI acceptance tests using a temporary database and synthetic evidence."""
import os
import pytest
from app.core.config import get_settings

pytestmark = pytest.mark.skipif(os.getenv("RUN_LOCAL_AI") != "1", reason="requires local Ollama")


def test_local_journey(client, monkeypatch):
    config = get_settings()
    monkeypatch.setattr(config, "mock_ai", False)
    monkeypatch.setattr(config, "llm_provider", "ollama")
    assert config.llm_model
    root = "/api/v1"

    def post(path, body=None):
        response = client.post(root + path, json=body)
        assert response.is_success, (path, response.text[:300])
        result = response.json()
        print(path, str(result)[:160], flush=True)
        return result

    post("/auth/register", {"full_name": "Test Student", "email": "test@example.com", "password": "Local_Test123"})
    client.put(root + "/profile", json={"domains": ["Education"], "interests": ["Study planning"],
        "skills": [{"name": "Python", "proficiency": "Intermediate"}],
        "sdgs": [4], "team_size": 2, "weekly_hours": 8, "budget": 0})
    batch = post("/recommendations")
    assert batch["model"].startswith("ollama/") and len(batch["ideas"]) >= 3
    first = batch["ideas"][0]
    project = post("/projects", {key: first[key] for key in ("title","problem","abstract","features","domain","sdg")})
    path = "/projects/" + str(project["id"])
    fixtures = [dict(source_type="GitHub", source_id="github:fixture/" + str(n),
                     title="Study planner " + str(n), url="https://example.org/" + str(n),
                     excerpt=text, details={}) for n, text in enumerate([
        "A schedule for students to plan course assignments and track study progress.",
        "Education dashboard with personalized quiz feedback and revision reminders."])]
    monkeypatch.setattr("app.routers.discovery.search", lambda *_: ({"GitHub": "fixture"}, fixtures))
    search = post(path + "/research", {"query": "Study", "version": 1})
    target = {"version": 1, "search_id": search["search_id"]}
    for action in ["similarity", "innovation", "ideas"]:
        report = post(path + "/" + action, target)
        target["parent_id"] = report["id"]
    assert len(report["alternatives"]) >= 2
    post(path + "/revisions", dict(target, alternative=0))
    assert post(path + "/plan")["model"].startswith("ollama/")
    assert len(post(path + "/roadmap")["tasks"]) >= 2
    assert post(path + "/assistant", {"question":"What should I test first?"})[-1]["content"]["answer"]
    reply = post(path + "/assistant", {"mode":"code", "language":"Python",
        "question":"Show corrected Python code that returns zero when count is zero.",
        "code":"def mean(total, count): return total / count", "error":"ZeroDivisionError"})
    print("Code suggestion:", reply[-1]["content"]["code"][:240], flush=True)
    assert "if" in reply[-1]["content"]["code"]
    doc = post(path + "/documents")
    assert "## References" in doc["body"]
    assert client.get(root + f"/documents/{doc['id']}/export?format=pdf").content.startswith(b"%PDF-")
