# Fase 1 — Análisis y especificación

**Proyecto:** OptiLácteos — Sistema web de optimización de la planificación productiva mediante programación lineal
**Versión del documento:** 1.0
**Fecha:** 26 de noviembre de 2026
**Estado:** Fase 1 completada; pendiente de revisión para avanzar a Fase 4 (las Fases 2 y 3 fueron aprobadas junto con esta)

---

## 1. Objetivo de la fase

Comprender el problema empresarial y el modelo matemático que lo representa, verificar la coherencia dimensional y la factibilidad de la solución de referencia, documentar los supuestos del modelo, decidir el tipo de variables (continuas o enteras) y establecer los requisitos funcionales, no funcionales y los criterios de aceptación verificables que regirán las fases posteriores de diseño, implementación y verificación.

## 2. Comprensión del problema

Una empresa agroindustrial ficticia de Montería (Córdoba, Colombia) procesa leche cruda y comercializa tres productos:

| Producto | Variable | Unidad de medida |
|---|---|---|
| Leche pasteurizada | x1 | litros (L) |
| Yogur | x2 | litros (L) |
| Queso | x3 | kilogramos (kg) |

Cada día la empresa debe decidir **cuánto producir de cada producto** para maximizar el **margen de contribución diario** (ingresos menos costos variables), respetando:

1. La disponibilidad diaria de leche cruda (materia prima).
2. La disponibilidad diaria de mano de obra (horas).
3. La capacidad diaria de maquinaria (horas máquina).
4. La demanda comercial máxima diaria de cada producto.

Los datos son **simulados con fines académicos**; no corresponden a ninguna empresa real. Los valores fueron definidos para ser operativa y dimensionalmente coherentes.

El resultado del modelo es una **recomendación de planificación diaria**: cantidades a producir, margen esperado, recursos que limitan la decisión (restricciones activas) y recursos disponibles no utilizados (holguras).

## 3. Modelo matemático de referencia

### 3.1 Variables de decisión

- x1 = litros de leche pasteurizada producidos diariamente.
- x2 = litros de yogur producidos diariamente.
- x3 = kilogramos de queso producidos diariamente.

### 3.2 Función objetivo (maximización del margen de contribución diario)

```
Maximizar   Z = 900·x1 + 1800·x2 + 6000·x3      [COP/día]
```

Los coeficientes son márgenes de contribución por unidad de producto (precio de venta menos costos variables unitarios), expresados en pesos colombianos (COP).

### 3.3 Restricciones

| Código | Descripción | Expresión | Unidad del lado derecho |
|---|---|---|---|
| R1 | Disponibilidad de leche cruda | x1 + x2 + 10·x3 ≤ 1000 | litros/día |
| R2 | Disponibilidad de mano de obra | 0,02·x1 + 0,04·x2 + 0,25·x3 ≤ 40 | horas/día |
| R3 | Capacidad de maquinaria | 0,01·x1 + 0,03·x2 + 0,20·x3 ≤ 30 | horas/día |
| R4 | Demanda máxima de leche pasteurizada | x1 ≤ 600 | litros/día |
| R5 | Demanda máxima de yogur | x2 ≤ 300 | litros/día |
| R6 | Demanda máxima de queso | x3 ≤ 50 | kg/día |
| — | No negatividad | x1, x2, x3 ≥ 0 | — |

### 3.4 Solución de referencia para validación

x1 = 600 L; x2 = 300 L; x3 = 10 kg; **Z = $1.140.000 COP diarios**.

Esta solución es un **resultado esperado que debe reproducir el optimizador**, no un valor a imponer manualmente. La Fase 3 la utiliza como caso de prueba de aceptación del motor de optimización.

## 4. Verificación dimensional del modelo

Se verificó la unidad de cada coeficiente y la consistencia dimensional de cada restricción. **No se detectaron inconsistencias; el modelo se conserva exactamente como fue especificado y no se alteró ningún parámetro.**

### 4.1 Función objetivo

| Término | Coeficiente | Unidad del coeficiente | Variable | Unidad | Aporte |
|---|---|---|---|---|---|
| 900·x1 | 900 | COP/L | x1 | L | COP |
| 1800·x2 | 1800 | COP/L | x2 | L | COP |
| 6000·x3 | 6000 | COP/kg | x3 | kg | COP |

