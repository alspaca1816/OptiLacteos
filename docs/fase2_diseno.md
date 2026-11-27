# Fase 2 — Diseño

**Proyecto:** OptiLácteos
**Versión del documento:** 1.0
**Fecha:** 26 de noviembre de 2026
**Estado:** Fase 2 completada; la interfaz y la API se materializan en la Fase 4

---

## 1. Objetivo de la fase

Definir la arquitectura del sistema, las responsabilidades de cada módulo, la estructura de directorios, el modelo de datos, los contratos de la API REST, la taxonomía de estados y errores, el diseño de la interfaz y la estrategia de pruebas, de modo que la Fase 3 (núcleo matemático) y la Fase 4 (aplicación completa) se construyan sobre decisiones explícitas y trazables.

## 2. Arquitectura general

Se adopta un **monolito modular** en tres capas con un núcleo matemático aislado. La decisión responde al criterio de proporcionalidad: el alcance es académico-administrativo, con un único proceso de negocio (optimizar planificación diaria) y tres usuarios tipo; una arquitectura de microservicios agregaría costo operativo sin beneficio verificable.

```
┌────────────────────────────────────────────────────────────────┐
│ PRESENTACIÓN — HTML + CSS + Bootstrap 5 + JS + Chart.js        │
│ (Dashboard · Parámetros · Optimización · Historial · Reportes) │
└───────────────▲────────────────────────────────────────────────┘
                │ JSON sobre HTTP (fetch)
┌───────────────┴────────────────────────────────────────────────┐
│ API — FastAPI (routers, esquemas Pydantic, manejo de errores)  │
├────────────────────────────────────────────────────────────────┤
│ SERVICIOS — lógica de negocio (escenarios, ejecuciones,        │
│             comparación, reportes, vigencia por fingerprint)   │
├──────────────────────┬─────────────────────────────────────────┤
│ NÚCLEO DE            │ PERSISTENCIA — SQLAlchemy + Alembic     │
│ OPTIMIZACIÓN (puro)  │ (MySQL 8 producción / SQLite pruebas)   │
│ PuLP + CBC           │                                         │
│ sin FastAPI ni BD    │                                         │
└──────────────────────┴─────────────────────────────────────────┘
```

Diagrama completo: `docs/img/arquitectura.png`.

**Regla estructural clave:** el paquete `app.optimization` no importa FastAPI, SQLAlchemy ni ningún componente de interfaz. Se ejecuta y prueba de forma independiente (Fase 3), y la API lo consume como una biblioteca. Esto garantiza que la matemática sea verificable al margen de la aplicación (requisito del enunciado).

## 3. Responsabilidades por módulo

| Módulo | Responsabilidad | No debe hacer |
|---|---|---|
| `frontend/` | Presentación, validación de formulario (experiencia), gráficas, estados de carga | Cálculos de optimización; validar como única barrera |
| `app.api` | Exponer endpoints REST, validar contratos con Pydantic, traducir errores a respuestas HTTP | Lógica de negocio o matemática |
| `app.services` | Orquestar casos de uso: CRUD de escenarios, ejecución+persistencia de optimizaciones, comparación, reportes, cálculo de vigencia | Formular modelos matemáticos |
| `app.optimization` | Validar parámetros, formular el modelo PL, resolver con CBC, clasificar restricciones, verificar independientemente, interpretar | Acceder a BD, HTTP o interfaz |
| `app.persistence` | ORM, repositorios, transacciones, migraciones | Reglas de negocio |
| `app.config` | Configuración por variables de entorno (pydantic-settings) | Contener credenciales en el código |

## 4. Estructura de directorios

