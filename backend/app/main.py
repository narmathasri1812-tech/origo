import logging
import uuid
from fastapi import FastAPI, Request, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.datastructures import MutableHeaders
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from app.core.config import get_settings
from app.db.session import engine
from app.routers import auth, examples, profile, discovery, analysis
from app.routers import planning, assistance, admin

logger = logging.getLogger(__name__)
settings = get_settings()
app = FastAPI(title="ProjectPath AI", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=[settings.frontend_origin],
                   allow_credentials=True, allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
                   allow_headers=["Content-Type", "X-ProjectPath-Request"])


def error_response(request, status, message, code, fields=None):
    payload = {"message": message, "code": code, "request_id": request.state.request_id}
    if fields:
        payload["fields"] = fields
    return JSONResponse(payload, status_code=status)


class ApiBoundary:
    """Bound request bodies even if a proxy omits Content-Length."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope["path"].startswith("/api/v1/"):
            return await self.app(scope, receive, send)
        request = Request(scope)
        request.state.request_id = uuid.uuid4().hex

        async def headers(message):
            if message["type"] == "http.response.start":
                values = MutableHeaders(scope=message)
                values["X-Request-ID"] = request.state.request_id
                values["Cache-Control"] = "no-store"
                values["X-Content-Type-Options"] = "nosniff"
            await send(message)

        if scope["method"] not in {"POST", "PUT", "PATCH", "DELETE"}:
            return await self.app(scope, receive, headers)
        try:
            length = int(request.headers.get("content-length", "0"))
            if length < 0:
                raise ValueError()
        except ValueError:
            return await error_response(request, 400, "Invalid request.", "invalid_request")(scope, receive, headers)
        too_large = error_response(request, 413, "Request is too large.", "request_too_large")
        if length > 65536:
            return await too_large(scope, receive, headers)
        body = bytearray()
        while True:
            event = await receive()
            if event["type"] == "http.disconnect":
                return
            if len(body) + len(event.get("body", b"")) > 65536:
                return await too_large(scope, receive, headers)
            body.extend(event.get("body", b""))
            if not event.get("more_body"):
                break
        pending = True

        async def replay():
            nonlocal pending
            if pending:
                pending = False
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return await receive()

        await self.app(scope, replay, headers)


@app.middleware("http")
async def request_guard(request: Request, call_next):
    if not hasattr(request.state, "request_id"):
        request.state.request_id = uuid.uuid4().hex
    # A non-simple custom header + exact Origin validation blocks cross-site form submissions.
    # CORS only allows the designated frontend, so other browser origins cannot set the header.
    if request.url.path.startswith("/api/v1/") and request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        origin = request.headers.get("origin")
        if request.headers.get("x-projectpath-request") != "1" or (origin and origin != settings.frontend_origin):
            return error_response(request, 403, "Request was not permitted. Refresh and try again.", "csrf_rejected")
    try:
        response = await call_next(request)
    except SQLAlchemyError:
        logger.error("Database request failed; request_id=%s", request.state.request_id)
        response = error_response(request, 503, "Database unavailable. Please try again.", "database_unavailable")
    except Exception:
        logger.error("Unexpected request failure; request_id=%s", request.state.request_id)
        response = error_response(request, 500, "Unexpected server error. Please retry.", "internal_error")
    return response


app.add_middleware(ApiBoundary)


@app.exception_handler(StarletteHTTPException)
async def http_error(request, exc):
    return error_response(request, exc.status_code, str(exc.detail), f"http_{exc.status_code}")


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    fields = {}
    for item in exc.errors():
        key = ".".join(str(x) for x in item["loc"] if x != "body")
        fields[key] = item["msg"].removeprefix("Value error, ")
    return error_response(request, 422, "Check the highlighted fields and try again.", "validation_error", fields)


@app.get("/api/v1/health")
def health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(503, "Database unavailable.")
    return {"status": "ok", "database": "connected"}


app.include_router(auth.router, prefix="/api/v1")
app.include_router(profile.router, prefix="/api/v1")
app.include_router(examples.router, prefix="/api/v1")
app.include_router(discovery.router, prefix="/api/v1")
app.include_router(analysis.router, prefix="/api/v1")
app.include_router(planning.router, prefix="/api/v1")
app.include_router(assistance.router, prefix="/api/v1")

app.include_router(admin.router, prefix="/api/v1")
