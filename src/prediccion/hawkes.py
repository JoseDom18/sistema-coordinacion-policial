"""Proceso de Hawkes espaciotemporal simplificado por celda H3."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np


def estimar_params(
    tiempos_por_celda: dict[str, list[datetime]],
    *,
    mu: float = 0.05,
    alpha: float = 0.4,
    beta: float = 0.15,
) -> dict[str, Any]:
    """Estima parámetros globales simples y una intensidad residual por celda."""
    intensidades: dict[str, float] = {}
    for cell, tiempos in tiempos_por_celda.items():
        if not tiempos:
            intensidades[cell] = mu
            continue
        ts = np.array(sorted(t.timestamp() for t in tiempos), dtype=float)
        # Intensidad acumulada tipo Hawkes unidimensional
        lam = mu
        for i in range(1, len(ts)):
            dt_days = max(0.0, (ts[i] - ts[i - 1]) / 86400.0)
            lam = mu + alpha * np.exp(-beta * dt_days) * lam
        intensidades[cell] = float(lam)

    return {
        "mu": mu,
        "alpha": alpha,
        "beta": beta,
        "intensidades": intensidades,
    }


def proyectar_riesgo(
    params: dict[str, Any],
    *,
    horizonte_dias: int = 7,
) -> dict[str, list[float]]:
    """Proyecta riesgo diario decayendo la intensidad Hawkes."""
    mu = float(params["mu"])
    alpha = float(params["alpha"])
    beta = float(params["beta"])
    out: dict[str, list[float]] = {}
    for cell, lam0 in params["intensidades"].items():
        serie: list[float] = []
        lam = float(lam0)
        for d in range(1, horizonte_dias + 1):
            lam = mu + alpha * np.exp(-beta * d) * lam
            serie.append(float(lam))
        out[cell] = serie
    return out


def guardar_params(params: dict[str, Any], ruta: Path) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    # intensidades pueden ser grandes; OK para MVP
    serializable = {
        "mu": params["mu"],
        "alpha": params["alpha"],
        "beta": params["beta"],
        "intensidades": {k: float(v) for k, v in params["intensidades"].items()},
    }
    ruta.write_text(json.dumps(serializable, indent=2), encoding="utf-8")


def cargar_params(ruta: Path) -> dict[str, Any]:
    return json.loads(ruta.read_text(encoding="utf-8"))