```
optilacteos/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                  # fábrica de la aplicación FastAPI (Fase 4)
│   │   ├── config.py                # ajustes desde variables de entorno (Fase 4)
│   │   ├── api/                     # routers y esquemas (Fase 4)
│   │   │   ├── routers/
│   │   │   │   ├── escenarios.py
│   │   │   │   ├── optimizaciones.py
│   │   │   │   └── salud.py
│   │   │   ├── schemas/             # modelos Pydantic de entrada/salida
│   │   │   └── errors.py            # manejadores de excepciones centralizados
│   │   ├── services/                # lógica de negocio (Fase 4)
│   │   │   ├── escenarios.py
│   │   │   ├── ejecuciones.py
│   │   │   ├── comparacion.py
│   │   │   └── reportes.py
│   │   ├── persistence/             # ORM y repositorios (Fase 4)
│   │   │   ├── database.py
│   │   │   ├── models.py
│   │   │   └── repositories/
│   │   └── optimization/            # NÚCLEO MATEMÁTICO — Fase 3 (implementado)
│   │       ├── __init__.py          # API pública del paquete
│   │       ├── exceptions.py        # ParametrosInvalidos, ErrorSolver
│   │       ├── domain.py            # Producto, Recurso, ParametrosModelo, resultados
│   │       ├── validation.py        # validación de parámetros (barrera matemática)
│   │       ├── builder.py           # formulación del modelo PL en PuLP
│   │       ├── solver.py            # resolución con CBC y mapeo de estados
│   │       ├── analyzer.py          # holguras, activas, duales, verificación, interpretación
│   │       ├── enumeracion.py       # verificación exhaustiva de optimalidad (vértices)
│   │       └── escenarios.py        # escenario base (datos simulados del enunciado)
│   ├── alembic/                     # migraciones (Fase 4)
│   ├── tests/                       # suite de pruebas (Fase 3: matemáticas; Fase 4: API/BD)
│   │   ├── test_validacion_parametros.py
│   │   ├── test_escenario_base.py
│   │   ├── test_optimalidad.py
│   │   ├── test_variaciones.py
│   │   ├── test_casos_borde.py
│   │   ├── test_verificacion_interna.py
│   │   └── (Fase 4: test_api_*.py, test_persistencia.py, test_integracion.py)
│   ├── pytest.ini
│   ├── requirements.txt
│   └── .env.example                 # (Fase 4, cuando exista configuración sensible)
├── frontend/                        # (Fase 4)
│   ├── index.html                   # dashboard
│   ├── parametros.html
│   ├── optimizacion.html
│   ├── historial.html
│   ├── css/estilos.css
│   ├── js/ (api.js, ui.js, graficas.js, validacion.js, estado.js)
│   └── vendor/ (Bootstrap 5 y Chart.js locales, para demos sin internet)
├── scripts/
│   ├── verificar_instalacion.py     # verificación del entorno PuLP+CBC
│   └── validar_escenario_base.py    # evidencias de la Fase 3
├── docs/
│   ├── fase1_analisis.md
│   ├── fase2_diseno.md              # este documento
│   ├── fase3_validacion.md
│   └── img/ (arquitectura.png, modelo_datos.png, ...)
├── .gitignore
└── README.md
```

## 5. Núcleo de optimización (contrato interno)

El paquete `app.optimization` expone un único punto de entrada de alto nivel:

```python
from app.optimization import ParametrosModelo, resolver

resultado = resolver(parametros)          # -> ResultadoOptimizacion
```

**Entrada — `ParametrosModelo`** (inmutable):

```python
ParametrosModelo(
    productos=(Producto(codigo, nombre, unidad, margen, demanda_max, demanda_min=0), ...),
    recursos=(Recurso(codigo, nombre, unidad, disponibilidad), ...),
    consumos={(producto, recurso): cantidad_por_unidad, ...},
)
```

**Salida — `ResultadoOptimizacion`** (inmutable, serializable con `to_dict()`):

| Campo | Tipo | Contenido |
|---|---|---|
| `estado_solver` | enum | `OPTIMO` \| `INViable` \| `NO_ACOTADO` \| `SIN_SOLUCION` \| `ERROR_SOLVER` |
| `estado_ejecucion` | enum | `COMPLETADA` \| `FALLIDA` |
| `z` | float \| None | margen de contribución óptimo (COP/día) |
| `cantidades` | dict | código de producto → cantidad óptima |
| `valores_reducidos` | dict | código de producto → costo reducido |
| `restricciones` | tupla | por restricción: LHS, RHS, holgura, activa, precio dual |
| `verificacion` | objeto | verificación independiente: Z recalculado, consistencia, factibilidad, brecha de dualidad |
| `interpretacion` | str | texto empresarial en español listo para la interfaz |
| `duracion_ms` | float | duración total de la resolución |
| `fingerprint` | str | huella SHA-256 de los parámetros que originaron el resultado |

