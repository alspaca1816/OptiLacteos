"""Fábrica de la aplicación FastAPI de OptiLácteos (MVP).

Ensambla las capas diseñadas en la Fase 2: routers de la API, manejadores
de errores uniformes y el frontend estático servido desde el mismo origen
(monolito modular). El núcleo matemático ``app.optimization`` no se toca:
la API lo consume como una biblioteca.

Ejecución::

    cd backend
    uvicorn app.main:app --reload --port 8000
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.errors import registrar_manejadores
from app.api.routers import optimizacion, salud
from app.config import obtener_ajustes


def crear_aplicacion() -> FastAPI:
    """Construye la aplicación con sus routers, errores y estáticos."""
    ajustes = obtener_ajustes()

    aplicacion = FastAPI(
        title=ajustes.nombre_app,
        version=ajustes.version_api,
        description=(
            "Sistema web de optimización de la producción láctea mediante "
            "programación lineal (PuLP + CBC). MVP: optimización bajo "
            "demanda, sin persistencia."
        ),
    )

    # Routers de la API (registrados antes que los estáticos).
    aplicacion.include_router(salud.router, prefix="/api")
    aplicacion.include_router(optimizacion.router)

    # Manejadores de errores con el cuerpo uniforme de la Fase 2 §7.2.
    registrar_manejadores(aplicacion)

    # CORS: irrelevante en el despliegue same-origin por defecto; se
    # configura para pruebas externas o despliegues separados.
    if ajustes.lista_cors:
        aplicacion.add_middleware(
            CORSMiddleware,
            allow_origins=ajustes.lista_cors,
            allow_methods=["GET", "POST"],
            allow_headers=["Content-Type"],
        )

    # Frontend estático (Bootstrap 5 local, sin CDN): sirve index.html
    # en "/" y los recursos de /css, /js y /vendor.
    if ajustes.ruta_frontend.is_dir():
        aplicacion.mount(
            "/",
            StaticFiles(directory=ajustes.ruta_frontend, html=True),
            name="frontend",
        )

    return aplicacion


#: Instancia para uvicorn (``uvicorn app.main:app``).
app = crear_aplicacion()
