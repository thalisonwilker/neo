"""Módulo de aplicação da visão consolidada de Prazos."""

from neo.application.prazos.dtos import PrazosConsolidadosDTO
from neo.application.prazos.obter_prazos_consolidados import ObterPrazosConsolidados

__all__ = [
    "ObterPrazosConsolidados",
    "PrazosConsolidadosDTO",
]
