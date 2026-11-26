"""Validación de parámetros del escenario (barrera matemática del sistema).

Estas reglas se aplican ANTES de formular el modelo y son la misma barrera
que usa la suite de pruebas, independiente de la validación HTTP (Pydantic)
y de la validación visual del frontend. La validación del servidor es la
definitiva: el frontend solo mejora la experiencia de uso.

Reglas:
- Al menos un producto; códigos únicos y con formato seguro.
- Márgenes, disponibilidades, consumos y demandas mínimas: finitos y ≥ 0
  (los negativos carecen de sentido operativo en este dominio).
- Demanda máxima: finita y > 0 cuando se define (None = sin tope).
- demanda_min ≤ demanda_max cuando ambos existen.
- Las claves de consumo deben referenciar productos y recursos existentes.
"""

from __future__ import annotations

import math
import re

from .domain import ParametrosModelo
from .exceptions import ParametrosInvalidos

patron_codigo = re.compile(r"^[A-Za-z0-9_]{1,32}$")


def _es_finito(valor: float) -> bool:
    return isinstance(valor, (int, float)) and math.isfinite(float(valor))


def validar_parametros(parametros: ParametrosModelo) -> None:
    """Valida el conjunto de parámetros o lanza ``ParametrosInvalidos``.

    Acumula TODOS los errores detectados (uno por mensaje) para que el
    usuario corrija el formulario completo de una sola vez.
    """
    errores: list[str] = []

    # --- Productos -----------------------------------------------------------
    if not parametros.productos:
        errores.append("El escenario debe tener al menos un producto.")

    codigos_productos: set[str] = set()
    for producto in parametros.productos:
        if not patron_codigo.match(producto.codigo or ""):
            errores.append(
                f"Producto '{producto.codigo}': el código debe tener entre 1 y 32 "
                "caracteres (letras, números o guion bajo)."
            )
        if producto.codigo in codigos_productos:
            errores.append(f"Código de producto duplicado: '{producto.codigo}'.")
        codigos_productos.add(producto.codigo)

        if not (producto.nombre or "").strip():
            errores.append(f"Producto '{producto.codigo}': el nombre es obligatorio.")
        if not (producto.unidad or "").strip():
            errores.append(f"Producto '{producto.codigo}': la unidad es obligatoria (p. ej. L o kg).")

        if not _es_finito(producto.margen):
            errores.append(f"Producto '{producto.codigo}': el margen debe ser un número finito.")
        elif producto.margen < 0:
            errores.append(
                f"Producto '{producto.codigo}': el margen de contribución no puede ser negativo."
            )

        if not _es_finito(producto.demanda_min):
            errores.append(f"Producto '{producto.codigo}': la demanda mínima debe ser numérica.")
        elif producto.demanda_min < 0:
            errores.append(
                f"Producto '{producto.codigo}': la demanda mínima no puede ser negativa."
            )

        if producto.demanda_max is not None:
            if not _es_finito(producto.demanda_max):
                errores.append(
                    f"Producto '{producto.codigo}': la demanda máxima debe ser numérica."
                )
            elif producto.demanda_max <= 0:
                errores.append(
                    f"Producto '{producto.codigo}': la demanda máxima debe ser mayor que 0 "
                    "(use null para indicar sin tope)."
                )
            elif _es_finito(producto.demanda_min) and producto.demanda_min > producto.demanda_max:
                errores.append(
                    f"Producto '{producto.codigo}': la demanda mínima "
                    f"({producto.demanda_min}) no puede superar la máxima ({producto.demanda_max})."
                )

    # --- Recursos ------------------------------------------------------------
    codigos_recursos: set[str] = set()
    for recurso in parametros.recursos:
        if not patron_codigo.match(recurso.codigo or ""):
            errores.append(
                f"Recurso '{recurso.codigo}': el código debe tener entre 1 y 32 "
                "caracteres (letras, números o guion bajo)."
            )
        if recurso.codigo in codigos_recursos:
            errores.append(f"Código de recurso duplicado: '{recurso.codigo}'.")
        codigos_recursos.add(recurso.codigo)

        if not (recurso.nombre or "").strip():
            errores.append(f"Recurso '{recurso.codigo}': el nombre es obligatorio.")
        if not (recurso.unidad or "").strip():
            errores.append(f"Recurso '{recurso.codigo}': la unidad es obligatoria (p. ej. L o h).")

        if not _es_finito(recurso.disponibilidad):
            errores.append(f"Recurso '{recurso.codigo}': la disponibilidad debe ser un número finito.")
        elif recurso.disponibilidad < 0:
            errores.append(
                f"Recurso '{recurso.codigo}': la disponibilidad no puede ser negativa."
            )

    # --- Consumos ------------------------------------------------------------
    for (codigo_producto, codigo_recurso), cantidad in parametros.consumos.items():
        if codigo_producto not in codigos_productos:
            errores.append(
                f"Consumo ({codigo_producto}, {codigo_recurso}): el producto no existe "
                "en el escenario."
            )
        if codigo_recurso not in codigos_recursos:
            errores.append(
                f"Consumo ({codigo_producto}, {codigo_recurso}): el recurso no existe "
                "en el escenario."
            )
        if not _es_finito(cantidad):
            errores.append(
                f"Consumo ({codigo_producto}, {codigo_recurso}): la cantidad debe ser "
                "un número finito."
            )
        elif cantidad < 0:
            errores.append(
                f"Consumo ({codigo_producto}, {codigo_recurso}): el consumo no puede "
                "ser negativo."
            )

    if errores:
        raise ParametrosInvalidos(errores)
