from datetime import datetime, timezone
from app.core.config import get_settings
from app.routers.discovery import timestamp
from app.production import check_settings
import pytest


def test_production_guard():
    settings = get_settings().model_copy(update={"database_url": "sqlite:///test.db",
                                                  "cookie_secure": False, "mock_ai": True})
    with pytest.raises(RuntimeError):
        check_settings(settings)
    settings.frontend_origin = "https://study.example"
    settings.cookie_secure = True
    with pytest.raises(RuntimeError):
        check_settings(settings)
    settings.database_url = "postgresql://db/projectpath"
    check_settings(settings)
    settings.mock_ai = False
    settings.llm_api_key = ""
    with pytest.raises(RuntimeError):
        check_settings(settings)


def test_timestamp_normalization():
    expected = datetime(2026, 12, 26, 8, tzinfo=timezone.utc)
    assert timestamp(datetime.fromisoformat("2026-12-26T13:30:00+05:30")) == expected
    assert timestamp(datetime(2026, 12, 26, 8)) == expected


def test_streamed_size_and_safe_errors(client):
    for content in [b"x" * 65537, iter([b"x" * 40000, b"y" * 30000])]:
        response = client.post("/api/v1/auth/login", content=content)
        assert response.status_code == 413
        assert response.json()["request_id"] == response.headers["x-request-id"]
        assert response.headers["cache-control"] == "no-store"
    response = client.post("/api/v1/auth/register", headers={"Origin": "https://other.example"})
    assert response.status_code == 403
    assert "access-control-allow-origin" not in response.headers


def test_secure_session_cookie(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "cookie_secure", True)
    response = client.post("/api/v1/auth/register", json={"email": "first@example.com",
                           "full_name": "First Student", "password": "Secure_test_123"})
    cookie = response.headers["set-cookie"].lower()
    assert all(flag in cookie for flag in ("httponly", "secure", "samesite=lax", "max-age="))


def test_skill_review(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "mock_ai", True)
    url = "/api/v1/profile/analyze"
    assert client.post(url).status_code == 401
    client.post("/api/v1/auth/register", json={"email": "first@example.com",
                "full_name": "First Student", "password": "Secure_test_123"})
    assert client.post(url).status_code == 422
    client.put("/api/v1/profile", json={"interests": ["Math"], "skills": [
        {"name": "Python", "proficiency": "Advanced"}, {"name": "SQL", "proficiency": "Beginner"}]})
    assert client.post(url).json()["priorities"] == ["SQL"]
    client.post("/api/v1/recommendations")
    review = client.post(url).json()
    assert review["strengths"] == ["Python"] and "SQL" in review["priorities"]
    assert "React" in review["gaps"]
    client.post("/api/v1/auth/logout")
    client.post("/api/v1/auth/register", json={"email": "second@example.com",
                "full_name": "Second Student", "password": "Secure_test_123"})
    assert client.post(url).status_code == 422
