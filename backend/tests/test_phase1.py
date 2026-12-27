from datetime import timedelta
from sqlalchemy import select
from app.models.entities import User, Session, utc_now


def register(client, email="student@example.com", name="Test Student"):
    return client.post("/api/v1/auth/register", json={"full_name":name,"email":email,"password":"Strong_Test_123"})


def login(client, email="student@example.com", password="Strong_Test_123"):
    return client.post("/api/v1/auth/login", json={"email":email,"password":password})


def test_example_access(client):
    path = "/api/v1/examples/revision"
    assert client.get(path).status_code == 401
    assert register(client).status_code == 201
    assert client.get(path).json()["scope"]
    assert client.get("/api/v1/examples/missing").status_code == 404
    client.post("/api/v1/auth/logout")
    assert client.get(path).status_code == 401


def test_registration_login_logout(client, database):
    response = register(client)
    assert response.status_code == 201, response.text
    assert "httponly" in response.headers["set-cookie"].lower()
    assert "samesite=lax" in response.headers["set-cookie"].lower()
    assert "password_hash" not in response.json()
    token = client.cookies["projectpath_session"]
    with database() as db:
        user = db.scalar(select(User))
        assert user.password_hash.startswith("$argon2id$")
        assert "Strong_Test_123" not in user.password_hash
        assert db.scalar(select(Session)).token_hash != token
    assert client.get("/api/v1/auth/me").status_code == 200
    assert client.post("/api/v1/auth/logout").status_code == 204
    assert client.get("/api/v1/profile").status_code == 401
    client.cookies.set("projectpath_session",token,domain="testserver.local",path="/")
    assert client.get("/api/v1/auth/me").status_code == 401
    assert login(client).status_code == 200
    assert client.cookies["projectpath_session"] != token


def test_invalid_and_duplicate(client):
    assert register(client).status_code == 201
    assert register(client, "STUDENT@example.com").status_code == 409
    assert login(client,password="wrong").status_code == 401
    result=client.post("/api/v1/auth/register",json={"full_name":"A","email":"not-email","password":"short"})
    assert result.status_code==422
    assert "password" in result.json()["fields"]
    assert result.json()["request_id"]
    assert "short" not in result.text


def test_protected_and_csrf(client):
    assert client.get("/api/v1/profile").status_code==401
    assert client.put("/api/v1/profile",json={}).status_code==401
    result=client.post("/api/v1/auth/register",headers={"Origin":"https://malicious.example"},json={})
    assert result.status_code==403
    assert client.post("/api/v1/auth/register",headers={"X-ProjectPath-Request":""},json={}).status_code==403


def test_profile_persistence_and_isolation(client):
    assert register(client).status_code==201
    profile=client.get("/api/v1/profile").json()
    assert profile["full_name"]=="Test Student"
    data={"full_name":"Updated Name","institution":"College","degree":"B.Sc.","department":"CS","year":"3rd year",
          "skills":[{"name":"Python","proficiency":"Intermediate"}],"interests":["AI"],"domains":["Education"],
          "career_goal":"ML engineer","sdgs":[4,8],"difficulty":"Intermediate","weekly_hours":10,"deadline":"2027-03-20","budget":0,"team_size":2}
    assert client.put("/api/v1/profile",json=data).status_code==200
    assert client.get("/api/v1/auth/me").json()["full_name"]=="Updated Name"
    assert client.post("/api/v1/auth/logout").status_code==204
    assert register(client,"other@example.com","Other Student").status_code==201
    assert client.get("/api/v1/profile").json()["skills"]==[]
    assert client.put("/api/v1/profile",json={"user_id":1}).status_code==422
    assert client.put("/api/v1/profile",json={"institution":"Other college"}).status_code==200
    assert client.post("/api/v1/auth/logout").status_code==204
    assert login(client).status_code==200
    saved=client.get("/api/v1/profile").json()
    assert all(saved[key]==value for key,value in data.items())


def test_profile_validation_and_expired_session(client,database):
    assert register(client).status_code==201
    assert client.put("/api/v1/profile",json={"sdgs":[18],"weekly_hours":0}).status_code==422
    assert client.put("/api/v1/profile",json={"skills":[{"name":"Python","proficiency":"Beginner"},{"name":"python","proficiency":"Advanced"}]}).status_code==422
    assert client.put("/api/v1/profile",json={"deadline":"2026-02-30"}).status_code==422
    with database() as db:
        session=db.scalar(select(Session))
        session.expires_at=utc_now()-timedelta(seconds=1)
        db.commit()
    assert client.get("/api/v1/auth/me").status_code==401
