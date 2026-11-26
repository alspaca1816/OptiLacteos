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
| 4. Implementación de la aplicación | FastAPI, MySQL/SQLAlchemy, frontend Bootstrap 5, Chart.js | Pendiente de aprobación |
| 5. Verificación integral | Pruebas de API, persistencia, flujos de uso, regresión | Pendiente |
| 6. Documentación y entrega | Manuales, despliegue, demostración | Pendiente |

## Estructura

```
optilacteos/
├── backend/
│   ├── app/
│   │   └── optimization/     # Núcleo matemático puro (Fase 3): dominio,
│   │                         # validación, formulación PuLP, solver CBC,
│   │                         # análisis, verificación, enumeración de vértices
│   ├── tests/                # Suite pytest (67 pruebas)
│   ├── pytest.ini
│   └── requirements.txt
├── docs/                     # Documentación por fases + evidencias
├── scripts/                  # Verificación de entorno y validación formal
└── frontend/                 # (Fase 4)
```

## Requisitos

- Python ≥ 3.10
- PuLP 2.9.x (incluye el solver CBC como binario; PuLP ≥ 4 no lo incluye)

## Instalación y ejecución (núcleo, Fase 3)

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

Ejecutar la suite de pruebas (67 pruebas):

```bash
python -m pytest -v
```

Ejecutar la validación formal del escenario base (evidencia de la Fase 3;
sale con código 1 si cualquier verificación falla):

```bash
python ../scripts/validar_escenario_base.py
```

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
  nunca se presentan como vigentes tras cambiar parámetros (RF-13).
- **Verificación independiente** en cada solución: Z y restricciones se
  recalculan fuera del solver como capa de integridad.
- **Stack previsto (Fase 4)**: FastAPI + SQLAlchemy/Alembic (MySQL 8 en
  producción, SQLite en desarrollo/pruebas) + Bootstrap 5 + Chart.js.

## Licencia y contexto

Proyecto académico de investigación de operaciones. Los datos empresariales
son simulados y no representan a ninguna empresa real.
