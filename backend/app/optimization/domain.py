"""Objetos de dominio del núcleo de optimización.

Define los tipos de datos inmutables que representan los parámetros de un
escenario productivo y el resultado de optimizarlo. Este módulo no importa
PuLP, FastAPI ni la base de datos: cualquier componente (pruebas, API,
servicios) puede construir y consumir estos objetos.

Convenciones:
- Los identificadores de productos y recursos son estables y sirven como
  claves (códigos, no nombres de presentación).
- ``demanda_max = None`` significa "sin tope comercial conocido".
- ``consumos`` es un diccionario disperso: un par (producto, recurso)
  ausente implica consumo nulo. No debe mutarse tras la construcción.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from enum import Enum


class EstadoSolver(str, Enum):
    """Conclusión matemática del solver sobre el modelo.

    - OPTIMO: se encontró y certificó la solución óptima.
    - INViable: no existe ningún punto que cumpla todas las restricciones.
    - NO_ACOTADO: la función objetivo puede crecer sin límite.
    - SIN_SOLUCION: el solver terminó sin conclusión utilizable.
    - ERROR_SOLVER: fallo técnico del solver (no es conclusión matemática).
    """

    OPTIMO = "OPTIMO"
    INViable = "INViable"
    NO_ACOTADO = "NO_ACOTADO"
    SIN_SOLUCION = "SIN_SOLUCION"
    ERROR_SOLVER = "ERROR_SOLVER"


class EstadoEjecucion(str, Enum):
    """Estado del proceso técnico de resolución (independiente del estado matemático)."""

    COMPLETADA = "COMPLETADA"
    FALLIDA = "FALLIDA"


class TipoRestriccion(str, Enum):
    """Clase de restricción funcional del modelo."""

    RECURSO = "RECURSO"          # consumo de un recurso ≤ disponibilidad
    DEMANDA_MAX = "DEMANDA_MAX"  # producción de un producto ≤ demanda máxima
    DEMANDA_MIN = "DEMANDA_MIN"  # producción de un producto ≥ demanda mínima


@dataclass(frozen=True)
class Producto:
    """Producto comercializable de la empresa.

    Atributos:
        codigo: identificador estable (letras, números y guion bajo).
        nombre: nombre de presentación para la interfaz.
        unidad: unidad de medida comercial (p. ej. "L", "kg").
        margen: margen de contribución por unidad, en COP (≥ 0).
        demanda_max: tope comercial diario; None = sin tope.
        demanda_min: producción mínima comprometida (por defecto 0).
    """

    codigo: str
    nombre: str
    unidad: str
    margen: float
    demanda_max: float | None = None
    demanda_min: float = 0.0


@dataclass(frozen=True)
class Recurso:
    """Factor productivo compartido.

    Atributos:
        codigo: identificador estable.
        nombre: nombre de presentación.
        unidad: unidad de medida del recurso (p. ej. "L", "h").
        disponibilidad: cantidad disponible por día (≥ 0).
    """

    codigo: str
    nombre: str
    unidad: str
    disponibilidad: float


@dataclass(frozen=True)
class ParametrosModelo:
    """Conjunto completo de parámetros matemáticos de un escenario."""

    productos: tuple[Producto, ...]
    recursos: tuple[Recurso, ...]
    consumos: dict[tuple[str, str], float]


@dataclass(frozen=True)
class RestriccionInfo:
    """Estado de una restricción funcional en la solución encontrada.

    La holgura se define siempre ≥ 0: en restricciones "≤" es el recurso
    no utilizado; en restricciones "≥" es el margen de cumplimiento.
    """

    tipo: TipoRestriccion
    codigo: str
    nombre: str
    descripcion: str
    lado_derecho: float
    valor_izquierdo: float
    holgura: float
    activa: bool
    precio_dual: float | None = None

    def to_dict(self) -> dict:
        return {
            "tipo": self.tipo.value,
            "codigo": self.codigo,
            "nombre": self.nombre,
            "descripcion": self.descripcion,
            "lado_derecho": self.lado_derecho,
            "valor_izquierdo": self.valor_izquierdo,
            "holgura": self.holgura,
            "activa": self.activa,
            "precio_dual": self.precio_dual,
        }


@dataclass(frozen=True)
class EvaluacionRestriccion:
    """Evaluación de una restricción hecha por el verificador independiente."""

    codigo: str
    descripcion: str
    valor_izquierdo: float
    lado_derecho: float
    satisfecha: bool

    def to_dict(self) -> dict:
        return {
            "codigo": self.codigo,
            "descripcion": self.descripcion,
            "valor_izquierdo": self.valor_izquierdo,
            "lado_derecho": self.lado_derecho,
            "satisfecha": self.satisfecha,
        }


@dataclass(frozen=True)
class VerificacionIndependiente:
    """Verificación aritmética del resultado, recalculada fuera del solver.

    Su propósito es detectar cualquier inconsistencia entre lo que el
    solver reporta y lo que dicta la aritmética del modelo: función
    objetivo recalculada desde las cantidades, consumo de recursos por
    restricción, cumplimiento de demandas y no negatividad.
    """

    z_solver: float
    z_recalculado: float
    diferencia_z: float
    consistente_z: bool
    consistencia_restricciones: bool
    todas_satisfechas: bool
    no_negatividad_ok: bool
    evaluaciones: tuple[EvaluacionRestriccion, ...] = ()

    @property
    def correcta(self) -> bool:
        """Cierto si la solución es aritméticamente coherente y factible."""
        return (
            self.consistente_z
            and self.consistencia_restricciones
            and self.todas_satisfechas
            and self.no_negatividad_ok
        )

    def to_dict(self) -> dict:
        return {
            "z_solver": self.z_solver,
            "z_recalculado": self.z_recalculado,
            "diferencia_z": self.diferencia_z,
            "consistente_z": self.consistente_z,
            "consistencia_restricciones": self.consistencia_restricciones,
            "todas_satisfechas": self.todas_satisfechas,
            "no_negatividad_ok": self.no_negatividad_ok,
            "correcta": self.correcta,
            "evaluaciones": [e.to_dict() for e in self.evaluaciones],
        }


@dataclass(frozen=True)
class ResultadoOptimizacion:
    """Resultado completo de una ejecución del modelo.

    Los campos matemáticos (z, cantidades, restricciones, verificación)
    solo se llenan cuando el estado del solver es OPTIMO.
    """

    estado_solver: EstadoSolver
    estado_ejecucion: EstadoEjecucion
    z: float | None = None
    cantidades: dict[str, float] = field(default_factory=dict)
    valores_reducidos: dict[str, float] = field(default_factory=dict)
    restricciones: tuple[RestriccionInfo, ...] = ()
    verificacion: VerificacionIndependiente | None = None
    interpretacion: str = ""
    duracion_ms: float = 0.0
    fingerprint: str = ""
    mensaje: str | None = None

    def to_dict(self) -> dict:
        """Serializa el resultado a estructuras JSON-serializables."""
        return {
            "estado_solver": self.estado_solver.value,
            "estado_ejecucion": self.estado_ejecucion.value,
            "z": self.z,
            "cantidades": dict(self.cantidades),
            "valores_reducidos": dict(self.valores_reducidos),
            "restricciones": [r.to_dict() for r in self.restricciones],
            "verificacion": self.verificacion.to_dict() if self.verificacion else None,
            "interpretacion": self.interpretacion,
            "duracion_ms": self.duracion_ms,
            "fingerprint": self.fingerprint,
            "mensaje": self.mensaje,
        }


def _redondear(valor: float | None) -> float | None:
    """Normaliza un flotante para serialización canónica (estable entre ejecuciones)."""
    if valor is None:
        return None
    return round(float(valor), 10)


def fingerprint_parametros(parametros: ParametrosModelo) -> str:
    """Huella SHA-256 del contenido matemático de los parámetros.

    Criterios de diseño (documentados en docs/fase2_diseno.md §6.2):
    - Incluye códigos, unidades, márgenes, demandas, disponibilidades y
      consumos: todo lo que cambia el modelo matemático.
    - Excluye nombres de presentación (cambios cosméticos no invalidan
      una solución).
    - Es insensible al orden de productos y recursos (listas ordenadas).
    - Los flotantes se redondean a 10 decimales para estabilidad.
    """
    carga = {
        "productos": sorted(
            (
                {
                    "codigo": p.codigo,
                    "unidad": p.unidad,
                    "margen": _redondear(p.margen),
                    "demanda_max": _redondear(p.demanda_max),
                    "demanda_min": _redondear(p.demanda_min),
                }
                for p in parametros.productos
            ),
            key=lambda d: d["codigo"],
        ),
        "recursos": sorted(
            (
                {
                    "codigo": r.codigo,
                    "unidad": r.unidad,
                    "disponibilidad": _redondear(r.disponibilidad),
                }
                for r in parametros.recursos
            ),
            key=lambda d: d["codigo"],
        ),
        "consumos": sorted(
            (producto, recurso, _redondear(cantidad))
            for (producto, recurso), cantidad in parametros.consumos.items()
        ),
    }
    texto = json.dumps(carga, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()
