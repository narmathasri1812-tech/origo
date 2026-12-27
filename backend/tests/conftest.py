import os
import pytest
from sqlalchemy.engine import make_url
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from app.db.session import Base, get_db, make_engine
from app.main import app
from app.services import rate_limit


@pytest.fixture(autouse=True)
def test_providers(monkeypatch):
    from app.core.config import get_settings
    config = get_settings()
    monkeypatch.setattr(config, "mock_ai", True)
    monkeypatch.setattr(config, "llm_provider", "gemini")
    monkeypatch.setattr(config, "llm_api_key", "")
    monkeypatch.setattr(config, "embedding_model", "")
    monkeypatch.setattr(config, "github_token", "")


@pytest.fixture
def database(tmp_path):
    url = os.getenv("TEST_POSTGRES_URL")
    if url:
        parsed = make_url(url)
        if parsed.drivername != "postgresql+psycopg" or not (parsed.database or "").startswith("projectpath_test_"):
            pytest.fail("Use a dedicated projectpath_test_ database with psycopg.")
        engine = make_engine(url)
        with engine.connect() as connection:
            transaction = connection.begin()
            try:
                yield sessionmaker(bind=connection, expire_on_commit=False, join_transaction_mode="create_savepoint")
            finally:
                transaction.rollback()
        engine.dispose()
        return
    engine = make_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, expire_on_commit=False)
    engine.dispose()


@pytest.fixture
def client(database):
    def override():
        with database() as db:
            yield db
    app.dependency_overrides[get_db] = override
    rate_limit._attempts.clear()
    with TestClient(app, headers={"X-ProjectPath-Request":"1"}) as c:
        yield c
    app.dependency_overrides.clear()
