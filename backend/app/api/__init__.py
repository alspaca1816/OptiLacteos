"""Capa HTTP de OptiLácteos: routers, esquemas y manejo de errores.

La capa API valida el contrato HTTP con Pydantic, delega la lógica a los
servicios y traduce las excepciones a respuestas coherentes. No contiene
matemáticas: el núcleo ``app.optimization`` es la única barrera matemática
y se consume como una biblioteca (Fase 2 §3).
"""

from app.api import errors, schemas
from app.api.routers import optimizacion, salud

__all__ = ["errors", "schemas", "optimizacion", "salud"]
