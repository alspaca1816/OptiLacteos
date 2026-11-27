"""Verificación del entorno de ejecución del núcleo de optimización.

Comprueba que Python, PuLP y el solver CBC están correctamente instalados y
que el solver entrega precios duales y costos reducidos (necesarios para el
análisis de sensibilidad). Ejecuta, además, el escenario base de OptiLácteos
como prueba rápida de humo.

Uso:
    python scripts/verificar_instalacion.py
"""

from __future__ import annotations

import sys
import time

import pulp


def verificar_entorno() -> None:
    print("=" * 64)
    print("VERIFICACIÓN DEL ENTORNO DE OPTIMIZACIÓN")
    print("=" * 64)
    print(f"Python          : {sys.version.split()[0]}")
    print(f"PuLP            : {pulp.__version__}")

    # PuLP >= 4 renombró PULP_CBC_CMD como COIN_CMD; se admite ambas versiones.
    clase_cbc = getattr(pulp, "PULP_CBC_CMD", None) or pulp.COIN_CMD
    cbc_disponible = clase_cbc(msg=False).available()
    print(f"CBC disponible  : {'SÍ' if cbc_disponible else 'NO'}")
    if not cbc_disponible:
        raise SystemExit("ERROR: CBC no está disponible; revise la instalación de PuLP.")

    # --- Prueba 1: LP diminuta con solución y duales conocidos ---------------
    # max 3x + 5y   s.t. x <= 4; 2y <= 12; x, y >= 0
    # Óptimo: (4, 6), Z = 36. Duales: c1 = 3, c2 = 2.5
    prob = pulp.LpProblem("humo", pulp.LpMaximize)
    x = pulp.LpVariable("x", lowBound=0)
    y = pulp.LpVariable("y", lowBound=0)
    prob += 3 * x + 5 * y
    c1 = pulp.LpConstraint(x, pulp.LpConstraintLE, rhs=4, name="c1")
    c2 = pulp.LpConstraint(2 * y, pulp.LpConstraintLE, rhs=12, name="c2")
    prob += c1
    prob += c2
    prob.solve(clase_cbc(msg=False))

    assert pulp.LpStatus[prob.status] == "Optimal", "El solver no resolvió la LP de humo."
    print(f"LP de humo      : Z = {pulp.value(prob.objective)} (esperado 42)")
    print(f"  duales .pi    : c1 = {c1.pi}, c2 = {c2.pi} (esperado 3 y 2.5)")
    print(f"  costos red. .dj: x = {x.dj}, y = {y.dj} (esperado 0 y 0)")
    if c1.pi is None or c2.pi is None:
        raise SystemExit("ERROR: CBC no entregó precios duales; revise la versión de PuLP.")

    # --- Prueba 2: escenario base de OptiLácteos ------------------------------
    prob2 = pulp.LpProblem("optilacteos", pulp.LpMaximize)
    x1 = pulp.LpVariable("x1_leche", lowBound=0, upBound=600)
    x2 = pulp.LpVariable("x2_yogur", lowBound=0, upBound=300)
    x3 = pulp.LpVariable("x3_queso", lowBound=0, upBound=50)
    prob2 += 900 * x1 + 1800 * x2 + 6000 * x3
    r1 = pulp.LpConstraint(x1 + x2 + 10 * x3, pulp.LpConstraintLE, rhs=1000, name="leche_cruda")
    r2 = pulp.LpConstraint(0.02 * x1 + 0.04 * x2 + 0.25 * x3, pulp.LpConstraintLE, rhs=40, name="mano_obra")
    r3 = pulp.LpConstraint(0.01 * x1 + 0.03 * x2 + 0.20 * x3, pulp.LpConstraintLE, rhs=30, name="maquinaria")
    for rest in (r1, r2, r3):
        prob2 += rest

    inicio = time.perf_counter()
    prob2.solve(clase_cbc(msg=False))
    duracion_ms = (time.perf_counter() - inicio) * 1000

    print("-" * 64)
    print("ESCENARIO BASE (prueba de humo)")
    print(f"  Estado        : {pulp.LpStatus[prob2.status]}")
    print(f"  x1, x2, x3    : {x1.value()}, {x2.value()}, {x3.value()}")
    print(f"  Z             : {pulp.value(prob2.objective)}")
    print(f"  Duales        : leche={r1.pi}, mano_obra={r2.pi}, maquinaria={r3.pi}")
    print(f"  Duración      : {duracion_ms:.2f} ms")
    print("=" * 64)
    print("ENTORNO CORRECTO: PuLP + CBC operativos, duales disponibles.")


if __name__ == "__main__":
    verificar_entorno()
