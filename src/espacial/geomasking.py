"""K-anonimato espacial mediante desplazamiento controlado + clip a bbox."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from src.config import (
    BBOX_VILLAHERMOSA,
    GEOMASK_R_MAX_M,
    GEOMASK_R_MIN_M,
    punto_en_bbox,
)

# Aproximación local metros → grados cerca de Villahermosa (~18°N)
_METROS_POR_GRADO_LAT = 111_320.0


@dataclass(frozen=True)
class Punto:
    lat: float
    lon: float


def _metros_a_grados(lat: float, dx_m: float, dy_m: float) -> tuple[float, float]:
    metros_por_grado_lon = _METROS_POR_GRADO_LAT * max(0.2, math.cos(math.radians(lat)))
    dlat = dy_m / _METROS_POR_GRADO_LAT
    dlon = dx_m / metros_por_grado_lon
    return dlat, dlon


def distancia_metros(a: Punto, b: Punto) -> float:
    """Distancia euclídea aproximada en metros."""
    metros_por_grado_lon = _METROS_POR_GRADO_LAT * max(
        0.2, math.cos(math.radians((a.lat + b.lat) / 2))
    )
    dy = (b.lat - a.lat) * _METROS_POR_GRADO_LAT
    dx = (b.lon - a.lon) * metros_por_grado_lon
    return math.hypot(dx, dy)


def _clip_bbox(lat: float, lon: float) -> Punto:
    return Punto(
        lat=min(max(lat, BBOX_VILLAHERMOSA["lat_min"]), BBOX_VILLAHERMOSA["lat_max"]),
        lon=min(max(lon, BBOX_VILLAHERMOSA["lon_min"]), BBOX_VILLAHERMOSA["lon_max"]),
    )


def aplicar_geomasking(
    lat: float,
    lon: float,
    *,
    r_min_m: float = GEOMASK_R_MIN_M,
    r_max_m: float = GEOMASK_R_MAX_M,
    rng: random.Random | None = None,
    max_intentos: int = 50,
) -> Punto:
    """Desplaza el punto en un anillo [r_min, r_max] y garantiza estar en bbox.

    La coordenada original NO se persiste; el caller debe descartarla.
    """
    if not punto_en_bbox(lat, lon):
        raise ValueError("El punto original está fuera del área urbana de Villahermosa")
    if r_min_m <= 0 or r_max_m < r_min_m:
        raise ValueError("Radios de geomasking inválidos")

    rnd = rng or random.Random()
    original = Punto(lat=lat, lon=lon)

    for _ in range(max_intentos):
        angulo = rnd.uniform(0.0, 2.0 * math.pi)
        radio = rnd.uniform(r_min_m, r_max_m)
        dx = radio * math.cos(angulo)
        dy = radio * math.sin(angulo)
        dlat, dlon = _metros_a_grados(lat, dx, dy)
        candidato = _clip_bbox(lat + dlat, lon + dlon)
        if distancia_metros(original, candidato) >= r_min_m * 0.85 and punto_en_bbox(
            candidato.lat, candidato.lon
        ):
            return candidato

    # Fallback: desplazar hacia el centro del bbox y clip
    centro_lat = (BBOX_VILLAHERMOSA["lat_min"] + BBOX_VILLAHERMOSA["lat_max"]) / 2
    centro_lon = (BBOX_VILLAHERMOSA["lon_min"] + BBOX_VILLAHERMOSA["lon_max"]) / 2
    dlat, dlon = _metros_a_grados(lat, r_min_m, r_min_m)
    signo_lat = 1.0 if centro_lat >= lat else -1.0
    signo_lon = 1.0 if centro_lon >= lon else -1.0
    return _clip_bbox(lat + signo_lat * dlat, lon + signo_lon * dlon)
