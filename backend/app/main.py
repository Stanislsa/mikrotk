from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError
from uuid import uuid4
import re

from app.core.config import settings
from app.core.exceptions import ApiError
from app.core.logging import configure_logging, request_id_context
from app.api.v1 import api_router

app = FastAPI(title="Gestionnaire MikroTik API", version="0.1.0")
configure_logging(settings.log_level)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-CSRF-Token", "X-Request-ID"],
)


@app.middleware("http")
async def request_context(request: Request, call_next):
    supplied = request.headers.get("X-Request-ID", "")
    request_id = supplied if re.fullmatch(r"[A-Za-z0-9._:-]{1,64}", supplied) else str(uuid4())
    token = request_id_context.set(request_id)
    try:
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response
    finally:
        request_id_context.reset(token)


@app.exception_handler(ApiError)
async def api_error_handler(request: Request, exc: ApiError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.code, "message": exc.message, "details": exc.details}},
    )


@app.exception_handler(OperationalError)
async def database_unavailable_handler(request: Request, exc: OperationalError) -> JSONResponse:
    # Ne journalise pas l'exception brute: le driver peut y inclure des détails de connexion.
    return JSONResponse(
        status_code=503,
        content={"error": {"code": "database_unavailable", "message": "Service temporairement indisponible."}},
        headers={"Retry-After": "5"},
    )


@app.exception_handler(RequestValidationError)
async def request_validation_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    # Ne renvoie jamais le champ input fourni par Pydantic (il pourrait contenir un mot de passe).
    errors = [
        {"loc": list(error.get("loc", ())), "msg": error.get("msg", "Valeur invalide."),
         "type": error.get("type", "value_error")}
        for error in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": errors})


app.include_router(api_router, prefix=settings.api_v1_prefix)
