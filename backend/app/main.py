import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.api import router
from app.arena.api import router as arena_router
from app.audits.api import router as audit_router
from app.core.config import get_settings
from app.core.middleware import RequestMiddleware
from app.db.session import engine
from app.evaluation.api import router as evaluation_router
from app.workspace import router as workspace_router

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("blindspot")


@asynccontextmanager
async def lifespan(app):
    get_settings().require_secret()
    yield
    engine.dispose()


app = FastAPI(
    title="Blindspot Policy Intelligence",
    version="1.0.0",
    lifespan=lifespan,
    description="Research evaluations of documented eligibility. No award decisions.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "Last-Event-ID"],
    allow_credentials=False,
    expose_headers=["X-Request-ID", "X-Run-ID"],
)
app.add_middleware(RequestMiddleware)
app.include_router(router)
app.include_router(audit_router)
app.include_router(arena_router)
app.include_router(evaluation_router)
app.include_router(workspace_router)


def error(request, status, code, message):
    return JSONResponse(
        {
            "error": {
                "code": code,
                "message": message,
                "request_id": getattr(request.state, "request_id", None),
            }
        },
        status_code=status,
    )


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException):
    return error(request, exc.status_code, "http_error", str(exc.detail))


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    return error(request, 422, "validation_error", "Request does not match the API schema")


@app.exception_handler(IntegrityError)
async def conflict_error(request: Request, exc: IntegrityError):
    return error(request, 409, "conflict", "Resource conflicts with existing data")


@app.exception_handler(SQLAlchemyError)
async def database_error(request: Request, exc: SQLAlchemyError):
    logger.error("Database operation failed")
    return error(request, 503, "database_unavailable", "Database operation unavailable")


@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc: Exception):
    logger.error("Unhandled application error")
    return error(request, 500, "internal_error", "Internal server error")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(503, "Database not ready") from exc
    return {"status": "ready", "database": "connected"}
