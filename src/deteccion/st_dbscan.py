"""ST-DBSCAN: agrupamiento espaciotemporal por densidad."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Sequence

import numpy as np

_METROS_POR_GRADO_LAT = 111_320.0


@dataclass(frozen=True)
class PuntoST:
    id: int
    lat: float
    lon: float
    tiempo: datetime


def _dist_metros(a: PuntoST, b: PuntoST) -> float:
    lat_m = (a.lat + b.lat) / 2
    metros_lon = _METROS_POR_GRADO_LAT * max(0.2, np.cos(np.radians(lat_m)))
    dy = (a.lat - b.lat) * _METROS_POR_GRADO_LAT
    dx = (a.lon - b.lon) * metros_lon
    return float(np.hypot(dx, dy))


def _delta_horas(a: PuntoST, b: PuntoST) -> float:
    return abs((a.tiempo - b.tiempo).total_seconds()) / 3600.0


def st_dbscan(
    puntos: Sequence[PuntoST],
    *,
    eps1_m: float = 300.0,
    eps2_h: float = 48.0,
    min_pts: int = 5,
) -> dict[int, int]:
    """Devuelve mapa id_incidente -> cluster_id (-1 = ruido)."""
    n = len(puntos)
    if n == 0:
        return {}

    etiquetas = np.full(n, -1, dtype=int)
    visitado = np.zeros(n, dtype=bool)
    cluster_id = 0

    def vecinos(i: int) -> list[int]:
        out: list[int] = []
        for j in range(n):
            if i == j:
                continue
            if _dist_metros(puntos[i], puntos[j]) <= eps1_m and _delta_horas(
                puntos[i], puntos[j]
            ) <= eps2_h:
                out.append(j)
        return out

    for i in range(n):
        if visitado[i]:
            continue
        visitado[i] = True
        vec = vecinos(i)
        if len(vec) + 1 < min_pts:
            etiquetas[i] = -1
            continue
        etiquetas[i] = cluster_id
        semillas = list(vec)
        k = 0
        while k < len(semillas):
            j = semillas[k]
            if not visitado[j]:
                visitado[j] = True
                vec_j = vecinos(j)
                if len(vec_j) + 1 >= min_pts:
                    for v in vec_j:
                        if v not in semillas:
                            semillas.append(v)
            if etiquetas[j] == -1:
                etiquetas[j] = cluster_id
            k += 1
        cluster_id += 1

    return {puntos[i].id: int(etiquetas[i]) for i in range(n)}