Comportamiento ante fallos: parámetros inválidos → excepción `ParametrosInvalidos` (la API la traduce a HTTP 422; no se crea ejecución); falla del solver → resultado con `ERROR_SOLVER`/`FALLIDA` y mensaje técnico (la API la persiste como ejecución fallida, para trazabilidad).

## 6. Modelo de datos

Diagrama entidad-relación: `docs/img/modelo_datos.png`.

### 6.1 Tablas

**escenarios** — conjuntos de parámetros con nombre (el "escenario productivo").

| Columna | Tipo | Restricciones |
|---|---|---|
| id | INT AI | PK |
| nombre | VARCHAR(80) | NOT NULL |
| descripcion | TEXT | NULL |
| es_base | BOOLEAN | DEFAULT FALSE (escenario inicial de la empresa) |
| creado_en / actualizado_en | DATETIME | NOT NULL |

**productos** — catálogo por escenario (los parámetros son parte del escenario).

| Columna | Tipo | Restricciones |
|---|---|---|
| id | INT AI | PK |
| escenario_id | INT | FK → escenarios, ON DELETE CASCADE |
| codigo | VARCHAR(32) | NOT NULL; UNIQUE(escenario_id, codigo) |
| nombre | VARCHAR(80) | NOT NULL |
| unidad | VARCHAR(8) | NOT NULL (L, kg) |
| margen | DECIMAL(14,2) | NOT NULL, CHECK ≥ 0 (COP por unidad) |
| demanda_max | DECIMAL(14,3) | NULL = sin tope comercial |
| demanda_min | DECIMAL(14,3) | NOT NULL DEFAULT 0; CHECK demanda_min ≤ demanda_max |

**recursos** — factores productivos por escenario.

| Columna | Tipo | Restricciones |
|---|---|---|
| id | INT AI | PK |
| escenario_id | INT | FK → escenarios, ON DELETE CASCADE |
| codigo | VARCHAR(32) | NOT NULL; UNIQUE(escenario_id, codigo) |
| nombre | VARCHAR(80) | NOT NULL |
| unidad | VARCHAR(8) | NOT NULL (L, h) |
| disponibilidad | DECIMAL(14,3) | NOT NULL, CHECK ≥ 0 |

**consumos** — coeficientes técnicos (matriz producto × recurso).

| Columna | Tipo | Restricciones |
|---|---|---|
| id | INT AI | PK |
| producto_id | INT | FK → productos, ON DELETE CASCADE |
| recurso_id | INT | FK → recursos, ON DELETE CASCADE |
| cantidad | DECIMAL(14,6) | NOT NULL, CHECK ≥ 0; UNIQUE(producto_id, recurso_id) |

**ejecuciones** — historial inmutable de optimizaciones (solo INSERT; sin UPDATE ni DELETE desde la API).

| Columna | Tipo | Restricciones |
|---|---|---|
| id | INT AI | PK |
| escenario_id | INT | FK → escenarios, ON DELETE RESTRICT |
| fecha | DATETIME | NOT NULL |
| duracion_ms | INT | NOT NULL |
| estado_solver | VARCHAR(16) | NOT NULL (taxonomía §8) |
| estado_ejecucion | VARCHAR(12) | NOT NULL |
| margen_total | DECIMAL(16,2) | NULL si no hay solución |
| cantidades | JSON | {codigo: valor} |
| detalle | JSON | restricciones, duales, costos reducidos, verificación, interpretación |
| snapshot | JSON | copia exacta de los parámetros usados |
| fingerprint | CHAR(64) | SHA-256 canónico del snapshot |
| mensaje | TEXT | NULL; mensaje técnico si FALLIDA |

Índices: `ejecuciones(escenario_id)`, `ejecuciones(fecha)`, `ejecuciones(fingerprint)`.

### 6.2 Estrategia de vigencia (snapshot + fingerprint)

