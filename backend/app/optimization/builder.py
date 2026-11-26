"""Formulación del modelo de programación lineal en PuLP.

Traduce un ``ParametrosModelo`` validado a un problema de PuLP, guardando
una definición paralela y agnóstica del solver (``RestriccionDefinida``)
que permite al analista calcular lados izquierdos, holguras y activaciones
sin depender de estructuras internas de PuLP.

Decisiones de formulación:
- Variables continuas (justificación en docs/fase1_analisis.md §8).
- La no negatividad se impone con ``lowBound=0`` (no como filas explícitas).
- Las demandas máximas y mínimas se modelan como RESTRICCIONES EXPLÍCITAS
  (no como cotas de variable) para que el solver entregue precios duales
  de cada una.
"""

from __future__ import annotations

from dataclasses import dataclass

import pulp

from .domain import ParametrosModelo, Producto, TipoRestriccion


@dataclass(frozen=True)
class RestriccionDefinida:
    """Definición de una restricción funcional, independiente del solver.

    es_max = True representa "≤"; es_max = False representa "≥".
    """

    clave: str                     # clave interna, p. ej. "res_leche_cruda"
    tipo: TipoRestriccion
    referencia: str                # código del recurso o producto
    nombre: str                    # nombre legible
    descripcion: str               # expresión en lenguaje empresarial
    lado_derecho: float
    coeficientes: dict[str, float]  # código de producto -> coeficiente
    es_max: bool


@dataclass(frozen=True)
class ModeloConstruido:
    """Problema PuLP más el registro paralelo de sus restricciones."""

    problema: pulp.LpProblem
    variables: dict[str, pulp.LpVariable]
    restricciones: dict[str, RestriccionDefinida]


def _consumo(parametros: ParametrosModelo, producto: str, recurso: str) -> float:
    return parametros.consumos.get((producto, recurso), 0.0)


def construir_problema(parametros: ParametrosModelo) -> ModeloConstruido:
    """Construye el problema PL (maximización del margen de contribución)."""
    problema = pulp.LpProblem("OptiLacteos", pulp.LpMaximize)

    variables: dict[str, pulp.LpVariable] = {
        p.codigo: pulp.LpVariable(
            f"x_{p.codigo}", lowBound=0, cat=pulp.LpContinuous
        )
        for p in parametros.productos
    }

    # Función objetivo: maximizar el margen de contribución diario.
    problema += pulp.lpSum(
        p.margen * variables[p.codigo] for p in parametros.productos
    ), "margen_total"

    restricciones: dict[str, RestriccionDefinida] = {}

    # R1..Rm: consumo de cada recurso ≤ disponibilidad.
    for recurso in parametros.recursos:
        clave = f"res_{recurso.codigo}"
        coeficientes = {
            p.codigo: _consumo(parametros, p.codigo, recurso.codigo)
            for p in parametros.productos
        }
        problema += (
            pulp.lpSum(coef * variables[cod] for cod, coef in coeficientes.items())
            <= recurso.disponibilidad,
            clave,
        )
        consumos_texto = " + ".join(
            f"{_formato_coef(coef)}·{cod}" for cod, coef in coeficientes.items() if coef
        )
        restricciones[clave] = RestriccionDefinida(
            clave=clave,
            tipo=TipoRestriccion.RECURSO,
            referencia=recurso.codigo,
            nombre=recurso.nombre,
            descripcion=(
                f"Consumo de {recurso.nombre} ({consumos_texto}) ≤ "
                f"{recurso.disponibilidad:g} {recurso.unidad}/día"
            ),
            lado_derecho=float(recurso.disponibilidad),
            coeficientes=coeficientes,
            es_max=True,
        )

    # Demandas máximas y mínimas por producto (restricciones explícitas).
    for producto in parametros.productos:
        if producto.demanda_max is not None:
            clave = f"dmax_{producto.codigo}"
            problema += (
                variables[producto.codigo] <= producto.demanda_max,
                clave,
            )
            restricciones[clave] = RestriccionDefinida(
                clave=clave,
                tipo=TipoRestriccion.DEMANDA_MAX,
                referencia=producto.codigo,
                nombre=f"Demanda máxima de {producto.nombre}",
                descripcion=(
                    f"Producción de {producto.nombre} ≤ {producto.demanda_max:g} "
                    f"{producto.unidad}/día"
                ),
                lado_derecho=float(producto.demanda_max),
                coeficientes={producto.codigo: 1.0},
                es_max=True,
            )
        if producto.demanda_min > 0:
            clave = f"dmin_{producto.codigo}"
            problema += (
                variables[producto.codigo] >= producto.demanda_min,
                clave,
            )
            restricciones[clave] = RestriccionDefinida(
                clave=clave,
                tipo=TipoRestriccion.DEMANDA_MIN,
                referencia=producto.codigo,
                nombre=f"Demanda mínima de {producto.nombre}",
                descripcion=(
                    f"Producción de {producto.nombre} ≥ {producto.demanda_min:g} "
                    f"{producto.unidad}/día (compromiso)"
                ),
                lado_derecho=float(producto.demanda_min),
                coeficientes={producto.codigo: 1.0},
                es_max=False,
            )

    return ModeloConstruido(
        problema=problema, variables=variables, restricciones=restricciones
    )


def _formato_coef(valor: float) -> str:
    """Representación compacta de un coeficiente para las descripciones."""
    texto = f"{valor:g}"
    return texto
