import httpx
import pytest
from fastapi import HTTPException
from app.core.config import Settings
from app.services.assistance import Reply
from app.services.provider import structured


def local():
    return Settings(_env_file=None, mock_ai=False, llm_provider="ollama",
                    llm_model="example", llm_api_key="do-not-forward", ollama_port=11437)


def test_local_request_no_credentials(monkeypatch):
    attempts = []

    def post(client, url, **kwargs):
        assert url == "http://127.0.0.1:11437/api/chat"
        assert "do-not-forward" not in str(kwargs)
        assert kwargs["json"]["stream"] is False
        attempts.append(url)
        value = "invalid" if len(attempts) == 1 else Reply(
            answer="Try a small test.", assumptions="Unknown.", action="Check.", verification="Compare."
        ).model_dump_json()
        return httpx.Response(200, json={"message": {"content": value}})

    monkeypatch.setattr(httpx.Client, "post", post)
    assert structured(local(), "test", Reply, {}).answer == "Try a small test."
    assert len(attempts) == 2


@pytest.mark.parametrize("code, expected", [(429, 429), (404, 503), (500, 502)])
def test_local_errors(monkeypatch, code, expected):
    monkeypatch.setattr(httpx.Client, "post", lambda *a, **kw: httpx.Response(code, text="private"))
    with pytest.raises(HTTPException) as error:
        structured(local(), "test", Reply, {})
    assert error.value.status_code == expected
    assert "private" not in error.value.detail


def test_timeout_does_not_fall_back(monkeypatch):
    def timeout(*a, **kw):
        raise httpx.ReadTimeout("private")
    monkeypatch.setattr(httpx.Client, "post", timeout)
    with pytest.raises(HTTPException) as error:
        structured(local(), "test", Reply, {})
    assert error.value.status_code == 504