Todos los términos aportan COP, por lo que Z se expresa en **COP por día**. Coherente.

### 4.2 Restricción R1 — Leche cruda [L/día]

| Producto | Coeficiente | Unidad del coeficiente | Interpretación operativa |
|---|---|---|---|
| Leche pasteurizada | 1 | L cruda / L pasteurizada | 1 L de cruda por cada L pasteurizada (sin pérdidas de proceso) |
| Yogur | 1 | L cruda / L yogur | base láctea del yogur (cultivos e insumos menores se suponen incluidos en el margen) |
| Queso | 10 | L cruda / kg queso | rendimiento supuesto de 10 L de leche por kg de queso |

Lado derecho: 1000 L/día de leche cruda disponible. **Coherente**: todos los términos y el lado derecho están en litros.

### 4.3 Restricción R2 — Mano de obra [h/día]

| Producto | Coeficiente | Equivalente en minutos | Interpretación |
|---|---|---|---|
| Leche pasteurizada | 0,02 h/L | 1,2 min/L | tiempo de operación por litro |
| Yogur | 0,04 h/L | 2,4 min/L | incluye inoculación e incubación controlada |
| Queso | 0,25 h/kg | 15 min/kg | cuajado, desuerado, moldeado y prensado |

Lado derecho: 40 h/día. **Supuesto documentado:** equivale, por ejemplo, a 5 operarios × 8 h. **Coherente**: horas contra horas.

### 4.4 Restricción R3 — Maquinaria [h/día]

| Producto | Coeficiente | Equivalente en minutos | Interpretación |
|---|---|---|---|
| Leche pasteurizada | 0,01 h/L | 0,6 min/L | pasteurización y envasado |
| Yogur | 0,03 h/L | 1,8 min/L | fermentación y envasado asistido |
| Queso | 0,20 h/kg | 12 min/kg | cuajadora, moldeo y prensa |

Lado derecho: 30 h/día de capacidad efectiva de la línea (incluye paros por limpieza CIP). **Coherente**: horas contra horas.

### 4.5 Restricciones de demanda R4–R6

Cada tope se expresa en la unidad natural de su producto (L, L, kg). **Coherentes**.

## 5. Validación manual de la solución de referencia

Evaluación de cada restricción en el punto (x1, x2, x3) = (600, 300, 10):

| Restricción | Evaluación | Lado derecho | ¿Cumple? | Holgura (recurso no usado) | ¿Activa? |
|---|---|---|---|---|---|
| R1 Leche cruda | 600 + 300 + 10·10 = **1.000** | 1.000 | Sí | 0 L | **Sí** |
| R2 Mano de obra | 0,02·600 + 0,04·300 + 0,25·10 = 12 + 12 + 2,5 = **26,5** | 40 | Sí | 13,5 h | No |
| R3 Maquinaria | 0,01·600 + 0,03·300 + 0,20·10 = 6 + 9 + 2 = **17** | 30 | Sí | 13 h | No |
| R4 Dem. máx. leche | **600** | 600 | Sí | 0 L | **Sí** |
| R5 Dem. máx. yogur | **300** | 300 | Sí | 0 L | **Sí** |
| R6 Dem. máx. queso | **10** | 50 | Sí | 40 kg | No |
| No negatividad | 600, 300, 10 ≥ 0 | — | Sí | — | — |

Función objetivo:

```
Z = 900·600 + 1800·300 + 6000·10
  = 540.000 + 540.000 + 60.000
  = 1.140.000 COP/día
```

**Conclusión:** la solución de referencia es **factible** (satisface todas las restricciones) y entrega el margen esperado. Queda pendiente la demostración formal de optimalidad, que se realiza en la Fase 3 mediante certificado de dualidad, condiciones de holgura complementaria y enumeración exhaustiva de vértices (ver `docs/fase3_validacion.md`).

## 6. Argumento de optimalidad (informal)

Ordenando los productos por margen de contribución **por litro de leche cruda consumida** (el recurso que resulta escaso):

