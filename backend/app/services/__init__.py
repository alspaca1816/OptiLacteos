"""Servicios de negocio: orquestación entre la API y el núcleo.

Este módulo es el único puente entre los esquemas HTTP y el núcleo
matemático. No formula modelos ni recalcula nada: traduce estructuras,
completa el resultado con los certificados disponibles y conserva la
trazabilidad del fingerprint.
"""

from app.services.optimizacion import (
    ejecutar_optimizacion,
    escenario_base_como_peticion,
)

__all__ = ["ejecutar_optimizacion", "escenario_base_como_peticion"]