1. Al ejecutar una optimización, el servicio serializa los parámetros exactos en `snapshot` y calcula `fingerprint = SHA-256(json_canónico)`.
2. La huella es **insensible al orden** de productos/recursos (listas ordenadas por código) y estable ante re-ejecuciones idénticas.
3. La interfaz compara la huella de la última ejecución con la huella de los parámetros actuales: si difieren, la solución se marca **"No vigente — los parámetros cambiaron después de esta ejecución"** (RF-13). Los resultados históricos nunca se modifican (integridad del historial).
4. Cambiar un parámetro y devolverlo a su valor original restaura la huella (la huella representa el *estado* de los parámetros, no su historial de ediciones); la vigencia vuelve a "vigente" porque los parámetros actuales coinciden con los usados. Este comportamiento se documenta y prueba.

### 6.3 Política de tipos numéricos

- La BD almacena dinero como `DECIMAL` (sin coma flotante) y cantidades con hasta 6 decimales.
- El núcleo matemático trabaja con `float` (estándar en solvers) y devuelve valores completos, sin redondear.
- El redondeo y el formato monetario es-CO ($1.140.000) ocurren **solo en presentación**.
- Comparaciones de igualdad matemática usan tolerancia relativa 1e-6.

## 7. Contratos de la API REST

Prefijo común: `/api`. Formato JSON (UTF-8). Autenticación: sin auth en el alcance académico (riesgo R-06 documentado); lista para añadir API key.

### 7.1 Endpoints

| Método | Ruta | Descripción | Éxito |
|---|---|---|---|
| GET | `/api/salud` | Estado de API, BD y solver | 200 |
| GET | `/api/escenarios` | Lista de escenarios | 200 |
| POST | `/api/escenarios` | Crear escenario | 201 |
| GET | `/api/escenarios/{id}` | Escenario con parámetros completos | 200 |
| PUT | `/api/escenarios/{id}` | Actualizar metadatos | 200 |
| DELETE | `/api/escenarios/{id}` | Eliminar (409 si tiene ejecuciones) | 204 |
| POST | `/api/escenarios/{id}/duplicar` | Clonar con sus parámetros | 201 |
| GET | `/api/escenarios/{id}/parametros` | Productos, recursos y consumos | 200 |
| PUT | `/api/escenarios/{id}/parametros` | Reemplazo **atómico** del conjunto de parámetros | 200 |
| POST | `/api/escenarios/{id}/optimizaciones` | Ejecutar la optimización | 201 |
| GET | `/api/escenarios/{id}/optimizaciones` | Historial del escenario | 200 |
| GET | `/api/optimizaciones` | Historial global (filtros por escenario/estado/fecha) | 200 |
| GET | `/api/optimizaciones/{id}` | Detalle completo con snapshot | 200 |
| GET | `/api/optimizaciones/{id}/reporte` | Datos estructurados del reporte | 200 |
| POST | `/api/optimizaciones/comparar` | Comparación de 2–3 ejecuciones | 200 |

### 7.2 Semántica de estados HTTP

| Código | Uso |
|---|---|
| 200 / 201 / 204 | Éxito estándar |
| 400 | Cuerpo JSON malformado |
| 404 | Recurso inexistente |
| 409 | Conflicto (p. ej., eliminar escenario con historial) |
| 422 | Parámetros inválidos (detalle por campo, generado por Pydantic + validación de negocio) |
| 500 | Error no controlado (nunca se ocultan: se registran y se responden con identificador) |

Cuerpo de error uniforme:

```json
{ "error": { "codigo": "PARAMETROS_INVALIDOS", "mensaje": "…", "detalles": ["margen de 'queso': debe ser ≥ 0"] } }
```

### 7.3 Ejemplo de respuesta de optimización (real, producida por el núcleo de la Fase 3)

`POST /api/escenarios/1/optimizaciones` devuelve el resultado del núcleo envuelto en el registro de ejecución. La estructura exacta del bloque matemático, con valores reales del escenario base, se documenta con la salida del script de validación en `docs/fase3_validacion.md` (§2 y §4): estado `OPTIMO`, cantidades `{leche_pasteurizada: 600,0; yogur: 300,0; queso: 10,0}`, margen `1.140.000,00`, tres restricciones activas, duales `leche_cruda=600`, verificación independiente consistente.

## 8. Taxonomía de estados y errores

Se separan tres conceptos que el enunciado exige no confundir:

| Concepto | Valores | Significado |
|---|---|---|
| **Estado del solver** (resultado matemático) | `OPTIMO`, `INViable`, `NO_ACOTADO`, `SIN_SOLUCION`, `ERROR_SOLVER` | Qué concluyó el algoritmo sobre el modelo |
| **Estado de ejecución** (proceso técnico) | `COMPLETADA`, `FALLIDA` | Si el proceso de resolución terminó correctamente |
| **Vigencia** (comparación de huellas) | `VIGENTE`, `NO_VIGENTE` | Si los parámetros actuales coinciden con los que originaron el resultado |

Notas: (1) un escenario inviable es una **conclusión matemática legítima**: la ejecución queda `COMPLETADA` con estado `INViable` y sin cantidades — no es un error de servidor. (2) No existe el estado "factible no óptimo" porque CBC sobre PL continua siempre termina en óptimo/inviable/no acotado; cualquier solución devuelta se confirma como factible mediante la verificación independiente. (3) La factibilidad la certifica el verificador interno, la optimalidad el solver; la interfaz muestra ambas por separado.

Manejo de errores del solver: `PulpSolverError` u otras excepciones se capturan en el núcleo y se devuelven como `ERROR_SOLVER` + mensaje; la API las persiste como ejecución `FALLIDA` (nunca se sustituyen por datos simulados ni se ocultan).

## 9. Diseño de la interfaz

### 9.1 Páginas

| Página | Contenido |
|---|---|
| `index.html` — Dashboard | Tarjetas: margen óptimo reciente, estado de vigencia, utilización de leche cruda, última ejecución. Gráficas: doughnut de utilización de recursos, barras de producción óptima. Alerta si los parámetros cambiaron tras la última ejecución. |
| `parametros.html` | Pestañas Productos / Recursos / Consumos. Edición en tablas con validación inmediata (rangos, unidades, duplicados). Guardado atómico del conjunto completo. |
| `optimizacion.html` | Resumen del escenario, botón **Ejecutar optimización** (deshabilitado durante la ejecución + indicador), panel de resultados: tabla de producción óptima, margen, tabla de restricciones (activa/holgura/dual), gráfica de utilización, texto de interpretación. |
| `historial.html` | Tabla de ejecuciones (fecha, escenario, estados, margen, vigencia), detalle expandido con snapshot, selector de comparación (2–3 ejecuciones) y vista lado a lado. |
| Reporte | Vista imprimible por ejecución (solución, análisis, interpretación, parámetros usados) generada desde `GET /api/optimizaciones/{id}/reporte` con CSS de impresión. |

### 9.2 Flujos de usuario (mapa del guion de pruebas de uso)

1. **Configurar:** dashboard → parámetros → editar recursos/productos/consumos → guardar (validación frontend + 422 del backend si aplica).
2. **Ejecutar:** optimización → Ejecutar → estados de carga → resultados.
3. **Interpretar:** lectura de cantidades, margen, restricciones activas, holguras, interpretación textual.
4. **Comparar:** duplicar escenario → modificar parámetros → ejecutar → comparar ejecuciones.
5. **Consultar historial:** listar → abrir detalle (con snapshot).
6. **Reporte:** abrir reporte de una ejecución → imprimir/guardar PDF.
7. **Vigencia:** cambiar un parámetro → el dashboard y el detalle marcan la solución anterior como no vigente.

### 9.3 Convenciones de experiencia de usuario

- Toda cifra monetaria con formato es-CO ($1.140.000) y unidades explícitas (L, kg, h).
- Los estados de carga bloquean el botón que los originó (prevención de ejecuciones duplicadas accidentales).
- Mensajes de error técnicos se traducen a lenguaje administrativo; el detalle queda en el historial de la ejecución.
- Restricciones activas resaltadas; holguras y duales con tooltips explicativos ("un litro adicional de leche cruda aumenta el margen en $600, dentro del rango de validez").
- Responsivo (Bootstrap 5) y navegable por teclado; contraste AA.

## 10. Estrategia de seguridad básica

- Validación de entrada en dos capas: Pydantic (contrato HTTP) + validación de negocio del núcleo (barrera matemática, la misma que usa la suite de pruebas).
- Acceso a datos exclusivamente por SQLAlchemy (consultas parametrizadas; sin SQL concatenado).
- Credenciales de BD y configuración sensible por variables de entorno (`.env` fuera de git, `.env.example` sin secretos reales — se incorpora en la Fase 4, cuando exista la conexión a BD).
- CORS restringido al origen del frontend; el servidor no expone trazas internas al cliente (se registran en log del servidor con identificador correlacionable).

