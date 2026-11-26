"""Pruebas de integración del endpoint POST /api/optimizar.

Verifican el flujo completo HTTP -> servicio -> núcleo -> respuesta:
- El caso conocido (escenario base del enunciado) reproduce la solución
  de referencia: 600 L de leche pasteurizada, 300 L de yogur, 10 kg de
  queso, margen de $1.140.000 COP/día (Fase 3, docs/fase3_validacion.md).
- Las conclusiones matemáticas no óptimas (inviable, no acotado) son
  respuestas 200 legítimas con estado de ejecución COMPLETADA.
- Los parámetros inválidos producen 422 con TODOS los errores acumulados.
- El cuerpo que viola el contrato HTTP produce 422 con codigo CUERPO_INVALIDO.
- La interpretación empresarial se genera siempre y corresponde a los
  resultados matemáticos.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

TOLERANCIA = 1e-6


# ---------------------------------------------------------------------------
# Caso conocido: escenario base del enunciado
# ---------------------------------------------------------------------------

def test_escenario_base_reproduce_solucion_de_referencia(cliente, peticion_base):
    respuesta = cliente.post("/api/optimizar", json=peticion_base)
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()

    assert cuerpo["estado_solver"] == "OPTIMO"
    assert cuerpo["estado_ejecucion"] == "COMPLETADA"
    assert abs(cuerpo["z"] - 1_140_000.0) <= TOLERANCIA
    assert abs(cuerpo["cantidades"]["leche_pasteurizada"] - 600.0) <= TOLERANCIA
    assert abs(cuerpo["cantidades"]["yogur"] - 300.0) <= TOLERANCIA
    assert abs(cuerpo["cantidades"]["queso"] - 10.0) <= TOLERANCIA


def test_escenario_base_certificados_disponibles(cliente, peticion_base):
    """Con óptimo, la respuesta trae verificación, utilización y enumeración."""
    cuerpo = cliente.post("/api/optimizar", json=peticion_base).json()

    verificacion = cuerpo["verificacion"]
    assert verificacion["correcta"] is True
    assert verificacion["consistente_z"] is True
    assert abs(verificacion["z_recalculado"] - 1_140_000.0) <= TOLERANCIA
    assert verificacion["todas_satisfechas"] is True
    assert verificacion["no_negatividad_ok"] is True

    certificado = cuerpo["certificado_optimalidad"]
    assert certificado["coincide"] is True
    assert abs(certificado["z_enumeracion"] - 1_140_000.0) <= TOLERANCIA
    assert certificado["enumeracion"]["numero_variables"] == 3

    utilizacion = {u["codigo"]: u for u in cuerpo["utilizacion_recursos"]}
    assert abs(utilizacion["leche_cruda"]["porcentaje"] - 100.0) <= 1e-6
    assert abs(utilizacion["leche_cruda"]["holgura"] - 0.0) <= 1e-6


def test_escenario_base_restricciones_y_duales(cliente, peticion_base):
    """R1 (leche cruda) y las demandas máximas de leche y yogur están activas."""
    cuerpo = cliente.post("/api/optimizar", json=peticion_base).json()
    restricciones = {r["codigo"]: r for r in cuerpo["restricciones"]}

    activas = {c for c, r in restricciones.items() if r["activa"]}
    assert {"leche_cruda", "leche_pasteurizada", "yogur"} <= activas
    assert restricciones["queso"]["activa"] is False

    # Dual de la leche cruda del modelo de referencia: $600 COP/L.
    assert abs(restricciones["leche_cruda"]["precio_dual"] - 600.0) <= TOLERANCIA
    # La mano de obra tiene holgura 13,5 h (26,5 usadas de 40).
    assert abs(restricciones["mano_obra"]["holgura"] - 13.5) <= 1e-6


def test_interpretacion_corresponde_al_resultado(cliente, peticion_base):
    """El texto empresarial menciona el margen y las restricciones activas."""
    cuerpo = cliente.post("/api/optimizar", json=peticion_base).json()
    texto = cuerpo["interpretacion"]
    assert "1.140.000" in texto
    assert "600 L" in texto
    assert "300 L" in texto
    assert "10 kg" in texto
    assert "restricciones activas" in texto


# ---------------------------------------------------------------------------
# Conclusiones matemáticas no óptimas: respuestas 200 legítimas
# ---------------------------------------------------------------------------

def test_escenario_inviable_es_conclusion_no_error(cliente):
    """Demanda mínima de queso imposible con la leche disponible."""
    respuesta = cliente.post(
        "/api/optimizar",
        json={
            "productos": [
                {
                    "codigo": "queso", "nombre": "Queso", "unidad": "kg",
                    "margen": 6000.0, "demanda_min": 60.0, "demanda_max": 80.0,
                }
            ],
            "recursos": [
                {"codigo": "leche", "nombre": "Leche", "unidad": "L",
                 "disponibilidad": 100.0}
            ],
            "consumos": [
                {"producto": "queso", "recurso": "leche", "cantidad": 10.0}
            ],
        },
    )
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["estado_solver"] == "INViable"
    assert cuerpo["estado_ejecucion"] == "COMPLETADA"
    assert cuerpo["z"] is None
    assert cuerpo["cantidades"] == {}
    assert "no admite una solución factible" in cuerpo["interpretacion"]


def test_escenario_no_acotado_es_conclusion_no_error(cliente):
    """Producto con margen positivo, sin tope y sin consumos limitantes."""
    respuesta = cliente.post(
        "/api/optimizar",
        json={
            "productos": [
                {"codigo": "libre", "nombre": "Producto libre", "unidad": "L",
                 "margen": 500.0}
            ],
            "recursos": [
                {"codigo": "r", "nombre": "Recurso", "unidad": "h",
                 "disponibilidad": 100.0}
            ],
            "consumos": [],
        },
    )
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["estado_solver"] == "NO_ACOTADO"
    assert cuerpo["estado_ejecucion"] == "COMPLETADA"
    assert "no está acotado" in cuerpo["interpretacion"]


# ---------------------------------------------------------------------------
# Validación de negocio (422 con errores acumulados)
# ---------------------------------------------------------------------------

def test_parametros_invalidos_acumulan_todos_los_errores(cliente):
    """El 422 debe listar todos los problemas de una sola vez."""
    respuesta = cliente.post(
        "/api/optimizar",
        json={
            "productos": [
                # Margen negativo y demanda mínima superior a la máxima.
                {"codigo": "a", "nombre": "A", "unidad": "L",
                 "margen": -5.0, "demanda_min": 50.0, "demanda_max": 10.0},
                # Código duplicado.
                {"codigo": "a", "nombre": "A bis", "unidad": "L", "margen": 100.0},
            ],
            "recursos": [
                # Disponibilidad negativa.
                {"codigo": "r1", "nombre": "R", "unidad": "h",
                 "disponibilidad": -1.0}
            ],
            "consumos": [
                # Producto inexistente.
                {"producto": "zz", "recurso": "r1", "cantidad": 1.0}
            ],
        },
    )
    assert respuesta.status_code == 422
    error = respuesta.json()["error"]
    assert error["codigo"] == "PARAMETROS_INVALIDOS"
    detalles = " | ".join(error["detalles"])
    assert "margen" in detalles
    assert "demanda mínima" in detalles
    assert "duplicado" in detalles
    assert "disponibilidad" in detalles
    assert "no existe" in detalles


def test_consumo_duplicado_se_rechaza(cliente):
    """El diccionario del núcleo colapsaría la clave: la API lo impide."""
    respuesta = cliente.post(
        "/api/optimizar",
        json={
            "productos": [
                {"codigo": "p", "nombre": "P", "unidad": "L",
                 "margen": 10.0, "demanda_max": 5.0}
            ],
            "recursos": [
                {"codigo": "r", "nombre": "R", "unidad": "h",
                 "disponibilidad": 10.0}
            ],
            "consumos": [
                {"producto": "p", "recurso": "r", "cantidad": 1.0},
                {"producto": "p", "recurso": "r", "cantidad": 2.0},
            ],
        },
    )
    assert respuesta.status_code == 422
    assert "duplicado" in " ".join(respuesta.json()["error"]["detalles"]).lower()


def test_demanda_maxima_negativa_se_rechaza(cliente):
    """None significa 'sin tope'; un valor negativo o cero es inválido."""
    respuesta = cliente.post(
        "/api/optimizar",
        json={
            "productos": [
                {"codigo": "p", "nombre": "P", "unidad": "L",
                 "margen": 10.0, "demanda_max": -3.0}
            ],
            "recursos": [],
            "consumos": [],
        },
    )
    assert respuesta.status_code == 422
    assert "demanda máxima" in " ".join(respuesta.json()["error"]["detalles"])


# ---------------------------------------------------------------------------
# Contrato HTTP (422 CUERPO_INVALIDO)
# ---------------------------------------------------------------------------

def test_cuerpo_sin_productos_es_422(cliente):
    respuesta = cliente.post("/api/optimizar", json={"recursos": []})
    assert respuesta.status_code == 422
    assert respuesta.json()["error"]["codigo"] == "CUERPO_INVALIDO"


def test_margen_con_tipo_incorrecto_es_422(cliente):
    respuesta = cliente.post(
        "/api/optimizar",
        json={
            "productos": [
                {"codigo": "p", "nombre": "P", "unidad": "L",
                 "margen": "no-es-numero"}
            ]
        },
    )
    assert respuesta.status_code == 422
    assert respuesta.json()["error"]["codigo"] == "CUERPO_INVALIDO"


def test_ruta_desconocida_es_404_o_estatico(cliente):
    """Las rutas fuera de la API no deben romper el servidor."""
    respuesta = cliente.get("/api/ruta-que-no-existe")
    assert respuesta.status_code == 404


# ---------------------------------------------------------------------------
# Certificado opcional y trazabilidad
# ---------------------------------------------------------------------------

def test_certificado_puede_omitirse_por_peticion(cliente, peticion_base):
    peticion_base["certificado_optimalidad"] = False
    cuerpo = cliente.post("/api/optimizar", json=peticion_base).json()
    assert cuerpo["estado_solver"] == "OPTIMO"
    assert cuerpo["certificado_optimalidad"] is None


def test_fingerprint_estable_para_los_mismos_parametros(cliente, peticion_base):
    """La misma petición produce la misma huella (vinculo resultado-parametros)."""
    r1 = cliente.post("/api/optimizar", json=peticion_base).json()
    r2 = cliente.post("/api/optimizar", json=peticion_base).json()
    assert r1["fingerprint"] == r2["fingerprint"]
    assert len(r1["fingerprint"]) == 64  # SHA-256 en hexadecimal


def test_fingerprint_cambia_al_cambiar_parametros(cliente, peticion_base):
    peticion_modificada = {
        **peticion_base,
        "productos": [
            {**p, "margen": p["margen"] + 1.0} for p in peticion_base["productos"]
        ],
    }
    r1 = cliente.post("/api/optimizar", json=peticion_base).json()
    r2 = cliente.post("/api/optimizar", json=peticion_modificada).json()
    assert r1["fingerprint"] != r2["fingerprint"]


def test_tiempo_maximo_fuera_de_rango_es_422(cliente, peticion_base):
    peticion_base["tiempo_maximo_s"] = 0
    respuesta = cliente.post("/api/optimizar", json=peticion_base)
    assert respuesta.status_code == 422
    assert respuesta.json()["error"]["codigo"] == "CUERPO_INVALIDO"


@pytest.mark.parametrize(
    "estado_esperado, descripcion",
    [("OPTIMO", "caso base"), ("INViable", "inviable"), ("NO_ACOTADO", "no acotado")],
)
def test_duracion_y_mensaje_siempre_presentes(cliente, peticion_base, estado_esperado, descripcion):
    """Cualquier conclusión trae duración, fingerprint e interpretación."""
    if estado_esperado == "OPTIMO":
        cuerpo = cliente.post("/api/optimizar", json=peticion_base).json()
    elif estado_esperado == "INViable":
        cuerpo = cliente.post("/api/optimizar", json={
            "productos": [{"codigo": "q", "nombre": "Q", "unidad": "kg",
                           "margen": 1.0, "demanda_min": 5.0}],
            "recursos": [{"codigo": "r", "nombre": "R", "unidad": "L",
                          "disponibilidad": 1.0}],
            "consumos": [{"producto": "q", "recurso": "r", "cantidad": 10.0}],
        }).json()
    else:
        cuerpo = cliente.post("/api/optimizar", json={
            "productos": [{"codigo": "l", "nombre": "L", "unidad": "L",
                           "margen": 1.0}],
            "recursos": [],
            "consumos": [],
        }).json()

    assert cuerpo["estado_solver"] == estado_esperado
    assert cuerpo["duracion_ms"] >= 0.0
    assert cuerpo["fingerprint"] != ""
    assert cuerpo["interpretacion"] != ""


# ---------------------------------------------------------------------------
# Fallo técnico del solver (500 ERROR_SOLVER controlado)
# ---------------------------------------------------------------------------

def test_error_solver_responde_500_con_trazabilidad(cliente, peticion_base, monkeypatch):
    """Un fallo técnico produce 500 controlado con el resultado del núcleo.

    Se fuerza con monkeypatch el valor de retorno de ``resolver`` (un
    ``ResultadoOptimizacion`` con ERROR_SOLVER/FALLIDA, tal como lo produce
    el núcleo ante un fallo real de CBC). No se simulan datos de solución.
    """
    from app.optimization import (
        EstadoEjecucion, EstadoSolver, ResultadoOptimizacion,
    )
    import app.services.optimizacion as servicio

    def _resolver_roto(parametros, **_):
        return ResultadoOptimizacion(
            estado_solver=EstadoSolver.ERROR_SOLVER,
            estado_ejecucion=EstadoEjecucion.FALLIDA,
            interpretacion=(
                "La optimización no pudo completarse por un fallo técnico del "
                "solver. El error quedó registrado; no se generaron resultados."
            ),
            duracion_ms=1.0,
            fingerprint="huella-de-prueba",
            mensaje="PulpSolverError: CBC no disponible (forzado en prueba)",
        )

    monkeypatch.setattr(servicio, "resolver", _resolver_roto)
    respuesta = cliente.post("/api/optimizar", json=peticion_base)
    assert respuesta.status_code == 500
    cuerpo = respuesta.json()
    assert cuerpo["error"]["codigo"] == "ERROR_SOLVER"
    # Trazabilidad del núcleo preservada en la respuesta.
    resultado = cuerpo["resultado"]
    assert resultado["estado_solver"] == "ERROR_SOLVER"
    assert resultado["estado_ejecucion"] == "FALLIDA"
    assert resultado["z"] is None
    assert resultado["cantidades"] == {}
    assert "fallo técnico" in resultado["interpretacion"]
