"""Fixtures compartidas de la suite de OptiLácteos.

- ``escenario``: parámetros del dominio del núcleo (pruebas matemáticas).
- ``cliente``: cliente de pruebas HTTP sobre la aplicación FastAPI real
  (pruebas de contrato e integración de la API).
- ``peticion_base``: cuerpo de POST /api/optimizar con el escenario base,
  obtenido del propio endpoint para no duplicar valores.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.optimization import escenario_base


@pytest.fixture
def escenario():
    """Escenario base del enunciado (datos simulados de la empresa)."""
    return escenario_base()


@pytest.fixture
def cliente() -> TestClient:
    """Cliente de pruebas sobre la aplicación real (sin servidor externo).

    ``raise_server_exceptions=False`` deja que los manejadores de errores
    registrados produzcan la respuesta HTTP que vería el cliente.
    """
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def peticion_base(cliente: TestClient) -> dict:
    """Cuerpo de POST /api/optimizar con el escenario base del enunciado.

    Se obtiene de GET /api/escenario-base (que a su vez lee el escenario
    del núcleo, fuente única de verdad) para garantizar que las pruebas
    usan exactamente los parámetros que el formulario precarga.
    """
    respuesta = cliente.get("/api/escenario-base")
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    return {
        "productos": cuerpo["productos"],
        "recursos": cuerpo["recursos"],
        "consumos": cuerpo["consumos"],
    }