## 11. Estrategia de pruebas

| Eje (enunciado §8) | Pruebas | Estado |
|---|---|---|
| A. Matemáticas | Reproducción de la referencia; verificación manual de Z y restricciones; no negatividad; activas y holguras; escenarios con recursos insuficientes (inviable); no acotado; variaciones de parámetros; ausencia de valores codificados (verificador independiente). | **Implementadas y ejecutadas en Fase 3** (`backend/tests/`) |
| B. Software | Unitarias de validación y lógica; de contrato de API (TestClient + esquemas); de persistencia (transacciones, snapshot, FK); de regresión (suite pytest en cada cambio); de manejo de excepciones. | Núcleo: Fase 3. API/BD: Fase 4. |
| C. Uso | Guion de administrador de 7 pasos (§9.2) con checklist de navegación, claridad de formularios y comprensión de resultados. | Fase 5. |
| D. Integridad | Verificador interno contra manipulación; fingerprint estable/cambiante; parámetros frontend→backend→solver idénticos (prueba de extremo a extremo con TestClient); snapshot inmutable; atomicidad de actualizaciones. | Núcleo: Fase 3. Extremo a extremo: Fase 4–5. |

Criterio transversal: ninguna prueba se declara exitosa sin ejecutarse; toda evidencia se registra con su comando y salida real (`docs/fase3_validacion.md`).

## 12. Decisiones técnicas y justificación

| ID | Decisión | Justificación | Alternativa descartada |
|---|---|---|---|
| D-01 | SQLAlchemy 2 + Alembic sobre MySQL 8 (prod) y SQLite (dev/tests) | Mismo código de persistencia; pruebas sin servicio externo; migraciones versionadas. | SQL directo (pierde portabilidad y seguridad de tipos). |
| D-02 | Snapshot JSON + fingerprint SHA-256 por ejecución | Resuelve vigencia vs. historial con un mecanismo simple y auditable. | Tabla de versiones de parámetros (mayor complejidad sin beneficio en este alcance). |
| D-03 | PuLP fijado a `>=2.9,<3` | Incluye el binario CBC (PuLP ≥ 4 lo retiró y exige CBC del sistema). | PuLP 4.x + CBC externo (frágil en entornos académicos). |
| D-04 | Frontend estático (HTML/CSS/JS + Bootstrap 5 local) sin framework | Requisito del stack; simplicidad y reproducibilidad (vendor local para demos sin internet). | SPA con build (complejidad innecesaria). |
| D-05 | `PUT` atómico del conjunto de parámetros | Evita estados intermedios incoherentes (parámetros parcialmente actualizados). | CRUD por fila (requeriría transacciones largas y validaciones cruzadas complejas). |
| D-06 | Historial de ejecuciones inmutable (solo INSERT) | Integridad del historial (requisito §6). | Edición/borrado de ejecuciones. |
| D-07 | Verificador independiente dentro del núcleo | Detecta inconsistencias entre lo que el solver reporta y lo que la aritmética dicta; alimenta la prueba de integridad §8D sin duplicar código de interfaz. | Confiar ciegamente en la salida del solver. |
| D-08 | Enumeración de vértices como utilidad académica de verificación | Demuestra optimalidad por método independiente (solo modelos pequeños, n ≤ 4 variables). | — |

## 13. Plan de implementación de la Fase 4 (aprobación pendiente)

1. `persistence` (modelos + migración inicial + semilla del escenario base).
2. `services.escenarios` + API de escenarios y parámetros (con pruebas de contrato).
3. Integración `services.ejecuciones` con el núcleo (snapshot, fingerprint, persistencia; pruebas de integración).
4. `services.comparacion` y `services.reportes` + sus endpoints.
5. Frontend: páginas y módulos JS según §9 (validaciones espejo, gráficas, estados de carga).
6. Verificación integral (Fase 5): suite completa, guion de uso, correcciones y regresión.

Cada hito queda verificable de forma independiente antes de continuar, en línea con la metodología del proyecto.