| Producto | Margen unitario | Leche cruda por unidad | Margen por litro de cruda |
|---|---|---|---|
| Yogur | $1.800/L | 1 L | **$1.800** |
| Leche pasteurizada | $900/L | 1 L | $900 |
| Queso | $6.000/kg | 10 L | $600 |

La estrategia óptima consiste en: saturar primero la demanda de yogur (300 L, consume 300 L de cruda), luego la de leche pasteurizada (600 L, consume 600 L) y destinar la leche restante (100 L) a queso (10 kg). La mano de obra (13,5 h libres) y la maquinaria (13 h libres) no limitan la decisión. Este argumento se formaliza y verifica computacionalmente en la Fase 3.

## 7. Supuestos del modelo

| ID | Supuesto | Justificación / implicación |
|---|---|---|
| A1 | Los parámetros son deterministas y constantes dentro del día. | Escenario académico de planificación diaria; no se modela incertidumbre. |
| A2 | Linealidad: rendimientos constantes a escala, sin costos de preparación ni economías de escala. | Permite programación lineal (requisito del proyecto). |
| A3 | Los coeficientes técnicos (consumos por unidad) no dependen del volumen. | Consecuencia de A2. |
| A4 | Los márgenes de contribución unitarios son constantes (no hay descuentos por volumen). | Simplificación comercial estándar en PL. |
| A5 | Los productos son perecederos y no se modela inventario entre días: lo producido se vende el mismo día. | Justifica trabajar con un solo período. |
| A6 | Las demandas máximas son límites superiores diarios de absorción comercial. | No hay demandas mínimas en el modelo base; la app soportará mínimos opcionales (extensión, ver §9). |
| A7 | La leche cruda disponible es de calidad homogénea. | Evita segmentar la materia prima. |
| A8 | R2 = 40 h/día representa la dotación diaria de mano de obra (p. ej., 5 operarios × 8 h). | Dato simulado; su interpretación no altera la matemática. |
| A9 | R3 = 30 h/día representa la capacidad efectiva de la línea, descontando limpieza y alistamiento. | Dato simulado. |
| A10 | Las holguras de mano de obra y maquinaria no tienen costo ni uso alternativo remunerado. | Si hubiera costo de mano de obra fijo por hora, el modelo debería ampliarse (fuera de alcance). |
| A11 | No hay pérdidas de proceso: 1 L de cruda rinde 1 L de pasteurizada o de base de yogur. | Supuesto implícito en los coeficientes unitarios de R1. |
| A12 | Todos los datos son simulados con fines académicos y no representan a empresa real alguna. | Requisito del enunciado. |

## 8. Decisión sobre el tipo de variables: continuas

**Decisión: las tres variables se modelan como continuas (x ≥ 0, sin integralidad).**

Justificación:

1. Las unidades de medida (litros y kilogramos) son **divisibles por naturaleza**; no se trata de unidades indivisibles como máquinas o personas.
2. Los volúmenes diarios en juego (cientos de litros) hacen que la parte fraccionaria de una solución sea operativamente insignificante: una solución de, por ejemplo, 8,3 kg de queso se puede redondear en la ejecución fabril sin afectar materialmente el margen. El redondeo **hacia abajo** de las cantidades conserva la factibilidad (consume menos recursos) y su costo queda acotado por el margen unitario del producto redondeado.
3. Mantener el modelo en PL (en lugar de PL entera) conserva: tiempos de resolución de milisegundos, disponibilidad de **precios duales y costos reducidos** (el análisis de sensibilidad requiere solución continua; los solvers de PL entera solo entregan cotas), y la correspondencia directa con la formulación académica de referencia.

Consecuencias sobre el tipo de optimización: el problema queda en la clase de **programación lineal continua**, resuelta por el método simplex/dual-simplex de CBC con garantía de optimalidad y dualidad fuerte. Si en el futuro aparecieran restricciones de empaque por lotes discretos (p. ej., cajas de 6 unidades), bastaría cambiar la categoría de la variable a entera en PuLP (`cat=LpInteger`); el stack previsto soporta ambos casos sin cambios arquitectónicos, a costa de perder los duales y de tiempos mayores (branch & bound). **No se introduce integralidad innecesaria.**

