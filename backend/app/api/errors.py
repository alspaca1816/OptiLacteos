"""Manejo centralizado de errores HTTP de la API.

Contrato uniforme de error (Fase 2 §7.2)::

    {"error": {"codigo": "...", "mensaje": "...", "detalles": [...]}}

Decisiones:
- ``ParametrosInvalidos`` (núcleo) -> 422 con la lista completa de errores
  de negocio en español: el usuario corrige el formulario de una sola vez.
- ``RequestValidationError`` (Pydantic/FastAPI) -> 422 con codigo
  CUERPO_INVALIDO: el cuerpo no respeta el contrato de entrada.
- ``ResultadoSolverFallido`` -> 500 con codigo ERROR_SOLVER: el proceso
  técnico falló; nunca se sustituye por datos simulados.
- Cualquier otra excepción -> 500 con identificador correlacionable; el
  detalle técnico queda en el log del servidor, no en la respuesta.
"""

from __future__ import annotations

import logging
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.optimization import ParametrosInvalidos

logger = logging.getLogger("optilacteos.api")


def _envelope(codigo: str, mensaje: str, detalles: list[str] | None = None) -> dict:
    return {"error": {"codigo": codigo, "mensaje": mensaje, "detalles": detalles or []}}


class ResultadoSolverFallido(Exception):
    """El núcleo devolvió ERROR_SOLVER: se expone como error 500 controlado.

    Lleva el resultado completo del núcleo para que la respuesta conserve
    la trazabilidad (fingerprint, mensaje técnico, interpretación).
    """

    def __init__(self, resultado_dict: dict) -> None:
        self.resultado = resultado_dict
        super().__init__(resultado_dict.get("mensaje") or "Fallo técnico del solver")


def registrar_manejadores(aplicacion: FastAPI) -> None:
    """Registra los manejadores de excepción sobre la aplicación dada."""

    @aplicacion.exception_handler(ParametrosInvalidos)
    async def _(request: Request, exc: ParametrosInvalidos):
        return JSONResponse(
            status_code=422,
            content=_envelope(
                codigo="PARAMETROS_INVALIDOS",
                mensaje=(
                    "Los parámetros del escenario violan las reglas de negocio. "
                    "Corrija los campos señalados e intente de nuevo."
                ),
                detalles=exc.errores,
            ),
        )

    @aplicacion.exception_handler(RequestValidationError)
    async def _(request: Request, exc: RequestValidationError):
        detalles = [
            f"Campo '{'.'.join(str(p) for p in err['loc'])}': {err['msg']}"
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content=_envelope(
                codigo="CUERPO_INVALIDO",
                mensaje=(
                    "El cuerpo de la petición no respeta el contrato de entrada "
                    "(campos ausentes o con tipo incorrecto)."
                ),
                detalles=detalles,
            ),
        )

    @aplicacion.exception_handler(ResultadoSolverFallido)
    async def _(request: Request, exc: ResultadoSolverFallido):
        cuerpo = _envelope(
            codigo="ERROR_SOLVER",
            mensaje=(
                "La optimización no pudo completarse por un fallo técnico del "
                "solver. No se generaron resultados."
            ),
            detalles=[exc.resultado.get("mensaje") or ""],
        )
        cuerpo["resultado"] = exc.resultado
        return JSONResponse(status_code=500, content=cuerpo)

    @aplicacion.exception_handler(Exception)
    async def _(request: Request, exc: Exception):
        identificador = uuid.uuid4().hex[:12]
        logger.exception("Error no controlado [%s] en %s %s",
                         identificador, request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content=_envelope(
                codigo="ERROR_INTERNO",
                mensaje=(
                    "Ocurrió un error interno inesperado. El incidente quedó "
                    f"registrado con el identificador {identificador}."
                ),
                detalles=[identificador],
            ),
        )
