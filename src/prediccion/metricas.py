"""Métricas PAI y PEI para evaluación de pronósticos espaciales."""

from __future__ import annotations

from typing import Sequence


def calcular_pai(
    n_incidentes_en_area: int,
    n_incidentes_total: int,
    area_seleccionada: float,
    area_total: float,
) -> float:
    """Prediction Accuracy Index = (% incidentes) / (% área)."""
    if n_incidentes_total <= 0 or area_total <= 0 or area_seleccionada <= 0:
        return 0.0
    pct_inc = n_incidentes_en_area / n_incidentes_total
    pct_area = area_seleccionada / area_total
    if pct_area <= 0:
        return 0.0
    return float(pct_inc / pct_area)


def calcular_pei(pai: float, pai_optimo: float) -> float:
    """Prediction Efficiency Index = PAI / PAI óptimo teórico."""
    if pai_optimo <= 0:
        return 0.0
    return float(pai / pai_optimo)


def pai_desde_ranking(
    celdas_ordenadas_riesgo: Sequence[str],
    conteos: dict[str, int],
    *,
    fraccion_area: float = 0.20,
) -> tuple[float, float]:
    """Calcula PAI y PEI seleccionando el top `fraccion_area` de celdas por riesgo.

    Asume celdas de área igual (H3 misma resolución).
    """
    celdas = list(celdas_ordenadas_riesgo)
    n = len(celdas)
    if n == 0:
        return 0.0, 0.0

    k = max(1, int(round(n * fraccion_area)))
    seleccion = set(celdas[:k])
    total_inc = sum(conteos.get(c, 0) for c in celdas)
    inc_sel = sum(conteos.get(c, 0) for c in seleccion)
    pai = calcular_pai(inc_sel, total_inc, float(k), float(n))

    # PAI óptimo: elegir las k celdas con más incidentes reales
    orden_ideal = sorted(celdas, key=lambda c: conteos.get(c, 0), reverse=True)
    inc_opt = sum(conteos.get(c, 0) for c in orden_ideal[:k])
    pai_opt = calcular_pai(inc_opt, total_inc, float(k), float(n))
    pei = calcular_pei(pai, pai_opt)
    return pai, pei
