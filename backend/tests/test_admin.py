from app.core.config import get_settings

def test_admin_access(client, monkeypatch):
    assert client.get("/api/v1/admin/users").status_code == 401
    response = client.post("/api/v1/auth/register", json={
        "full_name":"Admin Tester","email":"admin@example.com","password":"Private_Test123"})
    assert response.status_code == 201
    monkeypatch.setattr(get_settings(), "admin_emails", "")
    assert client.get("/api/v1/admin/access").json() == {"allowed":False}
    assert client.get("/api/v1/admin/users").status_code == 403
    monkeypatch.setattr(get_settings(), "admin_emails", "admin@example.com")
    data = client.get("/api/v1/admin/users").json()
    assert data["total"] == 1
    assert data["users"][0]["active_sessions"] == 1
    assert "password_hash" not in data["users"][0]
    assert "token_hash" not in str(data)
