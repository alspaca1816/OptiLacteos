"""Enumeración exhaustiva de vértices: verificación académica de optimalidad.

Herramienta de verificación independiente del solver: construye todos los
vértices del politopo factible resolviendo cada sistema de n restricciones
tomadas como igualdades (eliminación gaussiana con pivoteo parcial, en
Python puro, sin depender del solver), evalúa la función objetivo en cada
vértice factible y compara el mejor valor con el que reporta el solver.

Al ser un procedimiento combinatorio (C(m+n, n) sistemas), se limita su
uso a modelos pequeños (n <= 4 variables), suficiente para el alcance
académico y para demostrar la optimalidad del escenario base.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass

from .domain import ParametrosModelo, Producto, Recurso, TipoRestriccion


@dataclass(frozen=True)
class Vertice:
    """Un vértice factible del politopo."""

    punto: tuple[float, ...]
    z: float
    restricciones_definidoras: tuple[str, ...]


@dataclass(frozen=True)
class InformeEnumeracion:
    """Resultado de la enumeración exhaustiva."""

    numero_variables: int
    sistemas_evaluados: int
    sistemas_singulares: int
    vertices: tuple[Vertice, ...]
    mejor_z: float | None
    mejor_punto: tuple[float, ...] | None
    optimo_unico: bool | None
    omitida: bool = False
    motivo_omision: str | None = None

    def to_dict(self) -> dict:
        return {
            "numero_variables": self.numero_variables,
            "sistemas_evaluados": self.sistemas_evaluados,
            "sistemas_singulares": self.sistemas_singulares,
            "numero_vertices": len(self.vertices),
            "mejor_z": self.mejor_z,
            "mejor_punto": list(self.mejor_punto) if self.mejor_punto else None,
            "optimo_unico": self.optimo_unico,
            "omitida": self.omitida,
            "motivo_omision": self.motivo_omision,
        }


@dataclass(frozen=True)
class InformeOptimalidad:
    """Comparación entre la enumeración exhaustiva y el resultado del solver."""

    enumeracion: InformeEnumeracion
    z_solver: float | None
    z_enumeracion: float | None
    coincide: bool | None  # None si no se puede comparar

    def to_dict(self) -> dict:
        return {
            "enumeracion": self.enumeracion.to_dict(),
            "z_solver": self.z_solver,
            "z_enumeracion": self.z_enumeracion,
            "coincide": self.coincide,
        }


def _resolver_sistema(matriz: list[list[float]], vector: list[float]) -> list[float] | None:
    """Resuelve un sistema lineal cuadrado; None si es singular."""
    n = len(vector)
    aumentada = [list(fila) + [vector[i]] for i, fila in enumerate(matriz)]
    for columna in range(n):
        pivote = max(range(columna, n), key=lambda f: abs(aumentada[f][columna]))
        if abs(aumentada[pivote][columna]) < 1e-10:
            return None
        aumentada[columna], aumentada[pivote] = aumentada[pivote], aumentada[columna]
        for fila in range(columna + 1, n):
            factor = aumentada[fila][columna] / aumentada[columna][columna]
            for col in range(columna, n + 1):
                aumentada[fila][col] -= factor * aumentada[columna][col]
    solucion = [0.0] * n
    for i in range(n - 1, -1, -1):
        solucion[i] = (
            aumentada[i][n]
            - sum(aumentada[i][j] * solucion[j] for j in range(i + 1, n))
        ) / aumentada[i][i]
    return solucion


@dataclass(frozen=True)
class _Fila:
    """Restricción en forma de fila: coefs·x (<=|>=) rhs."""

    nombre: str
    coeficientes: tuple[float, ...]
    lado_derecho: float
    es_max: bool


def _construir_filas(parametros: ParametrosModelo) -> list[_Fila]:
    productos: tuple[Producto, ...] = parametros.productos
    recursos: tuple[Recurso, ...] = parametros.recursos
    filas: list[_Fila] = []

    for recurso in recursos:
        coeficientes = tuple(
            parametros.consumos.get((p.codigo, recurso.codigo), 0.0) for p in productos
        )
        filas.append(_Fila(f"res_{recurso.codigo}", coeficientes, recurso.disponibilidad, True))

    for producto in productos:
        indice = [p.codigo for p in productos].index(producto.codigo)
        if producto.demanda_max is not None:
            coeficientes = tuple(
                1.0 if i == indice else 0.0 for i in range(len(productos))
            )
            filas.append(
                _Fila(f"dmax_{producto.codigo}", coeficientes, producto.demanda_max, True)
            )
        if producto.demanda_min > 0:
            coeficientes = tuple(
                1.0 if i == indice else 0.0 for i in range(len(productos))
            )
            filas.append(
                _Fila(f"dmin_{producto.codigo}", coeficientes, producto.demanda_min, False)
            )

    # No negatividad: x_j >= 0 (fila "≥", lado derecho 0).
    for i, producto in enumerate(productos):
        coeficientes = tuple(1.0 if j == i else 0.0 for j in range(len(productos)))
        filas.append(_Fila(f"no_neg_{producto.codigo}", coeficientes, 0.0, False))

    return filas


def _es_factible(punto: list[float], filas: list[_Fila]) -> bool:
    """Verifica un punto contra TODAS las filas (la no negatividad está
    incluida como filas ``no_neg_*``)."""
    tolerancia_base = 1e-7
    for fila in filas:
        lhs = sum(c * x for c, x in zip(fila.coeficientes, punto))
        tolerancia = tolerancia_base * max(1.0, abs(fila.lado_derecho), abs(lhs))
        if fila.es_max and lhs > fila.lado_derecho + tolerancia:
            return False
        if not fila.es_max and lhs < fila.lado_derecho - tolerancia:
            return False
    return True


def enumerar_vertices(
    parametros: ParametrosModelo, limite_variables: int = 4
) -> InformeEnumeracion:
    """Enumera todos los vértices factibles del politopo del escenario."""
    productos = parametros.productos
    n = len(productos)

    if n == 0 or n > limite_variables:
        return InformeEnumeracion(
            numero_variables=n,
            sistemas_evaluados=0,
            sistemas_singulares=0,
            vertices=(),
            mejor_z=None,
            mejor_punto=None,
            optimo_unico=None,
            omitida=True,
            motivo_omision=(
                f"La enumeración exhaustiva está limitada a {limite_variables} variables "
                f"(el escenario tiene {n})."
            ),
        )

    filas = _construir_filas(parametros)
    margenes = [p.margen for p in productos]
    codigos = [p.codigo for p in productos]

    vertices: dict[tuple[float, ...], Vertice] = {}
    sistemas_evaluados = 0
    sistemas_singulares = 0

    for combinacion in itertools.combinations(range(len(filas)), n):
        sistemas_evaluados += 1
        matriz = [list(filas[i].coeficientes) for i in combinacion]
        vector = [filas[i].lado_derecho for i in combinacion]
        solucion = _resolver_sistema(matriz, vector)
        if solucion is None:
            sistemas_singulares += 1
            continue
        if not _es_factible(solucion, filas):
            continue
        clave = tuple(round(x, 7) for x in solucion)
        if clave in vertices:
            continue
        z = sum(m * x for m, x in zip(margenes, solucion))
        vertices[clave] = Vertice(
            punto=tuple(solucion),
            z=z,
            restricciones_definidoras=tuple(filas[i].nombre for i in combinacion),
        )

    lista = sorted(vertices.values(), key=lambda v: v.z, reverse=True)
    if not lista:
        return InformeEnumeracion(
            numero_variables=n,
            sistemas_evaluados=sistemas_evaluados,
            sistemas_singulares=sistemas_singulares,
            vertices=(),
            mejor_z=None,
            mejor_punto=None,
            optimo_unico=None,
        )

    mejor = lista[0]
    tolerancia = 1e-6 * max(1.0, abs(mejor.z))
    empatados = [v for v in lista if abs(v.z - mejor.z) <= tolerancia]

    return InformeEnumeracion(
        numero_variables=n,
        sistemas_evaluados=sistemas_evaluados,
        sistemas_singulares=sistemas_singulares,
        vertices=tuple(lista),
        mejor_z=mejor.z,
        mejor_punto=mejor.punto,
        optimo_unico=len(empatados) == 1,
    )


def verificar_optimalidad_exhaustiva(
    parametros: ParametrosModelo, z_solver: float | None
) -> InformeOptimalidad:
    """Compara el Z del solver con el mejor Z obtenido por enumeración exhaustiva."""
    enumeracion = enumerar_vertices(parametros)
    if enumeracion.omitida or enumeracion.mejor_z is None or z_solver is None:
        return InformeOptimalidad(enumeracion, z_solver, enumeracion.mejor_z, None)
    tolerancia = 1e-6 * max(1.0, abs(z_solver), abs(enumeracion.mejor_z))
    return InformeOptimalidad(
        enumeracion, z_solver, enumeracion.mejor_z, abs(z_solver - enumeracion.mejor_z) <= tolerancia
    )
