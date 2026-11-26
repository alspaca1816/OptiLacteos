"""Resolución del modelo con PuLP + CBC.

Punto de entrada: ``resolver(parametros) -> ResultadoOptimizacion``.

Comportamiento contractual:
- Parámetros inválidos -> lanza ``ParametrosInvalidos`` (no hay ejecución).
- Conclusión matemática (óptimo/inviable/no acotado/sin solución) ->
  resultado con ``estado_ejecucion = COMPLETADA``: el proceso terminó
  bien; la inviabilidad es una conclusión legítima, no un error.
- Fallo técnico del solver -> resultado con ``ERROR_SOLVER`` y
  ``estado_ejecucion = FALLIDA`` y mensaje explicativo; nunca se
  sustituye por datos simulados.

Compatibilidad: PuLP 2.x expone el CBC empaquetado como ``PULP_CBC_CMD``;
PuLP >= 4 lo renombró ``COIN_CMD`` y ya no incluye el binario. El
proyecto fija ``pulp>=2.9,<3`` (ver requirements.txt) pero el código
tolera ambas APIs.
"""

from __future__ import annotations

import time

import pulp

from .analyzer import clasificar_restricciones, interpretar, verificar
from .builder import construir_problema
from .domain import (
    EstadoEjecucion,
    EstadoSolver,
    ParametrosModelo,
    ResultadoOptimizacion,
    fingerprint_parametros,
)
from .exceptions import ParametrosInvalidos
from .validation import validar_parametros

#: Mapa de estados de PuLP a la taxonomía del proyecto.
_ESTADOS_PULP = {
    pulp.LpStatusOptimal: EstadoSolver.OPTIMO,
    pulp.LpStatusInfeasible: EstadoSolver.INViable,
    pulp.LpStatusUnbounded: EstadoSolver.NO_ACOTADO,
    pulp.LpStatusUndefined: EstadoSolver.SIN_SOLUCION,
    pulp.LpStatusNotSolved: EstadoSolver.SIN_SOLUCION,
}


def _comando_cbc(msg: bool, tiempo_maximo_s: int | None):
    """Crea el solver CBC empaquetado, compatible con PuLP 2.x y 4.x."""
    argumentos: dict = {"msg": msg}
    if tiempo_maximo_s is not None:
        argumentos["timeLimit"] = tiempo_maximo_s
    clase = getattr(pulp, "PULP_CBC_CMD", None)
    if clase is None:  # PuLP >= 4
        clase = pulp.COIN_CMD
    return clase(**argumentos)


def resolver(
    parametros: ParametrosModelo,
    *,
    tiempo_maximo_s: int | None = 30,
    verbose: bool = False,
) -> ResultadoOptimizacion:
    """Valida, formula, resuelve y analiza el modelo del escenario.

    Args:
        parametros: conjunto validable de productos, recursos y consumos.
        tiempo_maximo_s: límite de tiempo del solver (segundos).
        verbose: si es True, CBC imprime su registro técnico.

    Returns:
        ResultadoOptimizacion completo, con verificación independiente e
        interpretación cuando el estado es OPTIMO.

    Raises:
        ParametrosInvalidos: si los parámetros violan las reglas de negocio.
    """
    inicio = time.perf_counter()
    validar_parametros(parametros)
    huella = fingerprint_parametros(parametros)

    try:
        modelo = construir_problema(parametros)
        modelo.problema.solve(_comando_cbc(verbose, tiempo_maximo_s))
        estado_solver = _ESTADOS_PULP.get(
            modelo.problema.status, EstadoSolver.SIN_SOLUCION
        )
        duracion_ms = (time.perf_counter() - inicio) * 1000.0

        if estado_solver is EstadoSolver.OPTIMO:
            return _empaquetar_optimo(parametros, modelo, huella, duracion_ms)

        return ResultadoOptimizacion(
            estado_solver=estado_solver,
            estado_ejecucion=EstadoEjecucion.COMPLETADA,
            interpretacion=interpretar(parametros, estado_solver, {}, None, ()),
            duracion_ms=duracion_ms,
            fingerprint=huella,
        )

    except ParametrosInvalidos:
        raise
    except Exception as exc:  # fallo técnico del solver o de su integración
        duracion_ms = (time.perf_counter() - inicio) * 1000.0
        return ResultadoOptimizacion(
            estado_solver=EstadoSolver.ERROR_SOLVER,
            estado_ejecucion=EstadoEjecucion.FALLIDA,
            interpretacion=interpretar(
                parametros, EstadoSolver.ERROR_SOLVER, {}, None, ()
            ),
            duracion_ms=duracion_ms,
            fingerprint=huella,
            mensaje=f"{type(exc).__name__}: {exc}",
        )


def _empaquetar_optimo(
    parametros: ParametrosModelo,
    modelo,
    huella: str,
    duracion_ms: float,
) -> ResultadoOptimizacion:
    """Extrae cantidades, duales y costos reducidos de una solución óptima."""
    cantidades = {
        codigo: float(variable.value() or 0.0)
        for codigo, variable in modelo.variables.items()
    }
    z = float(pulp.value(modelo.problema.objective) or 0.0)
    duales = {
        clave: (restriccion.pi if restriccion.pi is not None else None)
        for clave, restriccion in modelo.problema.constraints.items()
    }
    valores_reducidos = {
        codigo: (variable.dj if variable.dj is not None else 0.0)
        for codigo, variable in modelo.variables.items()
    }

    restricciones = clasificar_restricciones(
        modelo.restricciones, cantidades, duales
    )
    verificacion = verificar(parametros, cantidades, z, restricciones)
    interpretacion = interpretar(
        parametros, EstadoSolver.OPTIMO, cantidades, z, restricciones
    )

    return ResultadoOptimizacion(
        estado_solver=EstadoSolver.OPTIMO,
        estado_ejecucion=EstadoEjecucion.COMPLETADA,
        z=z,
        cantidades=cantidades,
        valores_reducidos=valores_reducidos,
        restricciones=restricciones,
        verificacion=verificacion,
        interpretacion=interpretacion,
        duracion_ms=duracion_ms,
        fingerprint=huella,
    )