## 9. Requisitos funcionales

| ID | Requisito | Descripción |
|---|---|---|
| RF-01 | Gestión de escenarios | Crear, consultar, modificar, duplicar y eliminar escenarios productivos (conjunto completo de parámetros). |
| RF-02 | Administración de productos | Registrar código, nombre, unidad de medida, margen de contribución y demanda máxima (y mínima opcional) por producto. |
| RF-03 | Administración de recursos | Registrar código, nombre, unidad y disponibilidad diaria de cada recurso. |
| RF-04 | Administración de consumos | Registrar el coeficiente técnico de consumo de cada recurso por unidad de cada producto (matriz producto × recurso). |
| RF-05 | Validación de parámetros | Validar tipos, rangos, unidades y coherencia (no negatividad, mínimos ≤ máximos, códigos únicos) en frontend y backend; el backend es la barrera definitiva. |
| RF-06 | Ejecución de la optimización | Formular el modelo, resolverlo con PuLP+CBC y registrar la ejecución (estado del solver, estado de ejecución, duración, parámetros usados). |
| RF-07 | Visualización de la solución | Cantidades óptimas por producto, margen total y texto de interpretación empresarial. |
| RF-08 | Análisis de restricciones | Identificar restricciones activas, holguras y precios duales de cada restricción. |
| RF-09 | Utilización de recursos | Porcentaje de uso de cada recurso frente a su disponibilidad, con gráfica. |
| RF-10 | Comparación de escenarios | Comparar lado a lado dos o más ejecuciones (cantidades, margen, utilización, restricciones activas). |
| RF-11 | Historial de optimizaciones | Consultar ejecuciones pasadas con su detalle completo, incluida la fotografía (snapshot) de los parámetros que las originaron. |
| RF-12 | Reportes | Generar un reporte interpretable por ejecución (vista imprimible) con solución, análisis e interpretación. |
| RF-13 | Indicador de vigencia | Marcar como "no vigente" toda solución cuyos parámetros difieran de la configuración actual del escenario (huella de parámetros). |
| RF-14 | Panel de indicadores | Dashboard con margen óptimo reciente, estado de vigencia y utilización de recursos. |

## 10. Requisitos no funcionales

| ID | Requisito | Criterio verificable |
|---|---|---|
| RNF-01 | Correctitud matemática verificable | Cada solución se acompaña de una verificación independiente (Z y restricciones recalculadas fuera del solver); la suite de pruebas reproduce la solución de referencia. |
| RNF-02 | Rendimiento | Resolución del modelo académico en menos de 2 s (medido: ~3 ms en la Fase 3). |
| RNF-03 | Integridad y consistencia | Actualizaciones atómicas de parámetros; historial inmutable; toda ejecución guarda su snapshot y su huella (fingerprint). |
| RNF-04 | Mantenibilidad | Separación presentación/API/servicios/optimización/persistencia; el núcleo matemático se ejecuta y prueba sin API ni interfaz. |
| RNF-05 | Seguridad básica | Validación de entradas en el servidor; acceso a datos vía ORM (sin SQL concatenado); credenciales en variables de entorno; CORS restringido al origen del frontend. |
| RNF-06 | Usabilidad | Interfaz responsiva (Bootstrap 5), validación inmediata de formularios, estados de carga, mensajes de error comprensibles, prevención de envíos duplicados. |
| RNF-07 | Portabilidad | MySQL 8 en producción y SQLite en desarrollo/pruebas, mediante la misma capa SQLAlchemy; Python ≥ 3.10. |
| RNF-08 | Trazabilidad | Historial de ejecuciones con fecha, duración, estado y parámetros exactos; la interfaz nunca presenta una solución anterior como vigente. |

## 11. Criterios de aceptación y trazabilidad de pruebas

