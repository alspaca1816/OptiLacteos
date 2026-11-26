# Fase 3 — Validación matemática

**Proyecto:** OptiLácteos
**Versión del documento:** 1.0
**Fecha:** 26 de noviembre de 2026
**Estado:** Fase 3 completada; suite de pruebas y validación formal ejecutadas en verde

---

## 1. Objetivo de la fase

Implementar el modelo de programación lineal de forma **independiente de la API y de la interfaz**, resolver el escenario base, reproducir la solución de referencia del enunciado sin valores codificados, demostrar formalmente su optimalidad, probar variaciones de parámetros y casos de borde (inviable, no acotado, fallo del solver) y dejar evidencias verificables de todo ello.

## 2. Qué se implementó

Paquete puro `backend/app/optimization/` (sin FastAPI, sin base de datos, ejecutable y probable de forma aislada):

| Módulo | Responsabilidad |
|---|---|
| `domain.py` | Tipos inmutables: `Producto`, `Recurso`, `ParametrosModelo`, `ResultadoOptimizacion`, estados (`EstadoSolver`, `EstadoEjecucion`), huella de parámetros (`fingerprint_parametros`). |
| `validation.py` | Reglas de negocio de los parámetros (barrera matemática; acumula todos los errores). |
| `builder.py` | Formulación del modelo en PuLP: variables continuas, objetivo, restricciones de recursos y demandas (explícitas para obtener duales). |
| `solver.py` | Resolución con CBC, mapeo de estados PuLP → taxonomía del proyecto, empaquetado de resultados, captura de fallos técnicos como `ERROR_SOLVER`. |
| `analyzer.py` | Clasificación de restricciones (LHS, holgura, activa, dual), utilización de recursos, **verificación independiente** e **interpretación empresarial** en español. |
| `enumeracion.py` | Enumeración exhaustiva de vértices (Gauss en Python puro): certificado de optimalidad independiente del solver. |
| `escenarios.py` | Escenario base del enunciado: fuente única de los datos (usada por pruebas y por la futura siembra de BD). |

API pública reducida: `resolver(ParametrosModelo) -> ResultadoOptimizacion`, más utilidades de análisis y verificación (ver `docs/fase2_diseno.md` §5).

## 3. Metodología de validación

Cuatro mecanismos independientes entre sí:

1. **Contraste con constantes del enunciado**: la solución del solver se compara con (600, 300, 10, $1.140.000) escritos como constantes en las pruebas, nunca inyectados al solver.
2. **Verificación independiente** (`analyzer.verificar`): recalcula Z y todas las restricciones desde los parámetros originales, sin usar valores del solver, y cruza los resultados. Detecta cualquier inconsistencia entre datos, formulación y solución.
3. **Certificado de optimalidad**: dualidad fuerte (Σ dual·b = Z), holgura complementaria y factibilidad dual por columnas, comparados contra el análisis dual hecho a mano (y = 600, 300, 1200).
4. **Enumeración exhaustiva de vértices**: los 84 sistemas C(9,3) se resuelven con eliminación gaussiana propia; el mejor vértice factible debe coincidir con la solución del solver.

## 4. Evidencia: suite de pruebas automatizada

Comando: `cd backend && python -m pytest -v` — **67 pruebas superadas en 0,39 s** (registro completo en `docs/evidencias/pytest_completo.txt`).

| Archivo | Pruebas | Qué cubre |
|---|---|---|
| `test_validacion_parametros.py` | 14 | Reglas de negocio: negativos, mínimos > máximos, duplicados, referencias inválidas, no finitos, acumulación de errores. |
| `test_escenario_base.py` | 18 | Solución de referencia, evaluación manual de cada restricción, holguras, activas, duales, costos reducidos, utilización, interpretación, fingerprint, serialización JSON. |
| `test_optimalidad.py` | 10 | Dualidad fuerte, certificado dual teórico, holgura complementaria, enumeración de vértices, sensibilidad lineal (leche y demanda de yogur). |
| `test_variaciones.py` | 11 | 7 escenarios con un parámetro cambiado y solución predicha analíticamente + verificación de integridad en cada variación. |
| `test_casos_borde.py` | 7 | Inviable, no acotado, márgenes cero, recurso cero, fallo simulado del solver (monkeypatch, declarado como simulación), validación antes de resolver. |
| `test_verificacion_interna.py` | 8 | Manipulación de cantidades y de Z: el verificador detecta exceso de demanda, de recurso, negatividad e inconsistencias. |

