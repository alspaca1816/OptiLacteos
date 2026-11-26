"""Caso de uso: ejecutar una optimización y enriquecer el resultado.

Responsabilidades:
1. Traducir ``PeticionOptimizacion`` (esquema HTTP) a ``ParametrosModelo``
   (dominio del núcleo), detectando entradas que el diccionario de
   consumos colapsaría en silencio (claves duplicadas).
2. Delegar la resolución a ``app.optimization.resolver`` (núcleo puro,
   sin modificaciones).
3. Adjuntar los certificados disponibles cuando hay óptimo: utilización
   de recursos y optimalidad por enumeración exhaustiva de vértices.

Lo que NO hace: matemáticas, persistencia, HTTP. Cada capa conserva su
responsabilidad (Fase 2 §3).
"""

from __future__ import annotations

from app.api.errors import ResultadoSolverFallido
from app.api.schemas.entrada import (
    PeticionOptimizacion,
)
from app.optimization import (
    EstadoEjecucion,
    EstadoSolver,
    ParametrosInvalidos,
    ParametrosModelo,
    Producto,
    Recurso,
    escenario_base,
    resolver,
    utilizacion_recursos,
    verificar_optimalidad_exhaustiva,
)


def _a_parametros_modelo(peticion: PeticionOptimizacion) -> ParametrosModelo:
    """Traduce el esquema HTTP al objeto de dominio del núcleo.

    Un consumo duplicado (mismo producto y recurso) se rechaza aquí:
    el diccionario del dominio lo silenciaría quedándose con el último
    valor, y esa ambigüedad no debe resolverse sin avisar al usuario.
    """
    consumos: dict[tuple[str, str], float] = {}
    duplicados: list[str] = []
    for consumo in peticion.consumos:
        clave = (consumo.producto, consumo.recurso)
        if clave in consumos:
            duplicados.append(
                f"Consumo duplicado ({consumo.producto}, {consumo.recurso}): "
                "envíe una sola entrada por par producto-recurso."
            )
        consumos[clave] = consumo.cantidad
    if duplicados:
        raise ParametrosInvalidos(duplicados)

    return ParametrosModelo(
        productos=tuple(
            Producto(
                codigo=p.codigo,
                nombre=p.nombre,
                unidad=p.unidad,
                margen=p.margen,
                demanda_max=p.demanda_max,
                demanda_min=p.demanda_min,
            )
            for p in peticion.productos
        ),
        recursos=tuple(
            Recurso(
                codigo=r.codigo,
                nombre=r.nombre,
                unidad=r.unidad,
                disponibilidad=r.disponibilidad,
            )
            for r in peticion.recursos
        ),
        consumos=consumos,
    )


def ejecutar_optimizacion(peticion: PeticionOptimizacion) -> dict:
    """Ejecuta el caso de uso completo y devuelve la respuesta estructurada.

    Returns:
        Diccionario JSON-serializable con el resultado del núcleo más los
        certificados disponibles.

    Raises:
        ParametrosInvalidos: la barrera matemática rechazó los datos.
        ResultadoSolverFallido: el núcleo reportó un fallo técnico.
    """
    parametros = _a_parametros_modelo(peticion)
    resultado = resolver(
        parametros, tiempo_maximo_s=peticion.tiempo_maximo_s
    )
    respuesta = resultado.to_dict()

    if resultado.estado_ejecucion is EstadoEjecucion.FALLIDA:
        # Conclusión técnica (ERROR_SOLVER): respuesta 500 controlada con
        # la trazabilidad del núcleo. Nunca se simulan resultados.
        raise ResultadoSolverFallido(respuesta)

    if resultado.estado_solver is EstadoSolver.OPTIMO:
        respuesta["utilizacion_recursos"] = [
            u.to_dict()
            for u in utilizacion_recursos(parametros, resultado.restricciones)
        ]
        if peticion.certificado_optimalidad:
            certificado = verificar_optimalidad_exhaustiva(
                parametros, resultado.z
            )
            respuesta["certificado_optimalidad"] = certificado.to_dict()
        else:
            respuesta["certificado_optimalidad"] = None

    return respuesta


def escenario_base_como_peticion() -> dict:
    """Devuelve el escenario base en la forma que espera el formulario.

    Es la misma estructura de ``POST /api/optimizar``: el frontend puede
    precargarla y reenviarla sin transformaciones. Los valores provienen
    de la fuente única de verdad del núcleo (``escenario_base()``).
    """
    parametros = escenario_base()
    return {
        "nombre": "Escenario base",
        "descripcion": (
            "Datos simulados del enunciado (empresa agroindustrial de Montería, "
            "Córdoba): 3 productos y 3 recursos. Solución de referencia: "
            "600 L de leche pasteurizada, 300 L de yogur, 10 kg de queso, "
            "margen de $1.140.000 COP/día."
        ),
        "productos": [
            {
                "codigo": p.codigo,
                "nombre": p.nombre,
                "unidad": p.unidad,
                "margen": p.margen,
                "demanda_max": p.demanda_max,
                "demanda_min": p.demanda_min,
            }
            for p in parametros.productos
        ],
        "recursos": [
            {
                "codigo": r.codigo,
                "nombre": r.nombre,
                "unidad": r.unidad,
                "disponibilidad": r.disponibilidad,
            }
            for r in parametros.recursos
        ],
        "consumos": [
            {"producto": producto, "recurso": recurso, "cantidad": cantidad}
            for (producto, recurso), cantidad in parametros.consumos.items()
        ],
    }