| Requisito | Criterio de aceptación verificable | Prueba prevista |
|---|---|---|
| Modelo matemático | Con los parámetros base, el optimizador retorna x1=600, x2=300, x3=10, Z=1.140.000 sin valores codificados. | `tests/test_escenario_base.py` (Fase 3, ejecutada) |
| Optimalidad | Certificado de dualidad fuerte (Σ duales·b = Z), holgura complementaria y enumeración de vértices coinciden con el solver. | `tests/test_optimalidad.py` (Fase 3, ejecutada) |
| Holguras y activas | R1, R4, R5 activas; holguras 13,5 h (R2), 13 h (R3), 40 kg (R6). | `tests/test_escenario_base.py` |
| Sensibilidad | Al aumentar la leche cruda en Δ ∈ {1, 10, 100} L, Z aumenta exactamente 600·Δ. | `tests/test_optimalidad.py` |
| Variaciones de parámetros | Al cambiar disponibilidad, demanda o márgenes, la solución cambia según lo predicho analíticamente (7 escenarios). | `tests/test_variaciones.py` |
| Inviable | Un escenario con demandas mínimas incompatibles retorna estado INVIBLE, sin solución ni error de servidor. | `tests/test_casos_borde.py` |
| No acotado | Un producto sin tope de demanda y sin consumo de recursos retorna estado NO_ACOTADO. | `tests/test_casos_borde.py` |
| Errores del solver | Una falla del solver se reporta como ERROR_SOLVER con estado de ejecución FALLIDA, sin datos simulados. | `tests/test_casos_borde.py` (fallo simulado mediante monkeypatch, declarado como tal) |
| Validación de parámetros | Valores negativos, mínimos > máximos, códigos duplicados y referencias inválidas se rechazan con mensajes por campo. | `tests/test_validacion_parametros.py` |
| Integridad | La verificación interna detecta cantidades alteradas (prueba de manipulación); el fingerprint cambia al cambiar un parámetro. | `tests/test_verificacion_interna.py` |
| RF-06…RF-14 | Flujos API/UI descritos en la Fase 2, verificados en Fases 4 y 5. | Pruebas de contrato y de integración (Fase 4); guion de uso (Fase 5) |

## 12. Riesgos y limitaciones

| ID | Riesgo | Impacto | Mitigación |
|---|---|---|---|
| R-01 | CBC no disponible en el entorno de despliegue (PuLP ≥ 4 no incluye el binario). | El solver no ejecuta. | Fijar `pulp>=2.9,<3` (incluye CBC) en `requirements.txt`; endpoint de salud que verifica el solver al iniciar. |
| R-02 | Óptimos alternativos o vértices degenerados hacen que los duales no sean únicos. | Interpretación de sensibilidad puede confundir. | Documentar que los duales son referenciales; mostrarlos con su restricción asociada y advertir en vértices degenerados. |
| R-03 | Cambios de parámetros tras una ejecución generan confusión "solución vigente vs. histórica". | Decisiones con datos desactualizados. | Snapshot + huella (fingerprint) por ejecución; indicador de vigencia en la interfaz (RF-13). |
| R-04 | Precisión decimal (binarios de coma flotante vs. dinero). | Diferencias de centavos. | Base de datos con DECIMAL; comparaciones con tolerancia relativa 1e-6; formato monetario solo en presentación. |
| R-05 | MySQL no disponible en el entorno académico de pruebas. | Imposible ejecutar localmente. | SQLAlchemy + Alembic con SQLite para desarrollo/pruebas y MySQL para producción, misma capa de código. |
| R-06 | Ausencia de autenticación de usuarios. | Cualquiera con acceso a la red puede modificar parámetros. | Fuera de alcance académico (herramienta administrativa interna); se documenta cómo añadir API key en el futuro. |

## 13. Fuera de alcance

- Optimización multiperíodo (planeación semanal/mensual con inventarios).
- Demanda o precios estocásticos (programación estocástica).
- Programación no lineal o entera mixta (salvo la extensión opcional de integralidad ya discutida).
- Costos fijos de preparación, rutas de producción o localización de plantas.
- Autenticación de usuarios, multiempresa y permisos por rol.
- Integración con sistemas contables o ERP reales.

---

**Entregable de la fase:** este documento.
**Decisión requerida del evaluador antes de la Fase 4:** ninguna bloqueante para las Fases 2–3 (ya aprobadas). Las decisiones de despliegue (MySQL local, Docker o SQLite de desarrollo) se recogen al cierre de la Fase 3.
