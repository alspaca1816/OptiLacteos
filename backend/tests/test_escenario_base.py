"""Reproducción de la solución de referencia del enunciado.

Criterio de aceptación central de la Fase 3: el optimizador debe alcanzar
x1=600 L, x2=300 L, x3=10 kg y Z=$1.140.000 SIN valores codificados; las
cantidades provienen del solver y se contrastan con constantes del
enunciado y con evaluaciones manuales de cada restricción.
"""

from __future__ import annotations

import json

import pytest

from app.optimization import (
    EstadoEjecucion,
    EstadoSolver,
    TipoRestriccion,
    fingerprint_parametros,
    resolver,
    utilizacion_recursos,
)


@pytest.fixture()
def resultado(escenario):  # noqa: ANN001 - fixture de conftest
    return resolver(escenario)


def info_de(resultado, tipo, codigo):  # noqa: ANN001
    return next(r for r in resultado.restricciones if r.tipo is tipo and r.codigo == codigo)


def test_estado_optimo_y_ejecucion_completada(resultado):
    assert resultado.estado_solver is EstadoSolver.OPTIMO
    assert resultado.estado_ejecucion is EstadoEjecucion.COMPLETADA


def test_cantidades_de_la_solucion_de_referencia(resultado):
    assert resultado.cantidades["leche_pasteurizada"] == pytest.approx(600.0)
    assert resultado.cantidades["yogur"] == pytest.approx(300.0)
    assert resultado.cantidades["queso"] == pytest.approx(10.0)


def test_margen_total_de_la_solucion_de_referencia(resultado):
    assert resultado.z == pytest.approx(1_140_000.0)


def test_funcion_objetivo_evaluada_manualmente(resultado):
    """Verificación manual: Z = 900·600 + 1800·300 + 6000·10 (enunciado)."""
    z_manual = 900 * 600 + 1800 * 300 + 6000 * 10
    assert z_manual == 1_140_000
    assert resultado.z == pytest.approx(z_manual)


def test_restricciones_evaluadas_manualmente(resultado):
    """Cada restricción del enunciado, evaluada a mano en (600, 300, 10)."""
    assert info_de(resultado, TipoRestriccion.RECURSO, "leche_cruda").valor_izquierdo == pytest.approx(1000.0)
    assert info_de(resultado, TipoRestriccion.RECURSO, "mano_obra").valor_izquierdo == pytest.approx(26.5)
    assert info_de(resultado, TipoRestriccion.RECURSO, "maquinaria").valor_izquierdo == pytest.approx(17.0)
    assert info_de(resultado, TipoRestriccion.DEMANDA_MAX, "leche_pasteurizada").valor_izquierdo == pytest.approx(600.0)
    assert info_de(resultado, TipoRestriccion.DEMANDA_MAX, "yogur").valor_izquierdo == pytest.approx(300.0)
    assert info_de(resultado, TipoRestriccion.DEMANDA_MAX, "queso").valor_izquierdo == pytest.approx(10.0)


def test_holguras(resultado):
    assert info_de(resultado, TipoRestriccion.RECURSO, "leche_cruda").holgura == pytest.approx(0.0)
    assert info_de(resultado, TipoRestriccion.RECURSO, "mano_obra").holgura == pytest.approx(13.5)
    assert info_de(resultado, TipoRestriccion.RECURSO, "maquinaria").holgura == pytest.approx(13.0)
    assert info_de(resultado, TipoRestriccion.DEMANDA_MAX, "queso").holgura == pytest.approx(40.0)


def test_restricciones_activas(resultado):
    activas = {r.codigo for r in resultado.restricciones if r.activa}
    assert activas == {"leche_cruda", "leche_pasteurizada", "yogur"}


