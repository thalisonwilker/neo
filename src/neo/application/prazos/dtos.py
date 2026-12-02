"""DTOs para a visão consolidada de Prazos."""

from __future__ import annotations

from dataclasses import dataclass

from neo.application.tarefas.dtos import RespostaTarefa


@dataclass(frozen=True)
class PrazosConsolidadosDTO:
    atrasadas: list[RespostaTarefa]
    vencem_hoje: list[RespostaTarefa]
    esta_semana: list[RespostaTarefa]
    proximos_30_dias: list[RespostaTarefa]
    total_com_prazo: int
    total_atrasadas: int
    total_hoje: int
    total_semana: int
