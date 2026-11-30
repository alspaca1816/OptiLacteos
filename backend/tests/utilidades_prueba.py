"""Utilidades de prueba: derivaciones inmutables de escenarios."""

from __future__ import annotations

from dataclasses import replace

from app.optimization import ParametrosModelo


def cambiar_recurso(
    parametros: ParametrosModelo, codigo_recurso: str, **cambios
) -> ParametrosModelo:
    """Devuelve una copia del escenario con un recurso modificado."""
    recursos = tuple(
        replace(r, **cambios) if r.codigo == codigo_recurso else r
        for r in parametros.recursos
    )
    return replace(parametros, recursos=recursos)


def cambiar_producto(
    parametros: ParametrosModelo, codigo_producto: str, **cambios
) -> ParametrosModelo:
    """Devuelve una copia del escenario con un producto modificado."""
    productos = tuple(
        replace(p, **cambios) if p.codigo == codigo_producto else p
        for p in parametros.productos
    )
    return replace(parametros, productos=productos)
