"""Casos de borde del estado del solver y del manejo de errores.

Comprueba la taxonomía completa de docs/fase2_diseno.md §8: inviable,
no acotado, degeneraciones y fallo técnico del solver. Ningún caso debe
provocar un error no controlado ni generar datos simulados.
"""

from __future__ import annotations

from dataclasses import replace

import pulp
import pytest

from app.optimization import (
    EstadoEjecucion,
    EstadoSolver,
    ParametrosInvalidos,
    ParametrosModelo,
    Producto,
    resolver,
)
from utilidades_prueba import cambiar_producto, cambiar_recurso


def test_escenario_inviable_por_demandas_minimas(escenario):  # noqa: ANN001
    """Compromisos mínimos (600 + 300 + 30·10 = 1.200 L) que superan los
    1.000 L de leche cruda: el modelo no tiene solución factible."""
    minimos = {"leche_pasteurizada": 600.0, "yogur": 300.0, "queso": 30.0}
    con_minimos = ParametrosModelo(
        productos=tuple(replace(p, demanda_min=minimos[p.codigo]) for p in escenario.productos),
        recursos=escenario.recursos,
        consumos=escenario.consumos,
    )
    resultado = resolver(con_minimos)
    assert resultado.estado_solver is EstadoSolver.INViable
    # La inviabilidad es una conclusión matemática, no un fallo del proceso.
    assert resultado.estado_ejecucion is EstadoEjecucion.COMPLETADA
    assert resultado.z is None
    assert resultado.cantidades == {}
    assert "factible" in resultado.interpretacion.lower()


def test_demanda_minima_mayor_que_maxima_no_llega_al_solver(escenario):  # noqa: ANN001
    """El error se detecta en validación (422 en la API), no como inviabilidad."""
    invalido = cambiar_producto(escenario, "queso", demanda_min=60.0)
    with pytest.raises(ParametrosInvalidos):
        resolver(invalido)


def test_modelo_no_acotado(escenario):  # noqa: ANN001
    """Un producto con margen positivo, sin tope de demanda y sin consumo
    de recursos hace crecer Z sin límite."""
    suero = Producto(
        codigo="suero", nombre="Suero de leche", unidad="L", margen=500.0, demanda_max=None
    )
    sin_tope = ParametrosModelo(
        productos=escenario.productos + (suero,),
        recursos=escenario.recursos,
        consumos=escenario.consumos,  # sin consumos para 'suero'
    )
    resultado = resolver(sin_tope)
    assert resultado.estado_solver is EstadoSolver.NO_ACOTADO
    assert resultado.estado_ejecucion is EstadoEjecucion.COMPLETADA
    assert resultado.z is None
    assert "no está acotado" in resultado.interpretacion


def test_margenes_cero_da_optimo_trivial(escenario):  # noqa: ANN001
    """Sin márgenes, cualquier punto factible es óptimo con Z = 0."""
    con_ceros = ParametrosModelo(
        productos=tuple(replace(p, margen=0.0) for p in escenario.productos),
        recursos=escenario.recursos,
        consumos=escenario.consumos,
    )
    resultado = resolver(con_ceros)
    assert resultado.estado_solver is EstadoSolver.OPTIMO
    assert resultado.z == pytest.approx(0.0)
    assert resultado.verificacion.correcta


def test_recurso_cero_bloquea_la_produccion(escenario):  # noqa: ANN001
    """Sin leche cruda, solo es factible no producir."""
    variante = resolver(cambiar_recurso(escenario, "leche_cruda", disponibilidad=0.0))
    assert variante.estado_solver is EstadoSolver.OPTIMO
    assert variante.cantidades == pytest.approx(
        {"leche_pasteurizada": 0.0, "yogur": 0.0, "queso": 0.0}
    )
    assert variante.z == pytest.approx(0.0)


def test_fallo_tecnico_del_solver_se_reporta_como_error(escenario, monkeypatch):  # noqa: ANN001
    """Fallo del solver SIMULADO con monkeypatch (así se declara en la
    evidencia): debe convertirse en ERROR_SOLVER/FALLIDA sin ocultarse."""
    def _fallar(self, *args, **kwargs):  # noqa: ANN001
        raise RuntimeError("CBC simulado no disponible")

    monkeypatch.setattr(pulp.LpProblem, "solve", _fallar)
    resultado = resolver(escenario)
    assert resultado.estado_solver is EstadoSolver.ERROR_SOLVER
    assert resultado.estado_ejecucion is EstadoEjecucion.FALLIDA
    assert resultado.z is None
    assert resultado.cantidades == {}
    assert resultado.mensaje and "CBC simulado" in resultado.mensaje
    # La huella de parámetros queda registrada para la trazabilidad.
    assert resultado.fingerprint


def test_parametros_invalidados_antes_de_medir_duracion(escenario):  # noqa: ANN001
    """La validación ocurre antes de construir el modelo: no hay duración."""
    invalido = cambiar_recurso(escenario, "maquinaria", disponibilidad=-1.0)
    with pytest.raises(ParametrosInvalidos):
        resolver(invalido)
