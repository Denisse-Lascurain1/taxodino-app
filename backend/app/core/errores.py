"""Respuestas de error genéricas y en español. Los detalles solo van al log."""

import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

registro = logging.getLogger("taxodino")

MENSAJES_VALIDACION = {
    "missing": "Campo obligatorio.",
    "string_too_short": "Es demasiado corto.",
    "string_too_long": "Es demasiado largo.",
    "string_pattern_mismatch": "Tiene un formato inválido.",
    "string_type": "Debe ser texto.",
    "int_parsing": "Debe ser un número entero.",
    "int_type": "Debe ser un número entero.",
    "greater_than_equal": "Es menor que el mínimo permitido.",
    "less_than_equal": "Es mayor que el máximo permitido.",
    "literal_error": "No es un valor permitido.",
    "enum": "No es un valor permitido.",
    "too_long": "Tiene demasiados elementos.",
    "json_invalid": "El cuerpo no es un JSON válido.",
    "extra_forbidden": "Campo no permitido.",
}

MENSAJES_HTTP = {
    status.HTTP_404_NOT_FOUND: "No encontrado.",
    status.HTTP_405_METHOD_NOT_ALLOWED: "Método no permitido.",
}


def _mensaje(error: dict) -> str:
    # Los errores propios (ValueError en validadores) ya vienen en español; Pydantic les antepone
    # "Value error, ".
    if error.get("type") == "value_error":
        return str(error.get("msg", "")).removeprefix("Value error, ") or "Valor inválido."
    return MENSAJES_VALIDACION.get(error.get("type", ""), "Valor inválido.")


def registrar_manejadores(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def validacion(_: Request, exc: RequestValidationError) -> JSONResponse:
        # Nunca se devuelve el valor enviado (podría ser una contraseña).
        errores = [
            {
                "campo": ".".join(
                    str(p) for p in e.get("loc", ()) if p not in ("body", "query", "path")
                ),
                "mensaje": _mensaje(e),
            }
            for e in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content={"detalle": "Datos inválidos.", "errores": errores},
        )

    @app.exception_handler(StarletteHTTPException)
    async def http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        if isinstance(exc.detail, dict):  # errores de validación propios: {"detalle", "errores"}
            return JSONResponse(
                status_code=exc.status_code, content=exc.detail, headers=exc.headers
            )
        detalle = exc.detail if isinstance(exc.detail, str) else "Error."
        if exc.status_code in MENSAJES_HTTP and detalle in ("Not Found", "Method Not Allowed"):
            detalle = MENSAJES_HTTP[exc.status_code]
        return JSONResponse(
            status_code=exc.status_code, content={"detalle": detalle}, headers=exc.headers
        )

    @app.exception_handler(Exception)
    async def inesperado(request: Request, exc: Exception) -> JSONResponse:
        registro.exception("Error no controlado en %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detalle": "Error interno."},
        )
