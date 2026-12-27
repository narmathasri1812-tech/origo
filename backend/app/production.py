"""Guard the production entry point against local development defaults."""
from urllib.parse import urlsplit

from app.core.config import get_settings


def check_settings(settings):
    url = urlsplit(settings.frontend_origin)
    if (url.scheme != "https" or not url.hostname or url.username or url.password
            or url.path or url.query or url.fragment or not settings.cookie_secure):
        raise RuntimeError("Production requires a single HTTPS origin and COOKIE_SECURE=true.")
    if not settings.normalized_database_url.startswith("postgresql+psycopg://"):
        raise RuntimeError("Production requires PostgreSQL.")
    if not settings.mock_ai and not (settings.llm_model and (settings.llm_provider == "ollama" or settings.llm_api_key)):
        raise RuntimeError("Configure live AI credentials or explicitly use mock mode.")


def create_app():
    check_settings(get_settings())
    from app.main import app
    return app
