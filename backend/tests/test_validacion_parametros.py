"""Pruebas de validación de parámetros (reglas de negocio del núcleo).

Cada regla de docs/fase2_diseno.md §validación se prueba aquí de forma
independiente del solver: la validación ocurre ANTES de formular el modelo
y es la misma barrera que usará la API (Fase 4).
"""

from __future__ import annotations

import pytest

from app.optimization import ParametrosInvalidos, ParametrosModelo, Producto, validar_parametros
from utilidades_prueba import cambiar_producto, cambiar_recurso


def test_el_escenario_base_es_valido(escenario):
    validar_parametros(escenario)  # no debe lanzar


def test_rechaza_margen_negativo(escenario):
    invalido = cambiar_producto(escenario, "queso", margen=-100.0)
    with pytest.raises(ParametrosInvalidos) as excinfo:
        validar_parametros(invalido)
    assert any("margen" in e for e in excinfo.value.errores)


def test_rechaza_disponibilidad_negativa(escenario):
    invalido = cambiar_recurso(escenario, "mano_obra", disponibilidad=-8.0)
    with pytest.raises(ParametrosInvalidos) as excinfo:
        validar_parametros(invalido)
    assert any("disponibilidad" in e for e in excinfo.value.errores)


def test_rechaza_demanda_minima_mayor_que_maxima(escenario):
    invalido = cambiar_producto(escenario, "queso", demanda_min=60.0)
    with pytest.raises(ParametrosInvalidos) as excinfo:
        validar_parametros(invalido)
    assert any("demanda mínima" in e for e in excinfo.value.errores)


def test_rechaza_demanda_maxima_cero(escenario):
    invalido = cambiar_producto(escenario, "yogur", demanda_max=0.0)
    with pytest.raises(ParametrosInvalidos) as excinfo:
        validar_parametros(invalido)
    assert any("demanda máxima" in e for e in excinfo.value.errores)


def test_demanda_maxima_none_es_valida_sin_tope(escenario):
    sin_tope = cambiar_producto(escenario, "yogur", demanda_max=None)
    validar_parametros(sin_tope)  # None = sin tope comercial: permitido


def test_rechaza_codigo_duplicado(escenario):
    duplicado = Producto("yogur", "Yogur duplicado", "L", 100.0, 10.0)
    invalido = ParametrosModelo(
        productos=escenario.productos + (duplicado,),
        recursos=escenario.recursos,
        consumos=escenario.consumos,
    )
    with pytest.raises(ParametrosInvalidos) as excinfo:
        validar_parametros(invalido)
    assert any("duplicado" in e for e in excinfo.value.errores)


def test_rechaza_codigo_con_espacios(escenario):
    invalido = cambiar_producto(escenario, "queso", codigo="queso fresco")
    with pytest.raises(ParametrosInvalidos) as excinfo:
        validar_parametros(invalido)
    assert any("código" in e for e in excinfo.value.errores)


def test_rechaza_consumo_con_producto_inexistente(escenario):
    consumos = dict(escenario.consumos)
    consumos[("inexistente", "leche_cruda")] = 1.0
    invalido = ParametrosModelo(escenario.productos, escenario.recursos, consumos)
    with pytest.raises(ParametrosInvalidos) as excinfo:
        validar_parametros(invalido)
    assert any("producto no existe" in e for e in excinfo.value.errores)


def test_rechaza_consumo_negativo(escenario):
    consumos = dict(escenario.consumos)
    consumos[("queso", "mano_obra")] = -0.5
    invalido = ParametrosModelo(escenario.productos, escenario.recursos, consumos)
    with pytest.raises(ParametrosInvalidos) as excinfo:
        validar_parametros(invalido)
    assert any("negativo" in e for e in excinfo.value.errores)


def test_rechaza_escenario_sin_productos(escenario):
    invalido = ParametrosModelo((), escenario.recursos, {})
    with pytest.raises(ParametrosInvalidos) as excinfo:
        validar_parametros(invalido)
    assert any("al menos un producto" in e for e in excinfo.value.errores)


def test_rechaza_margen_no_finito(escenario):
    invalido = cambiar_producto(escenario, "yogur", margen=float("nan"))
    with pytest.raises(ParametrosInvalidos):
        validar_parametros(invalido)


def test_acumula_todos_los_errores(escenario):
    """Con dos problemas simultáneos, la excepción reporta ambos."""
    invalido = cambiar_recurso(
        cambiar_producto(escenario, "queso", margen=-1.0), "mano_obra", disponibilidad=-3.0
    )
    with pytest.raises(ParametrosInvalidos) as excinfo:
        validar_parametros(invalido)
    assert len(excinfo.value.errores) >= 2
