"""Endpoint de salud: ``GET /api/salud``.

Verifica de verdad, no de palabra: importa el núcleo, confirma que el
binario CBC empaquetado con PuLP está disponible y reporta la versión
de la API. No toca la base de datos porque el MVP no tiene persistencia
(diferencia documentada frente al diseño de la Fase 2).
"""

from __future__ import annotations

import pulp
from fastapi import APIRouter

from app.config import obtener_ajustes

router = APIRouter(tags=["salud"])


@router.get("/salud")
def salud() -> dict:
    """Estado operativo de la API y del motor de optimización."""
    ajustes = obtener_ajustes()

    clase_solver = getattr(pulp, "PULP_CBC_CMD", None) or pulp.COIN_CMD
    ruta_cbc = clase_solver(msg=False).available()  # ruta del binario o None

    return {
        "estado": "ok" if ruta_cbc else "degradado",
        "aplicacion": ajustes.nombre_app,
        "version_api": ajustes.version_api,
        "motor": "PuLP + CBC",
        "version_pulp": pulp.__version__,
        "solver_disponible": bool(ruta_cbc),
        "persistencia": "no incluida en el MVP",
    }