def test_utilizacion_de_recursos(escenario, resultado):  # noqa: ANN001
    uso = {u.codigo: u for u in utilizacion_recursos(escenario, resultado.restricciones)}
    assert uso["leche_cruda"].porcentaje == pytest.approx(100.0)
    assert uso["mano_obra"].porcentaje == pytest.approx(66.25)
    assert uso["maquinaria"].porcentaje == pytest.approx(56.667, abs=0.001)


def test_precios_duales(resultado):
    assert info_de(resultado, TipoRestriccion.RECURSO, "leche_cruda").precio_dual == pytest.approx(600.0)
    assert info_de(resultado, TipoRestriccion.RECURSO, "mano_obra").precio_dual == pytest.approx(0.0)
    assert info_de(resultado, TipoRestriccion.RECURSO, "maquinaria").precio_dual == pytest.approx(0.0)
    assert info_de(resultado, TipoRestriccion.DEMANDA_MAX, "leche_pasteurizada").precio_dual == pytest.approx(300.0)
    assert info_de(resultado, TipoRestriccion.DEMANDA_MAX, "yogur").precio_dual == pytest.approx(1200.0)
    assert info_de(resultado, TipoRestriccion.DEMANDA_MAX, "queso").precio_dual == pytest.approx(0.0)


def test_costos_reducidos_nulos_en_variables_positivas(resultado):
    """Con x1, x2, x3 > 0 (variables básicas), los costos reducidos son 0."""
    for codigo, valor in resultado.cantidades.items():
        assert valor > 0
        assert resultado.valores_reducidos[codigo] == pytest.approx(0.0)


def test_no_negatividad(resultado):
    assert resultado.verificacion.no_negatividad_ok


def test_verificacion_independiente_correcta(resultado):
    verificacion = resultado.verificacion
    assert verificacion is not None
    assert verificacion.correcta
    assert verificacion.z_recalculado == pytest.approx(1_140_000.0)
    assert verificacion.consistente_z
    assert verificacion.todas_satisfechas
    assert verificacion.consistencia_restricciones
    assert len(verificacion.evaluaciones) == 6  # 3 recursos + 3 demandas máximas


def test_duracion_dentro_del_requisito(resultado):
    """RNF-02: resolución del modelo académico en menos de 2 segundos."""
    assert resultado.duracion_ms < 2000.0


def test_interpretacion_menciona_las_cifras_clave(resultado):
    texto = resultado.interpretacion
    assert "600 L de leche pasteurizada" in texto
    assert "300 L de yogur" in texto
    assert "10 kg de queso" in texto
    assert "$1.140.000" in texto
    assert "leche cruda" in texto


def test_fingerprint_estable_e_independiente_del_orden(escenario):  # noqa: ANN001
    from dataclasses import replace

    huella_original = fingerprint_parametros(escenario)
    assert huella_original == fingerprint_parametros(escenario)

    reordenado = replace(
        escenario,
        productos=tuple(reversed(escenario.productos)),
        recursos=tuple(reversed(escenario.recursos)),
    )
    assert fingerprint_parametros(reordenado) == huella_original


def test_fingerprint_cambia_al_cambiar_un_parametro(escenario):  # noqa: ANN001
    from utilidades_prueba import cambiar_recurso

    original = fingerprint_parametros(escenario)
    modificado = fingerprint_parametros(
        cambiar_recurso(escenario, "leche_cruda", disponibilidad=1100.0)
    )
    assert modificado != original


def test_fingerprint_ignora_nombres_de_presentacion(escenario):  # noqa: ANN001
    from utilidades_prueba import cambiar_producto

    renombrado = fingerprint_parametros(
        cambiar_producto(escenario, "yogur", nombre="Yogur de fresa")
    )
    assert renombrado == fingerprint_parametros(escenario)


def test_resultado_serializable_a_json(resultado):  # noqa: ANN001
    texto = json.dumps(resultado.to_dict(), ensure_ascii=False)
    assert '"estado_solver": "OPTIMO"' in texto
    assert '"cantidades"' in texto
    assert '"verificacion"' in texto
