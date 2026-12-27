import pytest
from sqlalchemy import select

from app.core.config import get_settings
from app.models.workspace import Document, Message, Task


def signup(client, email):
    assert client.post("/api/v1/auth/register", json={"full_name": "Workspace Student",
        "email": email, "password": "Strong_Test_123"}).status_code == 201


@pytest.fixture
def project(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "mock_ai", True)
    signup(client, "student@example.com")
    brief = dict(title="Quiz diary", problem="Study scheduling", abstract="Review difficult topics",
                 domain="Education", sdg=4, features=["Practice calendar", "Quiz history"])
    saved = client.post("/api/v1/projects", json=brief).json()
    return "/api/v1/projects/" + str(saved["id"])


def test_plan_and_roadmap(project, client):
    path = project + "/roadmap"
    assert client.get(path).json()["progress"]["percent"] == 0
    assert client.post(path).status_code == 409
    plan = client.post(project + "/plan").json()
    assert plan["mvp"][0] == "Practice calendar" and plan["enhancements"]
    assert plan == client.get(project + "/plan").json()
    roadmap = client.post(path).json()
    first, second = roadmap["tasks"][:2]
    one, two = ["/api/v1/tasks/" + str(t["id"]) for t in (first, second)]
    assert client.patch(one, json={"dependency_ids": [second["id"]]}).status_code == 422
    assert client.patch(one, json={"dependency_ids": [99999]}).status_code == 422
    assert client.patch(two, json={"status": "done"}).status_code == 409
    assert client.patch(one, json={"status": "blocked"}).status_code == 422
    result = client.patch(one, json={"status": "done", "notes": "Checked", "priority": "low"}).json()
    assert result["progress"]["percent"] == 20
    assert client.patch(two, json={"status": "blocked", "blocker": "Need input"}).status_code == 200
    assert client.get("/api/v1/upcoming").json()[0]["next"] == "Review blocked tasks"
    new = client.post(path).json()
    assert new["version"] == 2 and new["progress"]["done"] == 1
    assert new["tasks"][0]["completed_at"] == result["tasks"][0]["completed_at"]
    assert new["tasks"][0]["notes"] == "Checked"
    assert new["tasks"][1]["dependency_ids"] == [new["tasks"][0]["id"]]
    assert new == client.get(path).json()
    assert client.patch(one, json={"status": "doing"}).status_code == 409


def test_chat_exports_and_privacy(project, client, database):
    client.post(project + "/plan")
    task = client.post(project + "/roadmap").json()["tasks"][0]
    chat = project + "/assistant"
    assert client.post(chat, json={"question": "Next step?"}).json()[1]["content"]["answer"].startswith("For Quiz diary")
    messages = client.post(chat, json={"mode": "code", "question": "Help fix division", "language": "Python",
        "code": "print('UNSAVED_INPUT')", "error": "ZeroDivisionError"}).json()
    assert "denominator" in messages[-1]["content"]["code"]
    assert "UNSAVED_INPUT" not in str(client.get(chat).json())
    docs = project + "/documents"
    draft = client.post(docs).json()
    assert "## References" in draft["body"] and "Practice calendar" in draft["body"]
    path = "/api/v1/documents/" + str(draft["id"])
    updated = client.patch(path, json={"body": "Revised text", "latest_version": 1}).json()
    assert client.patch(path, json={"body": "Stale", "latest_version": 1}).status_code == 409
    assert client.get(docs).json() == [updated, draft]
    download = "/api/v1/documents/" + str(updated["id"]) + "/export"
    assert client.get(download + "?format=md").text == "Revised text"
    pdf = client.get(download + "?format=pdf")
    assert pdf.content.startswith(b"%PDF-") and b"%%EOF" in pdf.content
    client.post("/api/v1/auth/logout")
    signup(client, "other@example.com")
    assert client.get("/api/v1/upcoming").json() == []
    for url in [chat, docs, project + "/plan", project + "/roadmap"]:
        assert client.get(url).status_code == 404
        assert client.post(url, json={"question": "hello"}).status_code == 404
    assert client.get(download).status_code == 404
    assert client.patch(path, json={"body": "Other", "latest_version": 2}).status_code == 404
    assert client.patch("/api/v1/tasks/" + str(task["id"]), json={"notes": "edit"}).status_code == 404
    client.post("/api/v1/auth/logout")
    client.post("/api/v1/auth/login", json={"email": "student@example.com", "password": "Strong_Test_123"})
    assert client.delete(project).status_code == 204
    with database() as db:
        for table in [Message, Document, Task]:
            assert db.scalar(select(table)) is None
