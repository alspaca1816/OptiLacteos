"""Esquemas Pydantic de entrada y salida de la API.

División de responsabilidades (Fase 2 §10):
- Pydantic valida el CONTRATO HTTP: campos presentes y con el tipo
  esperado. Acepta valores numéricamente "raros" (margen negativo,
  códigos duplicados...) porque no es su decisión.
- La barrera de NEGOCIO es ``app.optimization.validar_parametros`` (la
  misma que usa la suite matemática), que acumula todos los errores en
  español y se traduce a HTTP 422.

Así las reglas de negocio viven en un único lugar y los mensajes que ve
el usuario están siempre en español.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class ProductoEntrada(BaseModel):
    """Un producto comercializable, tal como lo envía el cliente."""

    codigo: str = Field(min_length=1, max_length=64)
    nombre: str = Field(min_length=1, max_length=120)
    unidad: str = Field(min_length=1, max_length=16)
    margen: float
    demanda_max: float | None = None
    demanda_min: float = 0.0


class RecursoEntrada(BaseModel):
    """Un factor productivo compartido, tal como lo envía el cliente."""

    codigo: str = Field(min_length=1, max_length=64)
    nombre: str = Field(min_length=1, max_length=120)
    unidad: str = Field(min_length=1, max_length=16)
    disponibilidad: float


class ConsumoEntrada(BaseModel):
    """Consumo de un recurso por unidad de un producto."""

    producto: str = Field(min_length=1, max_length=64)
    recurso: str = Field(min_length=1, max_length=64)
    cantidad: float


class PeticionOptimizacion(BaseModel):
    """Cuerpo de ``POST /api/optimizar``."""

    productos: list[ProductoEntrada]
    recursos: list[RecursoEntrada] = Field(default_factory=list)
    consumos: list[ConsumoEntrada] = Field(default_factory=list)

    #: Límite de tiempo del solver, en segundos (parámetro técnico, no
    #: matemático: por eso sí se valida en el contrato HTTP).
    tiempo_maximo_s: int = Field(default=30, ge=1, le=300)

    #: Incluir el certificado de optimalidad por enumeración exhaustiva
    #: de vértices (solo aplica con 4 variables o menos; el núcleo
    #: informa el motivo cuando se omite).
    certificado_optimalidad: bool = True


class EscenarioBaseSalida(BaseModel):
    """Respuesta de ``GET /api/escenario-base``.

    Usa exactamente la misma forma que espera ``POST /api/optimizar``,
    de modo que el frontend puede precargar el formulario y volver a
    enviarlo sin transformaciones.
    """

    nombre: str
    descripcion: str
    productos: list[ProductoEntrada]
    recursos: list[RecursoEntrada]
    consumos: list[ConsumoEntrada]
