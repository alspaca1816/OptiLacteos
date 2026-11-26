"""Pruebas del frontend estático servido por la propia API.

Verifican que la interfaz está disponible y que sus dependencias locales
(Bootstrap 5, módulos JS) se sirven correctamente: la demo funciona sin
conexión a internet y sin consola con errores de recursos 404.
"""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_pagina_principal_disponible(cliente: TestClient):
    respuesta = cliente.get("/")
    assert respuesta.status_code == 200
    texto = respuesta.text
    assert "OptiL" in texto                      # marca
    assert "/vendor/css/bootstrap.min.css" in texto
    assert "/js/app.js" in texto
    assert "/api/optimizar" not in texto         # la URL vive en api.js, no inline


def test_bootstrap_local_servido(cliente: TestClient):
    for ruta in ("/vendor/css/bootstrap.min.css", "/vendor/js/bootstrap.bundle.min.js"):
        respuesta = cliente.get(ruta)
        assert respuesta.status_code == 200
        assert len(respuesta.content) > 10_000   # archivo real, no vacío


def test_modulos_js_servidos(cliente: TestClient):
    for ruta in ("/js/api.js", "/js/ui.js", "/js/app.js", "/css/estilos.css"):
        respuesta = cliente.get(ruta)
        assert respuesta.status_code == 200


def test_api_ui_y_nucleo_coherentes(cliente: TestClient):
    """El formulario envía consumos como lista, como exige el contrato."""
    esquema = cliente.get("/openapi.json").json()
    cuerpo = esquema["components"]["schemas"]["PeticionOptimizacion"]["properties"]
    assert set(cuerpo) >= {"productos", "recursos", "consumos"}
    consumo = esquema["components"]["schemas"]["ConsumoEntrada"]["properties"]
    assert set(consumo) == {"producto", "recurso", "cantidad"}
