"""Escenarios de referencia del proyecto.

El escenario base reproduce EXACTAMENTE el modelo del enunciado (datos
simulados de la empresa de Montería). Es la fuente única de verdad para
las pruebas de la Fase 3 y para la siembra de la base de datos en la
Fase 4: ninguna prueba ni componente debe duplicar estos valores.

Correspondencia con el modelo de referencia (docs/fase1_analisis.md §3):

- Función objetivo: Z = 900·x1 + 1800·x2 + 6000·x3
- R1 leche cruda:    1·x1 + 1·x2 + 10·x3 ≤ 1000
- R2 mano de obra:   0,02·x1 + 0,04·x2 + 0,25·x3 ≤ 40
- R3 maquinaria:     0,01·x1 + 0,03·x2 + 0,20·x3 ≤ 30
- R4..R6 demanda máxima: x1 ≤ 600, x2 ≤ 300, x3 ≤ 50
"""

from __future__ import annotations

from .domain import ParametrosModelo, Producto, Recurso


def escenario_base() -> ParametrosModelo:
    """Construye el escenario base del enunciado (datos simulados)."""
    leche = Producto(
        codigo="leche_pasteurizada",
        nombre="Leche pasteurizada",
        unidad="L",
        margen=900.0,
        demanda_max=600.0,
    )
    yogur = Producto(
        codigo="yogur",
        nombre="Yogur",
        unidad="L",
        margen=1800.0,
        demanda_max=300.0,
    )
    queso = Producto(
        codigo="queso",
        nombre="Queso",
        unidad="kg",
        margen=6000.0,
        demanda_max=50.0,
    )

    leche_cruda = Recurso("leche_cruda", "Leche cruda", "L", 1000.0)
    mano_obra = Recurso("mano_obra", "Mano de obra", "h", 40.0)
    maquinaria = Recurso("maquinaria", "Maquinaria", "h", 30.0)

    consumos = {
        # (producto, recurso): consumo por unidad de producto
        ("leche_pasteurizada", "leche_cruda"): 1.0,
        ("yogur", "leche_cruda"): 1.0,
        ("queso", "leche_cruda"): 10.0,
        ("leche_pasteurizada", "mano_obra"): 0.02,
        ("yogur", "mano_obra"): 0.04,
        ("queso", "mano_obra"): 0.25,
        ("leche_pasteurizada", "maquinaria"): 0.01,
        ("yogur", "maquinaria"): 0.03,
        ("queso", "maquinaria"): 0.20,
    }

    return ParametrosModelo(
        productos=(leche, yogur, queso),
        recursos=(leche_cruda, mano_obra, maquinaria),
        consumos=consumos,
    )
