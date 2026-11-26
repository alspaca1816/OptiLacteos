"""Núcleo de optimización de OptiLácteos.

Paquete deliberadamente puro: no importa FastAPI, SQLAlchemy ni ningún
componente de presentación. Se ejecuta y prueba de forma independiente
(consulte docs/fase3_validacion.md).

Uso típico::

    from app.optimization import ParametrosModelo, resolver
    resultado = resolver(parametros)   # -> ResultadoOptimizacion
"""

from .domain import (
    EstadoEjecucion,
    EstadoSolver,
    EvaluacionRestriccion,
    ParametrosModelo,
    Producto,
    Recurso,
    RestriccionInfo,
    ResultadoOptimizacion,
    TipoRestriccion,
    VerificacionIndependiente,
    fingerprint_parametros,
)
from .exceptions import ErrorSolver, ParametrosInvalidos
from .validation import validar_parametros
from .builder import construir_problema
from .solver import resolver
from .analyzer import (
    UtilizacionRecurso,
    clasificar_restricciones,
    interpretar,
    utilizacion_recursos,
    verificar,
)
from .enumeracion import (
    InformeEnumeracion,
    InformeOptimalidad,
    enumerar_vertices,
    verificar_optimalidad_exhaustiva,
)
from .escenarios import escenario_base

__all__ = [
    "EstadoEjecucion",
    "EstadoSolver",
    "EvaluacionRestriccion",
    "ParametrosModelo",
    "Producto",
    "Recurso",
    "RestriccionInfo",
    "ResultadoOptimizacion",
    "TipoRestriccion",
    "VerificacionIndependiente",
    "ErrorSolver",
    "ParametrosInvalidos",
    "construir_problema",
    "clasificar_restricciones",
    "interpretar",
    "resolver",
    "utilizacion_recursos",
    "UtilizacionRecurso",
    "validar_parametros",
    "verificar",
    "verificar_optimalidad_exhaustiva",
    "enumerar_vertices",
    "InformeEnumeracion",
    "InformeOptimalidad",
    "escenario_base",
    "fingerprint_parametros",
]
