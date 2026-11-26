"""Validación formal del escenario base de OptiLácteos (evidencia de Fase 3).

Ejecuta el núcleo de optimización con los parámetros del enunciado y
produce un informe de verificación que compara la salida del solver con:

1. La solución de referencia del enunciado (constantes: 600, 300, 10, $1.140.000).
2. La evaluación MANUAL de cada restricción en ese punto.
3. El certificado de optimalidad: dualidad fuerte, holgura complementaria
   y enumeración exhaustiva de vértices.
4. El análisis de sensibilidad mediante perturbaciones.

Sale con código 1 si cualquier verificación falla (usable como compuerta
de aceptación). Uso:

    python scripts/validar_escenario_base.py
"""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.optimization import (  # noqa: E402
    EstadoSolver,
    TipoRestriccion,
    escenario_base,
    fingerprint_parametros,
    resolver,
    utilizacion_recursos,
    verificar_optimalidad_exhaustiva,
)
from app.optimization.analyzer import formato_cantidad, formato_cop  # noqa: E402
from utilidades_de_validacion import (  # noqa: E402
    SEPARADOR,
    encabezado,
    linea_estado,
)

#: Constantes del ENUNCIADO (no salen del solver).
X_REFERENCIA = {"leche_pasteurizada": 600.0, "yogur": 300.0, "queso": 10.0}
Z_REFERENCIA = 1_140_000.0
HOLGURAS_MANUALES = {
    ("RECURSO", "leche_cruda"): 0.0,
    ("RECURSO", "mano_obra"): 13.5,
    ("RECURSO", "maquinaria"): 13.0,
    ("DEMANDA_MAX", "leche_pasteurizada"): 0.0,
    ("DEMANDA_MAX", "yogur"): 0.0,
    ("DEMANDA_MAX", "queso"): 40.0,
}
DUALES_TEORICOS = {
    ("RECURSO", "leche_cruda"): 600.0,
    ("RECURSO", "mano_obra"): 0.0,
    ("RECURSO", "maquinaria"): 0.0,
    ("DEMANDA_MAX", "leche_pasteurizada"): 300.0,
    ("DEMANDA_MAX", "yogur"): 1200.0,
    ("DEMANDA_MAX", "queso"): 0.0,
}

fallas: list[str] = []


def comprobar(condicion: bool, descripcion: str) -> None:
    print(linea_estado(condicion, descripcion))
    if not condicion:
        fallas.append(descripcion)


