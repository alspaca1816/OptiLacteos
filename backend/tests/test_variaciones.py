"""Variaciones de parámetros: la solución responde al modelo, no a valores fijos.

Cada caso parte del escenario base, modifica UN parámetro y comprueba que
la nueva solución coincide con la predicción analítica hecha a mano en
docs/fase3_validacion.md. Si el optimizador tuviera resultados codificados,
estos tests fallarían.
"""

from __future__ import annotations

import pytest

from app.optimization import EstadoSolver, TipoRestriccion, resolver
from utilidades_prueba import cambiar_producto, cambiar_recurso


def _info(resultado, tipo, codigo):  # noqa: ANN001
    return next(
        r for r in resultado.restricciones if r.tipo is tipo and r.codigo == codigo
    )


def test_leche_cruda_1100(escenario):  # noqa: ANN001
    """+100 L de cruda → +10 kg de queso (x3=20), Z = $1.200.000."""
    variante = resolver(cambiar_recurso(escenario, "leche_cruda", disponibilidad=1100.0))
    assert variante.estado_solver is EstadoSolver.OPTIMO
    assert variante.cantidades == pytest.approx(
        {"leche_pasteurizada": 600.0, "yogur": 300.0, "queso": 20.0}
    )
    assert variante.z == pytest.approx(1_200_000.0)


def test_leche_cruda_1400_activa_el_tope_de_queso(escenario):  # noqa: ANN001
    """+400 L → queso llega a su tope (50 kg); Z = $1.380.000."""
    variante = resolver(cambiar_recurso(escenario, "leche_cruda", disponibilidad=1400.0))
    assert variante.estado_solver is EstadoSolver.OPTIMO
    assert variante.cantidades == pytest.approx(
        {"leche_pasteurizada": 600.0, "yogur": 300.0, "queso": 50.0}
    )
    assert variante.z == pytest.approx(1_380_000.0)
    assert _info(variante, TipoRestriccion.DEMANDA_MAX, "queso").activa


def test_leche_cruda_1500_deja_holgura(escenario):  # noqa: ANN001
    """Más allá del tope de queso, la leche sobrante queda ociosa."""
    variante = resolver(cambiar_recurso(escenario, "leche_cruda", disponibilidad=1500.0))
    assert variante.estado_solver is EstadoSolver.OPTIMO
    assert variante.cantidades == pytest.approx(
        {"leche_pasteurizada": 600.0, "yogur": 300.0, "queso": 50.0}
    )
    assert variante.z == pytest.approx(1_380_000.0)
    leche = _info(variante, TipoRestriccion.RECURSO, "leche_cruda")
    assert not leche.activa
    assert leche.holgura == pytest.approx(100.0)
    assert leche.precio_dual == pytest.approx(0.0)  # el recurso dejó de ser escaso


def test_demanda_yogur_200(escenario):  # noqa: ANN001
    """Menos demanda de yogur → la leche pasa al queso: x=(600, 200, 20)."""
    variante = resolver(cambiar_producto(escenario, "yogur", demanda_max=200.0))
    assert variante.estado_solver is EstadoSolver.OPTIMO
    assert variante.cantidades == pytest.approx(
        {"leche_pasteurizada": 600.0, "yogur": 200.0, "queso": 20.0}
    )
    assert variante.z == pytest.approx(1_020_000.0)


def test_margen_queso_9500_cambia_la_mecla(escenario):  # noqa: ANN001
    """Con queso a $9.500/kg (950/L de cruda > 900 de la leche), la mezcla
    óptima pasa a x=(200, 300, 50) y Z = $1.195.000."""
    variante = resolver(cambiar_producto(escenario, "queso", margen=9500.0))
    assert variante.estado_solver is EstadoSolver.OPTIMO
    assert variante.cantidades == pytest.approx(
        {"leche_pasteurizada": 200.0, "yogur": 300.0, "queso": 50.0}
    )
    assert variante.z == pytest.approx(1_195_000.0)


def test_margen_queso_7000_mantiene_la_mecla(escenario):  # noqa: ANN001
    """Con queso a $7.000/kg (700/L de cruda < 900), la mezcla no cambia."""
    variante = resolver(cambiar_producto(escenario, "queso", margen=7000.0))
    assert variante.estado_solver is EstadoSolver.OPTIMO
    assert variante.cantidades == pytest.approx(
        {"leche_pasteurizada": 600.0, "yogur": 300.0, "queso": 10.0}
    )
    assert variante.z == pytest.approx(1_150_000.0)


def test_mano_de_obra_26_pasa_a_ser_recurso_limitante(escenario):  # noqa: ANN001
    """Con 26 h de mano de obra, el queso cae a 8 kg: x=(600, 300, 8),
    Z = $1.128.000; la leche queda con 20 L de holgura."""
    variante = resolver(cambiar_recurso(escenario, "mano_obra", disponibilidad=26.0))
    assert variante.estado_solver is EstadoSolver.OPTIMO
    assert variante.cantidades == pytest.approx(
        {"leche_pasteurizada": 600.0, "yogur": 300.0, "queso": 8.0}
    )
    assert variante.z == pytest.approx(1_128_000.0)
    mano_obra = _info(variante, TipoRestriccion.RECURSO, "mano_obra")
    assert mano_obra.activa and mano_obra.holgura == pytest.approx(0.0)
    leche = _info(variante, TipoRestriccion.RECURSO, "leche_cruda")
    assert leche.holgura == pytest.approx(20.0)


@pytest.mark.parametrize(
    ("cambio", "z_esperado"),
    [
        (lambda e: cambiar_recurso(e, "leche_cruda", disponibilidad=1100.0), 1_200_000.0),
        (lambda e: cambiar_producto(e, "yogur", demanda_max=200.0), 1_020_000.0),
        (lambda e: cambiar_producto(e, "queso", margen=9500.0), 1_195_000.0),
        (lambda e: cambiar_recurso(e, "mano_obra", disponibilidad=26.0), 1_128_000.0),
    ],
    ids=["leche1100", "yogur200", "queso9500", "mano_obra26"],
)
def test_verificacion_independiente_en_todas_las_variaciones(escenario, cambio, z_esperado):  # noqa: ANN001
    """Toda variación resuelta pasa además la verificación de integridad."""
    variante = resolver(cambio(escenario))
    assert variante.verificacion is not None
    assert variante.verificacion.correcta
    assert variante.z == pytest.approx(z_esperado)
