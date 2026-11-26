"""Excepciones del núcleo de optimización.

Se distinguen dos familias:

- ``ParametrosInvalidos``: error de datos de entrada (la API la traduce a
  HTTP 422; no debe generarse ninguna ejecución).
- ``ErrorSolver``: fallo técnico al resolver (el módulo lo captura y lo
  empaqueta como un resultado ``ERROR_SOLVER``/``FALLIDA`` para dejar
  trazabilidad, sin ocultar el fallo).
"""

from __future__ import annotations


class ParametrosInvalidos(Exception):
    """Uno o más parámetros del escenario violan las reglas de negocio.

    Atributos:
        errores: lista de mensajes en español, uno por problema detectado.
    """

    def __init__(self, errores: list[str]) -> None:
        self.errores = list(errores)
        super().__init__("Parámetros inválidos: " + "; ".join(self.errores))


class ErrorSolver(Exception):
    """Fallo técnico del solver (no es una conclusión matemática)."""