## 5. Evidencia: validación formal del escenario base

Comando: `python scripts/validar_escenario_base.py` (sale con código 1 si algo falla; en esta ejecución, **código 0**). Registro completo en `docs/evidencias/validacion_escenario_base.txt`. Extracto:

```
Estado del solver : OPTIMO   |   Ejecución: COMPLETADA   |   Duración: 4.37 ms

Solución encontrada por el optimizador:
  x_leche_pasteurizada =      600 L
  x_yogur              =      300 L
  x_queso              =       10 kg
Z (margen total)  = $1.140.000,00 COP/día

[OK] x de 'leche_pasteurizada': solver 600 vs enunciado 600
[OK] x de 'yogur': solver 300 vs enunciado 300
[OK] x de 'queso': solver 10 vs enunciado 10
[OK] Z: solver $1.140.000,00 vs enunciado $1.140.000,00

Tabla reportada por el optimizador:
  Restricción                        LHS       RHS   Holgura  Activa     Dual
  Leche cruda                   1.000,00   1.000,0      0,00     SÍ    $600,00
  Mano de obra                     26,50      40,0     13,50     no      $0,00
  Maquinaria                       17,00      30,0     13,00     no      $0,00
  Demanda máxima de Leche pasteurizada  600,00    600,0    0,00     SÍ    $300,00
  Demanda máxima de Yogur             300,00    300,0    0,00     SÍ  $1.200,00
  Demanda máxima de Queso              10,00     50,0   40,00     no      $0,00

[OK] Dualidad fuerte: Σ y·b = Z ($1.140.000,00)
[OK] Holgura complementaria satisfecha
[OK] Enumeración exhaustiva: 84 sistemas, 10 vértices factibles,
     mejor vértice (600, 300, 10), Z = $1.140.000,00, óptimo único,
     coincide con el solver
[OK] Sensibilidad lineal: Δ leche ∈ {1, 10, 100} L → Z += $600·Δ exacto
[OK] La verificación independiente es correcta en todos los frentes

RESULTADO: TODAS LAS VERIFICACIONES PASARON.
```

## 6. Lectura económica de los resultados

| Indicador | Valor | Interpretación |
|---|---|---|
| Plan óptimo | 600 L leche + 300 L yogur + 10 kg queso | Se satura la demanda de los dos productos con mejor margen por litro de leche cruda y el sobrante (100 L) va a queso. |
| Margen máximo | $1.140.000/día | Función objetivo verificada manualmente: 540.000 + 540.000 + 60.000. |
| Recurso crítico | Leche cruda (100% usada) | Comprar/gestionar más leche es la única vía de crecer con la demanda actual. |
| Dual leche cruda | $600/L | Cada litro adicional de cruda aporta $600 (hasta +400 L/día; luego el queso choca con su tope de 50 kg). |
| Dual demanda yogur | $1.200/L | Ampliar mercado de yogur es lo más rentable: desplaza queso ($1.800 − $600). |
| Dual demanda leche | $300/L | Ampliar mercado de leche pasteurizada aporta $900 − $600. |
| Mano de obra / maquinaria | Holguras de 13,5 h y 13 h, duales $0 | No son cuellos de botella: no se justifica invertir en más turnos ni maquinaria con los parámetros actuales. |

**Nota técnica (degeneración):** con leche cruda en 1.400 L el vértice óptimo se vuelve degenerado (cuatro restricciones activas en tres variables) y los duales dejan de ser únicos; con 1.500 L la leche sobra (holgura 100 L, dual $0). El sistema lo maneja correctamente (pruebas `test_leche_cruda_1400…` y `test_leche_cruda_1500…`); la interfaz presentará los duales como referenciales, no como garantía lineal.

