"""Endpoints de optimización (MVP).

- ``GET  /api/escenario-base``: parámetros del escenario del enunciado,
  listos para precargar el formulario.
- ``POST /api/optimizar``: ejecuta la optimización con los parámetros
  recibidos y devuelve la solución con sus certificados.

Semántica HTTP (Fase 2 §7.2, adaptada al MVP sin persistencia):
- 200: conclusión matemática del solver (óptimo, inviable o no acotado
  son resultados legítimos, no errores).
- 422: parámetros de negocio inválidos o cuerpo que viola el contrato.
- 500: fallo técnico del solver o error interno (nunca se ocultan).
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api.schemas.entrada import EscenarioBaseSalida, PeticionOptimizacion
from app.services import ejecutar_optimizacion, escenario_base_como_peticion

router = APIRouter(prefix="/api", tags=["optimización"])


@router.get("/escenario-base", response_model=EscenarioBaseSalida)
def obtener_escenario_base() -> dict:
    """Parámetros del escenario base del enunciado (fuente: el núcleo)."""
    return escenario_base_como_peticion()


@router.post("/optimizar")
def optimizar(peticion: PeticionOptimizacion) -> dict:
    """Resuelve el modelo PL del escenario recibido.

    El cuerpo lleva productos, recursos y consumos; la respuesta trae el
    estado del solver, las cantidades óptimas, el margen, el análisis de
    restricciones (activas, holguras, precios duales), la verificación
    independiente, la utilización de recursos, el certificado de
    optimalidad por enumeración de vértices (cuando aplica) y la
    interpretación empresarial.
    """
    return ejecutar_optimizacion(peticion)
