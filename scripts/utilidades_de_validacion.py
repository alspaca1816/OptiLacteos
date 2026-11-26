"""Utilidades de presentación para los scripts de validación de OptiLácteos."""

from __future__ import annotations

SEPARADOR = "=" * 78


def encabezado(titulo: str) -> None:
    print()
    print(SEPARADOR)
    print(titulo)
    print(SEPARADOR)


def linea_estado(condicion: bool, descripcion: str) -> str:
    """Devuelve una línea '[OK]/[FALLA] descripción'."""
    marca = "OK   " if condicion else "FALLA"
    return f"[{marca}] {descripcion}"