## 7. Variaciones de parámetros verificadas (la solución no está codificada)

| Variación | Solución obtenida | Z obtenida | Predicción analítica |
|---|---|---|---|
| Leche cruda 1.000 → 1.100 L | (600, 300, 20) | $1.200.000 | +100 L × $600 |
| Leche cruda 1.000 → 1.400 L | (600, 300, 50) | $1.380.000 | +400 L × $600, queso en su tope |
| Leche cruda 1.000 → 1.500 L | (600, 300, 50), holgura 100 L | $1.380.000 | el queso no puede absorber más leche |
| Demanda yogur 300 → 200 L | (600, 200, 20) | $1.020.000 | 200×$1.800 + 20×$6.000 + 600×$900 |
| Margen queso $6.000 → $9.500/kg | (200, 300, 50) | $1.195.000 | 950 $/L de cruda > 900: cambia la mezcla |
| Margen queso $6.000 → $7.000/kg | (600, 300, 10) | $1.150.000 | 700 < 900: no cambia la mezcla |
| Mano de obra 40 → 26 h | (600, 300, 8) | $1.128.000 | la mano de obra pasa a ser limitante |

## 8. Casos de borde verificados

| Caso | Resultado esperado | Resultado obtenido |
|---|---|---|
| Demandas mínimas incompatibles (600+300+300 > 1.000 L) | `INViable`, ejecución `COMPLETADA`, sin cantidades | OK (prueba `test_escenario_inviable_por_demandas_minimas`) |
| `demanda_min > demanda_max` | Rechazado en validación (nunca llega al solver) | OK (`test_demanda_minima_mayor_que_maxima_no_llega_al_solver`) |
| Producto sin tope y sin consumo de recursos | `NO_ACOTADO` con indicación del producto implicado | OK (`test_modelo_no_acotado`) |
| Márgenes todos en cero | `OPTIMO` con Z = 0 | OK (`test_margenes_cero_da_optimo_trivial`) |
| Disponibilidad de leche = 0 | `OPTIMO` con producción nula | OK (`test_recurso_cero_bloquea_la_produccion`) |
| Fallo técnico del solver (simulado con monkeypatch) | `ERROR_SOLVER` + `FALLIDA` + mensaje, sin datos simulados | OK (`test_fallo_tecnico_del_solver_se_reporta_como_error`) |

## 9. Verificación de integridad (enunciado §8D)

El verificador interno se probó **contra manipulación deliberada** (`test_verificacion_interna.py`): detecta producción por encima de la demanda, consumo por encima de la disponibilidad, cantidades negativas, Z declarada distinta de la recalculada y lados izquierdos falsificados. La huella de parámetros es estable ante reordenamientos y cambios cosméticos de nombres, y cambia ante cualquier variación matemática: es la base del indicador de vigencia de la Fase 4 (RF-13).

## 10. Conclusiones y criterios para avanzar a la Fase 4

**Conclusiones:**
1. El modelo del enunciado es dimensionalmente consistente y **no requirió ninguna corrección**.
2. El optimizador reproduce la solución de referencia **sin valores codificados**, y su optimalidad queda certificada por tres vías independientes entre sí.
3. La taxonomía de estados distingue conclusión matemática (solver), proceso técnico (ejecución) y vigencia (fingerprint), cumpliendo el requisito de no confundirlas.
4. La suite (67 pruebas) cubre matemáticas, validaciones, casos de borde e integridad; toda evidencia proviene de ejecuciones reales.

**Pendiente de decisión del evaluador antes de la Fase 4** (ninguna bloquea el diseño):
1. Confirmar variables continuas (§8 de la Fase 1) y las extensiones opcionales `demanda_min` / `demanda_max = null` (por defecto desactivadas; el modelo base no cambia).
2. Definir el entorno de despliegue de MySQL (local, Docker o SQLite de desarrollo) para la Fase 4.
3. Confirmar el alcance de reportes (vista imprimible del navegador frente a PDF generado en el servidor).
4. Confirmar que no se requiere autenticación de usuarios en el alcance académico (riesgo R-06 documentado).
