"""Pruebas de integridad: el verificador interno debe detectar manipulación.

Objetivo (enunciado §8D): comprobar que los resultados almacenados y
mostrados corresponden a la aritmética real del modelo. Aquí se alteran
cantidades deliberadamente para verificar que la capa de verificación
las rechaza.
"""

from __future__ import annotations

import pytest

from app.optimization import TipoRestriccion, resolver, verificar


def _verificar_cantidades(escenario, cantidades):  # noqa: ANN001
    return verificar(escenario, cantidades, sum(
        p.margen * cantidades.get(p.codigo, 0.0) for p in escenario.productos
    ), ())


def test_la_solucion_del_solver_pasa_la_verificacion(escenario):  # noqa: ANN001
    resultado = resolver(escenario)
    verificacion = verificar(
        escenario, resultado.cantidades, resultado.z, resultado.restricciones
    )
    assert verificacion.correcta


def test_detecta_exceso_de_demanda(escenario):  # noqa: ANN001
    """600 L exigidos + 1 L extra de leche pasteurizada: violación detectada."""
    alterada = {
        "leche_pasteurizada": 601.0,
        "yogur": 300.0,
        "queso": 9.9,  # se reduce para no violar la leche cruda
    }
    verificacion = _verificar_cantidades(escenario, alterada)
    assert not verificacion.todas_satisfechas
    violadas = [e for e in verificacion.evaluaciones if not e.satisfecha]
    assert any("leche pasteurizada" in e.descripcion.lower() for e in violadas)


def test_detecta_exceso_de_recurso(escenario):  # noqa: ANN001
    """+1 kg de queso consume 1.010 L de leche cruda (> 1.000)."""
    alterada = {"leche_pasteurizada": 600.0, "yogur": 300.0, "queso": 11.0}
    verificacion = _verificar_cantidades(escenario, alterada)
    assert not verificacion.todas_satisfechas
    violadas = [e for e in verificacion.evaluaciones if not e.satisfecha]
    assert any(e.codigo == "leche_cruda" for e in violadas)


def test_detecta_negatividad(escenario):  # noqa: ANN001
    alterada = {"leche_pasteurizada": -5.0, "yogur": 300.0, "queso": 10.0}
    verificacion = _verificar_cantidades(escenario, alterada)
    assert not verificacion.no_negatividad_ok


def test_detecta_z_inconsistente(escenario):  # noqa: ANN001
    """Un Z declarado distinto al recalculado se marca inconsistente."""
    resultado = resolver(escenario)
    verificacion = verificar(escenario, resultado.cantidades, resultado.z + 1000.0, ())
    assert not verificacion.consistente_z
    assert not verificacion.correcta


def test_detecta_inconsistencia_de_lados_izquierdos(escenario):  # noqa: ANN001
    """Si la clasificación de restricciones reportara un LHS distinto al
    recalculado desde los parámetros, la verificación falla."""
    resultado = resolver(escenario)
    falsificada = tuple(
        r if r.codigo != "leche_cruda" else type(r)(
            tipo=r.tipo, codigo=r.codigo, nombre=r.nombre, descripcion=r.descripcion,
            lado_derecho=r.lado_derecho, valor_izquierdo=r.valor_izquierdo + 5.0,
            holgura=r.holgura, activa=r.activa, precio_dual=r.precio_dual,
        )
        for r in resultado.restricciones
    )
    verificacion = verificar(escenario, resultado.cantidades, resultado.z, falsificada)
    assert not verificacion.consistencia_restricciones
    assert not verificacion.correcta


def test_evaluaciones_cubren_recursos_y_demandas(escenario):  # noqa: ANN001
    resultado = resolver(escenario)
    codigos = {e.codigo for e in resultado.verificacion.evaluaciones}
    assert {"leche_cruda", "mano_obra", "maquinaria"} <= codigos
    assert {f"demanda_max::{c}" for c in ("leche_pasteurizada", "yogur", "queso")} <= codigos


def test_tipo_de_restriccion_correcto(escenario):  # noqa: ANN001
    """Sanity check de la taxonomía de tipos en la clasificación."""
    resultado = resolver(escenario)
    tipos = {r.tipo for r in resultado.restricciones}
    assert tipos == {TipoRestriccion.RECURSO, TipoRestriccion.DEMANDA_MAX}
