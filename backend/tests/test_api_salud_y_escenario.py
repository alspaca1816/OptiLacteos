"""Pruebas de contrato de los endpoints de salud y escenario base.

Cubren el eje B (software) de la estrategia de pruebas: disponibilidad de
la API, presencia real del solver CBC y consistencia del escenario base
con la fuente única de verdad del núcleo.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.optimization import escenario_base


def test_salud_responde_ok_y_con_solver(cliente: TestClient):
    respuesta = cliente.get("/api/salud")
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["estado"] == "ok"
    assert cuerpo["solver_disponible"] is True
    assert cuerpo["motor"] == "PuLP + CBC"


def test_escenario_base_coincide_con_el_nucleo(cliente: TestClient):
    """El endpoint debe exponer exactamente el escenario del núcleo."""
    respuesta = cliente.get("/api/escenario-base")
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()

    nucleo = escenario_base()
    assert [p["codigo"] for p in cuerpo["productos"]] == [
        p.codigo for p in nucleo.productos
    ]
    assert [r["codigo"] for r in cuerpo["recursos"]] == [
        r.codigo for r in nucleo.recursos
    ]
    margenes = {p["codigo"]: p["margen"] for p in cuerpo["productos"]}
    assert margenes["leche_pasteurizada"] == 900.0
    assert margenes["yogur"] == 1800.0
    assert margenes["queso"] == 6000.0


def test_escenario_base_es_reenviable_sin_transformaciones(cliente: TestClient):
    """La respuesta debe servir directamente como cuerpo de POST /optimizar."""
    escenario = cliente.get("/api/escenario-base").json()
    respuesta = cliente.post(
        "/api/optimizar",
        json={
            "productos": escenario["productos"],
            "recursos": escenario["recursos"],
            "consumos": escenario["consumos"],
        },
    )
    assert respuesta.status_code == 200
    assert respuesta.json()["estado_solver"] == "OPTIMO"
