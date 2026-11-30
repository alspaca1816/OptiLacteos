# OptiLácteos

Sistema web de optimización de la planificación productiva diaria de una empresa
agroindustrial láctea (ficticia, Montería - Córdoba, Colombia) mediante
**programación lineal**. Determina cuántos litros de leche pasteurizada, litros
de yogur y kilogramos de queso producir cada día para maximizar el margen de
contribución, respetando leche cruda, mano de obra, maquinaria y demanda.

> Datos simulados con fines académicos. La solución de referencia del
> enunciado (600 L, 300 L, 10 kg, Z = $1.140.000 COP) es **reproducida por el
> optimizador**, nunca impuesta manualmente.

## Estado del proyecto

| Fase | Alcance | Estado |
|---|---|---|
| 1. Análisis y especificación | Modelo validado dimensionalmente, supuestos, requisitos, criterios de aceptación | Completada — `docs/fase1_analisis.md` |
| 2. Diseño | Arquitectura, modelo de datos, contratos de API, interfaz, estrategia de pruebas | Completada — `docs/fase2_diseno.md` |
| 3. Validación matemática | Núcleo de optimización PuLP+CBC, 67 pruebas, certificados de optimalidad | Completada — `docs/fase3_validacion.md` |
| 4. Implementación de la aplicación | **MVP funcional**: API FastAPI + interfaz Bootstrap 5 + 27 pruebas de integración (94 en total). Sin persistencia: el diseño la incorpora en la Fase 5 sin cambios de arquitectura | **MVP entregado** |
| 5. Verificación integral | Persistencia MySQL/SQLAlchemy, historial, comparaciones, reportes | Pendiente |
| 6. Documentación y entrega | Manuales, despliegue, demostración | Pendiente |

### Qué incluye el MVP y qué queda pendiente

Incluye: optimización bajo demanda (`POST /api/optimizar`), escenario base
(`GET /api/escenario-base`), salud (`GET /api/salud`), verificación
independiente, certificado de optimalidad por enumeración de vértices,
análisis de restricciones (activas/holguras/duales), utilización de recursos,
interpretación empresarial, manejo de errores con cuerpo uniforme y frontend
responsivo concebido como un informe técnico de planta (hoja de planificación),
con Bootstrap 5 **local** y tipografías locales (funciona sin internet).

Pendiente (diseñado, no implementado): persistencia MySQL + migraciones,
historial de ejecuciones, comparación de escenarios, reportes imprimibles,
dashboard con Chart.js, vigencia automática entre sesiones.

## Estructura

```
optilacteos/
├── backend/
│   ├── app/
│   │   ├── optimization/     # Núcleo matemático puro (Fase 3): dominio,
│   │   │                     # validación, formulación PuLP, solver CBC,
│   │   │                     # análisis, verificación, enumeración de vértices
│   │   ├── api/              # Capa HTTP (MVP): routers, esquemas, errores
│   │   ├── services/         # Orquestación API <-> núcleo
│   │   ├── config.py         # Ajustes por variables de entorno
│   │   └── main.py           # Fábrica de la aplicación FastAPI
│   ├── tests/                # Suite pytest (94 pruebas: 67 núcleo + 27 API)
│   ├── pytest.ini
│   └── requirements.txt
├── docs/                     # Documentación por fases + evidencias
├── scripts/                  # Verificación de entorno y validación formal
└── frontend/                 # Interfaz (MVP): index.html + css/js + vendor
│                             # (Bootstrap 5 + Source Serif 4, Inter e IBM Plex
│                             #  Mono locales; sin CDN)
```

## Requisitos

- Python ≥ 3.10
- PuLP 2.9.x (incluye el solver CBC como binario; PuLP ≥ 4 no lo incluye)
- FastAPI + Uvicorn (en `backend/requirements.txt`)

## Instalación

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Verificar el entorno (Python, PuLP, CBC y duales):

```bash
python ../scripts/verificar_instalacion.py
```

## Ejecutar la aplicación (MVP)

```bash
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

Abrir <http://127.0.0.1:8000> en el navegador. La página precarga el
escenario base; pulse **Ejecutar optimización** para obtener el plan, los
certificados y la interpretación empresarial. Documentación interactiva de
la API en <http://127.0.0.1:8000/docs>.

Demostración sugerida (5 minutos):

1. Salud: `curl http://127.0.0.1:8000/api/salud` → solver disponible.
2. Cargar el escenario base (automático) y ejecutar → ÓPTIMO,
   Z = $1.140.000, restricciones activas y duales.
3. Cambiar la disponibilidad de leche cruda a 300 L y añadir un compromiso
   de queso de 40 kg → INVIABLE con explicación.
4. Dejar un producto con margen positivo sin demanda máxima ni consumos →
   NO ACOTADO con explicación.
