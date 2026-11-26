"""Configuración de la aplicación desde variables de entorno.

Convención: cada ajuste se lee de una variable de entorno con prefijo
``OPTILACTEOS_`` (p. ej. ``OPTILACTEOS_CORS_ORIGENES``). No hay secretos
en el código; la persistencia (Fase 5) añadirá aquí la cadena de conexión.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

#: Raíz del repositorio (optilacteos/), derivada de la ubicación de este
#: archivo: backend/app/config.py -> backend/app -> backend -> optilacteos.
RAIZ_PROYECTO = Path(__file__).resolve().parents[2]


class Ajustes(BaseSettings):
    """Ajustes de ejecución de la API y del frontend servido."""

    model_config = SettingsConfigDict(
        env_prefix="OPTILACTEOS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Identidad de la aplicación.
    nombre_app: str = "OptiLácteos API"
    version_api: str = "0.1.0"

    # Frontend estático servido por la propia API (monolito de la Fase 2 §2).
    ruta_frontend: Path = RAIZ_PROYECTO / "frontend"

    # Orígenes CORS permitidos, separados por coma. El frontend se sirve
    # desde el mismo origen, por lo que el valor solo importa para
    # pruebas externas o despliegues separados ("*" lo permite todo).
    cors_origenes: str = "*"

    @property
    def lista_cors(self) -> list[str]:
        return [o.strip() for o in self.cors_origenes.split(",") if o.strip()]


@lru_cache
def obtener_ajustes() -> Ajustes:
    """Instancia única de los ajustes (cacheada por proceso)."""
    return Ajustes()