def main() -> int:
    parametros = escenario_base()
    resultado = resolver(parametros)

    ahora = datetime.now(ZoneInfo("America/Bogota"))
    print(SEPARADOR)
    print("OPTILÁCTEOS — VALIDACIÓN FORMAL DEL ESCENARIO BASE (FASE 3)")
    print(f"Fecha de ejecución: {ahora.strftime('%d/%m/%Y %H:%M:%S')} (hora de Colombia)")
    print(SEPARADOR)

    # ------------------------------------------------------------------ 1
    encabezado("1. PARÁMETROS DEL ESCENARIO (datos simulados del enunciado)")
    print("Productos:")
    for p in parametros.productos:
        tope = f"{formato_cantidad(p.demanda_max)} {p.unidad}/día" if p.demanda_max else "sin tope"
        print(
            f"  - {p.nombre:<20s} ({p.codigo}): margen {formato_cop(p.margen)}/{p.unidad}, "
            f"demanda máx. {tope}"
        )
    print("Recursos:")
    for r in parametros.recursos:
        print(
            f"  - {r.nombre:<20s} ({r.codigo}): {formato_cantidad(r.disponibilidad)} "
            f"{r.unidad}/día disponibles"
        )
    print("Matriz de consumos (unidades de recurso por unidad de producto):")
    codigos_productos = [p.codigo for p in parametros.productos]
    codigos_recursos = [r.codigo for r in parametros.recursos]
    ancho = max(len(c) for c in codigos_productos)
    print(f"  {'':{ancho}s}  " + "  ".join(f"{c:>12s}" for c in codigos_recursos))
    for cp in codigos_productos:
        fila = [f"{parametros.consumos.get((cp, cr), 0.0):>12.2f}" for cr in codigos_recursos]
        print(f"  {cp:{ancho}s}  " + "  ".join(fila))
    print(f"Huella de parámetros (fingerprint): {resultado.fingerprint[:16]}…")

    # ------------------------------------------------------------------ 2
    encabezado("2. RESULTADO DEL SOLVER (PuLP + CBC)")
    print(
        f"Estado del solver : {resultado.estado_solver.value}   |   "
        f"Ejecución: {resultado.estado_ejecucion.value}   |   "
        f"Duración: {resultado.duracion_ms:.2f} ms"
    )
    comprobar(resultado.estado_solver is EstadoSolver.OPTIMO, "El solver reporta estado ÓPTIMO")

    print("\nSolución encontrada por el optimizador:")
    for codigo, valor in resultado.cantidades.items():
        producto = next(p for p in parametros.productos if p.codigo == codigo)
        print(f"  x_{codigo:<18s} = {formato_cantidad(valor):>8s} {producto.unidad}")
    print(f"Z (margen total)  = {formato_cop(resultado.z)} COP/día")

    # ------------------------------------------------------------------ 3
    encabezado("3. CONTRASTE CON LA SOLUCIÓN DE REFERENCIA DEL ENUNCIADO")
    for codigo, esperado in X_REFERENCIA.items():
        obtenido = resultado.cantidades[codigo]
        comprobar(
            abs(obtenido - esperado) <= 1e-6,
            f"x de '{codigo}': solver {formato_cantidad(obtenido)} vs enunciado "
            f"{formato_cantidad(esperado)}",
        )
    comprobar(
        abs(resultado.z - Z_REFERENCIA) <= 1e-6,
        f"Z: solver {formato_cop(resultado.z)} vs enunciado {formato_cop(Z_REFERENCIA)}",
    )

    # ------------------------------------------------------------------ 4
    encabezado("4. VERIFICACIÓN MANUAL DE RESTRICCIONES (evaluadas a mano)")
    print("Evaluación de cada restricción en (600, 300, 10), calculada a mano:")
    manuales = [
        ("R1 Leche cruda", "600 + 300 + 10×10", 1000.0, 1000.0),
        ("R2 Mano de obra", "0,02×600 + 0,04×300 + 0,25×10", 26.5, 40.0),
        ("R3 Maquinaria", "0,01×600 + 0,03×300 + 0,20×10", 17.0, 30.0),
        ("R4 Dem. máx. leche", "600", 600.0, 600.0),
        ("R5 Dem. máx. yogur", "300", 300.0, 300.0),
        ("R6 Dem. máx. queso", "10", 10.0, 50.0),
    ]
    for nombre, expresion, lhs_manual, rhs in manuales:
        cumple = lhs_manual <= rhs
        print(f"  {nombre:<18s} {expresion:<32s} = {lhs_manual:>7,.1f} ≤ {rhs:>7,.1f} "
              f"{'cumple' if cumple else 'NO CUMPLE'}")
    z_manual = 900 * 600 + 1800 * 300 + 6000 * 10
    print(f"  Z manual          900×600 + 1800×300 + 6000×10 = {z_manual:,.0f}")
    comprobar(z_manual == Z_REFERENCIA, "La Z manual del enunciado coincide con la aritmética")

    print("\nTabla completa reportada por el optimizador:")
    print(f"  {'Restricción':<26s} {'LHS':>10s} {'RHS':>10s} {'Holgura':>9s} "
          f"{'Activa':>7s} {'Dual':>9s}")
    for r in resultado.restricciones:
        dual = formato_cop(r.precio_dual) if r.precio_dual is not None else "—"
        print(
            f"  {r.nombre:<26s} {r.valor_izquierdo:>10,.2f} {r.lado_derecho:>10,.1f} "
            f"{r.holgura:>9,.2f} {'SÍ' if r.activa else 'no':>7s} {dual:>9s}"
        )

    print("\nHolguras del solver vs holguras calculadas a mano:")
    for (tipo, codigo), esperada in HOLGURAS_MANUALES.items():
        info = next(
            r for r in resultado.restricciones
            if r.tipo.value == tipo and r.codigo == codigo
        )
        comprobar(
            abs(info.holgura - esperada) <= 1e-6,
            f"Holgura de {codigo}: solver {info.holgura:g} vs manual {esperada:g}",
        )

    # ------------------------------------------------------------------ 5
    encabezado("5. VERIFICACIÓN INDEPENDIENTE (recalculada fuera del solver)")
    v = resultado.verificacion
    print(f"Z del solver                 : {formato_cop(v.z_solver)}")
    print(f"Z recalculada desde x y márgenes: {formato_cop(v.z_recalculado)}")
    print(f"Diferencia                   : {v.diferencia_z:.2e}")
    print(f"Todas las restricciones satisfechas : {v.todas_satisfechas}")
    print(f"No negatividad                     : {v.no_negatividad_ok}")
    print(f"Consistencia Z                     : {v.consistente_z}")
    print(f"Consistencia de restricciones       : {v.consistencia_restricciones}")
    comprobar(v.correcta, "La verificación independiente es correcta en todos los frentes")

    # ------------------------------------------------------------------ 6
    encabezado("6. CERTIFICADO DE OPTIMALIDAD")
    suma_dual = sum(r.precio_dual * r.lado_derecho for r in resultado.restricciones)
    print(f"Dualidad fuerte : Σ (dual × lado derecho) = {formato_cop(suma_dual)} "
          f"vs Z = {formato_cop(resultado.z)}")
    comprobar(abs(suma_dual - resultado.z) <= 1e-6, "Dualidad fuerte: Σ y·b = Z")

    print("Holgura complementaria (holgura > 0 implica dual = 0 y viceversa):")
    complementaria = all(
        (r.holgura <= 1e-6 or abs(r.precio_dual) <= 1e-6)
        and (abs(r.precio_dual) <= 1e-6 or r.holgura <= 1e-6)
        for r in resultado.restricciones
    )
    print(f"  verificada sobre las 6 restricciones: {'SÍ' if complementaria else 'NO'}")
    comprobar(complementaria, "Holgura complementaria satisfecha")

    print("Precios duales vs certificado teórico del análisis dual:")
    for (tipo, codigo), teorico in DUALES_TEORICOS.items():
        info = next(
            r for r in resultado.restricciones
            if r.tipo.value == tipo and r.codigo == codigo
        )
        comprobar(
            abs(info.precio_dual - teorico) <= 1e-6,
            f"Dual de {codigo}: solver {info.precio_dual:g} vs teórico {teorico:g}",
        )

    informe = verificar_optimalidad_exhaustiva(parametros, resultado.z)
    e = informe.enumeracion
    print("Enumeración exhaustiva de vértices (independiente del solver):")
    print(f"  Sistemas evaluados        : {e.sistemas_evaluados} (C(9,3))")
    print(f"  Sistemas singulares       : {e.sistemas_singulares}")
    print(f"  Vértices factibles únicos : {len(e.vertices)}")
    print(f"  Mejor vértice             : ({', '.join(formato_cantidad(x) for x in e.mejor_punto)})")
    print(f"  Z del mejor vértice       : {formato_cop(e.mejor_z)}")
    print(f"  Óptimo único              : {'SÍ' if e.optimo_unico else 'NO'}")
    print(f"  ¿Coincide con el solver?  : {'SÍ' if informe.coincide else 'NO'}")
    comprobar(informe.coincide is True, "La enumeración exhaustiva reproduce el Z del solver")
    comprobar(e.optimo_unico is True, "El óptimo es único (un solo vértice alcanza el máximo)")

    # ------------------------------------------------------------------ 7
    encabezado("7. SENSIBILIDAD (perturbaciones dentro del rango de validez)")
    print("Se aumenta la disponibilidad de leche cruda y se re-optimiza:")
    print(f"  {'Δ leche (L)':>12s} {'Z esperado':>16s} {'Z obtenido':>16s} {'¿$600/L?':>9s}")
    from dataclasses import replace as _reemplazar

    for incremento in (1.0, 10.0, 100.0):
        recursos = tuple(
            _reemplazar(r, disponibilidad=r.disponibilidad + incremento)
            if r.codigo == "leche_cruda"
            else r
            for r in parametros.recursos
        )
        variante = resolver(_reemplazar(parametros, recursos=recursos))
        esperado = Z_REFERENCIA + 600.0 * incremento
        print(
            f"  {formato_cantidad(incremento):>12s} {formato_cop(esperado):>16s} "
            f"{formato_cop(variante.z):>16s} {'SÍ' if abs(variante.z - esperado) <= 1e-6 else 'NO':>9s}"
        )
        comprobar(
            abs(variante.z - esperado) <= 1e-6,
            f"Sensibilidad lineal con Δ={formato_cantidad(incremento)} L de leche cruda",
        )

    # ------------------------------------------------------------------ 8
    encabezado("8. UTILIZACIÓN DE RECURSOS")
    for u in utilizacion_recursos(parametros, resultado.restricciones):
        barra = "█" * int(round(u.porcentaje / 5))
        print(
            f"  {u.nombre:<12s} {formato_cantidad(u.usado):>8s} / "
            f"{formato_cantidad(u.disponible):>8s} {u.unidad}  "
            f"{u.porcentaje:6.2f}%  {barra}"
        )

    # ------------------------------------------------------------------ 9
    encabezado("9. INTERPRETACIÓN EMPRESARIAL (generada por el núcleo)")
    print(resultado.interpretacion)

    # ------------------------------------------------------------------ 10
    print()
    print(SEPARADOR)
    if fallas:
        print(f"RESULTADO: {len(fallas)} VERIFICACIÓN(ONES) FALLIDA(S):")
        for f in fallas:
            print(f"  - {f}")
        return 1
    print("RESULTADO: TODAS LAS VERIFICACIONES PASARON.")
    print("El optimizador reproduce la solución de referencia del enunciado")
    print("(x1=600 L, x2=300 L, x3=10 kg, Z=$1.140.000) sin valores codificados.")
    print(SEPARADOR)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
