"""Demostración formal de optimalidad de la solución de referencia.

Tres certificados independientes del solver:
1. Dualidad fuerte: Σ (precio_dual × lado derecho) = Z.
2. Factibilidad dual (certificado teórico del enunciado): los duales
   (leche=600, dem. leche=300, dem. yogur=1200) satisfacen las columnas
   duales con igualdad para variables positivas.
3. Enumeración exhaustiva de vértices: el mejor vértice del politopo es
   (600, 300, 10) con Z=1.140.000, y es único.

Más: holgura complementaria y sensibilidad lineal en el rango de validez.
"""

from __future__ import annotations

import pytest

from app.optimization import (
    EstadoSolver,
    TipoRestriccion,
    enumerar_vertices,
    resolver,
    verificar_optimalidad_exhaustiva,
)
from utilidades_prueba import cambiar_producto, cambiar_recurso


def test_dualidad_fuerte(escenario):  # noqa: ANN001
    """Σ (dual_i · b_i) debe igualar exactamente a Z (dualidad fuerte)."""
    resultado = resolver(escenario)
    suma = sum(r.precio_dual * r.lado_derecho for r in resultado.restricciones)
    assert suma == pytest.approx(resultado.z, rel=1e-9)


def test_certificado_dual_teorico_del_enunciado(escenario):  # noqa: ANN001
    """El dual teórico y=(600, 300, 1200) es factible: cada columna dual
    con igualdad reproduce el margen de su producto (variables positivas).

    leche: 1·600 + 300 = 900   |   yogur: 1·600 + 1200 = 1800
    queso: 10·600 + 0   = 6000
    """
    resultado = resolver(escenario)

    def dual(tipo, codigo):  # noqa: ANN001
        return next(
            r.precio_dual
            for r in resultado.restricciones
            if r.tipo is tipo and r.codigo == codigo
        )

    y_leche = dual(TipoRestriccion.RECURSO, "leche_cruda")
    y_dem_leche = dual(TipoRestriccion.DEMANDA_MAX, "leche_pasteurizada")
    y_dem_yogur = dual(TipoRestriccion.DEMANDA_MAX, "yogur")

    assert y_leche == pytest.approx(600.0)
    assert y_dem_leche == pytest.approx(300.0)
    assert y_dem_yogur == pytest.approx(1200.0)

    # Factibilidad dual por columna (igualdad porque x_j > 0).
    assert 1 * y_leche + 1 * y_dem_leche == pytest.approx(900.0)   # columna leche
    assert 1 * y_leche + 1 * y_dem_yogur == pytest.approx(1800.0)  # columna yogur
    assert 10 * y_leche + 0 == pytest.approx(6000.0)               # columna queso


def test_holgura_complementaria(escenario):  # noqa: ANN001
    """Si hay holgura, el dual es 0; si el dual es > 0, la holgura es 0.
    Si x_j > 0, su costo reducido es 0."""
    resultado = resolver(escenario)
    for restriccion in resultado.restricciones:
        if restriccion.holgura > 1e-6:
            assert restriccion.precio_dual == pytest.approx(0.0, abs=1e-6)
        if restriccion.precio_dual is not None and abs(restriccion.precio_dual) > 1e-6:
            assert restriccion.holgura == pytest.approx(0.0, abs=1e-6)
    for codigo, cantidad in resultado.cantidades.items():
        if cantidad > 1e-6:
            assert resultado.valores_reducidos[codigo] == pytest.approx(0.0, abs=1e-6)


def test_enumeracion_exhaustiva_de_vertices(escenario):  # noqa: ANN001
    """El mejor vértice del politopo coincide con la solución del solver."""
    informe = enumerar_vertices(escenario)
    assert informe.sistemas_evaluados == 84          # C(9, 3) combinaciones
    assert len(informe.vertices) >= 5                # politopo con múltiples vértices
    assert informe.mejor_z == pytest.approx(1_140_000.0)
    assert informe.mejor_punto == pytest.approx((600.0, 300.0, 10.0))
    assert informe.optimo_unico is True


def test_la_enumeracion_coincide_con_el_solver(escenario):  # noqa: ANN001
    resultado = resolver(escenario)
    informe = verificar_optimalidad_exhaustiva(escenario, resultado.z)
    assert informe.coincide is True
    assert informe.enumeracion.mejor_z == pytest.approx(resultado.z, rel=1e-9)


@pytest.mark.parametrize("incremento", [1.0, 10.0, 100.0])
def test_sensibilidad_leche_cruda_lineal(escenario, incremento):  # noqa: ANN001
    """Dentro del rango de validez, un litro más de leche cruda agrega
    exactamente $600 al margen y se destina a queso (x3 + 0,1 kg)."""
    resultado = resolver(escenario)
    variante = resolver(
        cambiar_recurso(escenario, "leche_cruda", disponibilidad=1000.0 + incremento)
    )
    assert variante.estado_solver is EstadoSolver.OPTIMO
    assert variante.z == pytest.approx(resultado.z + 600.0 * incremento)
    assert variante.cantidades["queso"] == pytest.approx(10.0 + incremento / 10.0)
    # x1 y x2 siguen en sus topes de demanda.
    assert variante.cantidades["leche_pasteurizada"] == pytest.approx(600.0)
    assert variante.cantidades["yogur"] == pytest.approx(300.0)


@pytest.mark.parametrize("incremento", [1.0, 50.0])
def test_sensibilidad_demanda_yogur(escenario, incremento):  # noqa: ANN001
    """Ampliar la demanda máxima de yogur en Δ agrega $1.200·Δ: cada litro
    de yogur desplaza 0,1 kg de queso (1.800 - 600)."""
    resultado = resolver(escenario)
    variante = resolver(
        cambiar_producto(escenario, "yogur", demanda_max=300.0 + incremento)
    )
    assert variante.estado_solver is EstadoSolver.OPTIMO
    assert variante.z == pytest.approx(resultado.z + 1200.0 * incremento)
    assert variante.cantidades["yogur"] == pytest.approx(300.0 + incremento)
    assert variante.cantidades["queso"] == pytest.approx(10.0 - incremento / 10.0)
    assert variante.cantidades["leche_pasteurizada"] == pytest.approx(600.0)