5. Poner un margen negativo → 422 con todos los errores listados.

## Ejecutar la suite de pruebas (94 pruebas)

```bash
cd backend
python -m pytest -v
```

Validación formal del escenario base (evidencia de la Fase 3; sale con
código 1 si cualquier verificación falla):

```bash
python ../scripts/validar_escenario_base.py
```

## Contrato de la API (MVP)

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/salud` | Estado de la API y del solver CBC |
| GET | `/api/escenario-base` | Parámetros del enunciado, reenviables sin transformaciones |
| POST | `/api/optimizar` | Ejecuta la optimización y devuelve solución, certificados e interpretación |

`POST /api/optimizar` acepta:

```json
{
  "productos":  [{"codigo": "yogur", "nombre": "Yogur", "unidad": "L",
                  "margen": 1800, "demanda_max": 300, "demanda_min": 0}],
  "recursos":   [{"codigo": "leche_cruda", "nombre": "Leche cruda",
                  "unidad": "L", "disponibilidad": 1000}],
  "consumos":   [{"producto": "yogur", "recurso": "leche_cruda", "cantidad": 1}],
  "tiempo_maximo_s": 30,
  "certificado_optimalidad": true
}
```

Respuestas: 200 para cualquier conclusión matemática (ÓPTIMO / INVIABLE /
NO_ACOTADO / SIN_SOLUCIÓN); 422 `PARAMETROS_INVALIDOS` (reglas de negocio,
errores acumulados) o `CUERPO_INVALIDO` (contrato); 500 `ERROR_SOLVER` con
trazabilidad del núcleo. Cuerpo de error uniforme:
`{"error": {"codigo", "mensaje", "detalles"}}`.

## Uso programático del núcleo

```python
from app.optimization import ParametrosModelo, Producto, Recurso, resolver

parametros = ParametrosModelo(
    productos=(
        Producto("leche_pasteurizada", "Leche pasteurizada", "L", 900.0, 600.0),
        Producto("yogur", "Yogur", "L", 1800.0, 300.0),
        Producto("queso", "Queso", "kg", 6000.0, 50.0),
    ),
    recursos=(
        Recurso("leche_cruda", "Leche cruda", "L", 1000.0),
        Recurso("mano_obra", "Mano de obra", "h", 40.0),
        Recurso("maquinaria", "Maquinaria", "h", 30.0),
    ),
    consumos={
        ("leche_pasteurizada", "leche_cruda"): 1.0,
        ("yogur", "leche_cruda"): 1.0,
        ("queso", "leche_cruda"): 10.0,
        ("leche_pasteurizada", "mano_obra"): 0.02,
        ("yogur", "mano_obra"): 0.04,
        ("queso", "mano_obra"): 0.25,
        ("leche_pasteurizada", "maquinaria"): 0.01,
        ("yogur", "maquinaria"): 0.03,
        ("queso", "maquinaria"): 0.20,
    },
)

resultado = resolver(parametros)
print(resultado.estado_solver)      # EstadoSolver.OPTIMO
print(resultado.cantidades)         # {'leche_pasteurizada': 600.0, ...}
print(resultado.z)                  # 1140000.0
print(resultado.interpretacion)     # texto empresarial en español
```

## Decisiones clave

- **Variables continuas**: litros y kilogramos son divisibles y los volúmenes
  diarios hacen irrelevante la parte fraccionaria (justificación completa en
  `docs/fase1_analisis.md` §8).
- **PuLP fijado a `>=2.9,<3`**: incluye CBC; PuLP ≥ 4 exige un CBC externo.
- **Snapshot + fingerprint SHA-256** por ejecución: los resultados históricos
  nunca se presentan como vigentes tras cambiar parámetros (RF-13). En el MVP
  el fingerprint viaja en cada respuesta.
- **Verificación independiente** en cada solución: Z y restricciones se
  recalculan fuera del solver como capa de integridad.
- **Validación en dos capas**: Pydantic valida el contrato HTTP; las reglas
  de negocio viven solo en el núcleo (barrera matemática), con errores en
  español acumulados en el 422.
- **Bootstrap 5 local** (`frontend/vendor/`): la demo funciona sin internet.
- **Sistema visual propio** (`frontend/css/estilos.css`): metáfora de informe
  técnico de planta; papel cálido, tinta verde y retícula de escritorio, con
  numeración de hojas (01 escenario, 02 resultados), cuadros y anexos. El color
  se reserva para el significado operativo (verde = factible, arcilla =
  inviable/saturado, maíz = atención). Tipografía editorial Source Serif 4,
  Inter para la interfaz e IBM Plex Mono para los datos, con foco visible y
  contraste AA.

## Licencia y contexto

Proyecto académico de investigación de operaciones. Los datos empresariales
son simulados y no representan a ninguna empresa real.
