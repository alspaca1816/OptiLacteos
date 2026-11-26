"""Fixtures compartidas de la suite de OptiLácteos."""

from __future__ import annotations

import pytest

from app.optimization import escenario_base


@pytest.fixture
def escenario():
    """Escenario base del enunciado (datos simulados de la empresa)."""
    return escenario_base()
