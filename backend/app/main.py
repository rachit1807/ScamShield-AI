import logging
from collections import OrderedDict
from contextlib import asynccontextmanager
from time import monotonic

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from .admin_cli import provision_moderator
from .config import settings
from .db import Base, engine
from .ml.inference import model
from .routers import auth, community, scans

logger = logging.getLogger(__name__)


class Limits:
    def __init__(self, app):
        self.app = app
        self.windows = OrderedDict()

    async def __call__(self, scope, receive, send):
        if (
            scope["type"] != "http"
            or scope["method"] == "OPTIONS"
            or scope["path"] == "/api/health"
        ):
            await self.app(scope, receive, send)
            return
        path, method = scope["path"], scope["method"]
        group, limit = (
            ("auth", 15)
            if path.startswith("/api/auth/") and method == "POST"
            else (
                ("ocr", 8)
                if path == "/api/analyze/screenshot"
                else ("write", 55) if method != "GET" else ("read", 150)
            )
        )
        now = monotonic()
        key = ((scope.get("client") or ("unknown",))[0], group)
        while self.windows and next(iter(self.windows.values()))[0] <= now - 60:
            self.windows.popitem(last=False)
        entry = self.windows.get(key)
        if entry is None and len(self.windows) >= 10000:
            await JSONResponse(
                {"detail": "Request capacity reached. Try again shortly."}, 429
            )(scope, receive, send)
            return
        start, count = entry or (now, 0)
        if count >= limit:
            await JSONResponse(
                {"detail": "Too many requests. Try again shortly."},
                429,
                headers={"Retry-After": str(max(1, int(61 - (now - start))))},
            )(scope, receive, send)
            return
        self.windows[key] = (start, count + 1)
        if method in {"POST", "PUT", "PATCH"}:
            ceiling = settings().max_upload + 65536 if group == "ocr" else 65536
            data = bytearray()
            while True:
                chunk = await receive()
                if chunk["type"] == "http.disconnect":
                    return
                data.extend(chunk.get("body", b""))
                if len(data) > ceiling:
                    await JSONResponse({"detail": "Request is too large"}, 413)(
                        scope, receive, send
                    )
                    return
                if not chunk.get("more_body"):
                    break

            delivered = False

            async def replay():
                nonlocal delivered
                if delivered:
                    return await receive()
                delivered = True
                return {"type": "http.request", "body": bytes(data), "more_body": False}

            await self.app(scope, replay, send)
            return
        await self.app(scope, receive, send)


@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    model()
    config = settings()
    email = config.bootstrap_admin_email
    password = config.bootstrap_admin_password.get_secret_value()
    if email or password:
        if not email or not password:
            raise RuntimeError("Set both moderator bootstrap variables or remove both.")
        provision_moderator(email, password)
    yield


app = FastAPI(
    title="ScamShield AI",
    version="1.0.0",
    lifespan=lifespan,
    description="India-focused scam risk guidance. The scanner never visits submitted URLs.",
)
app.add_middleware(Limits)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings().origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def privacy_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc):
    return JSONResponse(
        {"detail": [{"loc": err["loc"], "msg": err["msg"]} for err in exc.errors()]},
        422,
    )


@app.get("/api/health", tags=["system"])
def health():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ok", "model_loaded": model() is not None}


for router in (auth.router, scans.router, community.router):
    app.include_router(router, prefix="/api")
