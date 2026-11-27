"""Configuración central del MVP local (Villahermosa)."""

from __future__ import annotations

import os
from pathlib import Path

# Raíz del repositorio
RAIZ_REPO = Path(__file__).resolve().parents[1]
DIR_ARTEFACTOS = RAIZ_REPO / "artefactos"

# Bounding box aproximado del área urbana de Villahermosa, Tabasco (incluye zona Parrilla II / UTTAB)
BBOX_VILLAHERMOSA: dict[str, float] = {
    "lat_min": 17.87,
    "lat_max": 18.07,
    "lon_min": -93.00,
    "lon_max": -92.85,
}

H3_RESOLUCION: int = 8
SEMILLA_DEFAULT: int = 42
VENTANA_DIAS: int = 60
HORIZONTE_RIESGO_DIAS: int = 7

TIPOS_ALTO_IMPACTO: tuple[str, ...] = (
    "homicidio_doloso",
    "arma_fuego",
    "robo_violento_vehiculo",
)

ZONAS_NOMBRADAS: dict[str, tuple[float, float]] = {
    "centro": (17.989, -92.947),
    "tabasco_2000": (17.981, -92.934),
    "gaviotas": (18.005, -92.955),
    "carrera_torres": (17.970, -92.960),
    "plaza_de_armas": (17.9895, -92.9365),
    "ut_tabasco": (17.88406, -92.92588),
}

# Geomasking: anillo de desplazamiento en metros
GEOMASK_R_MIN_M: float = 50.0
GEOMASK_R_MAX_M: float = 150.0

DATABASE_URL: str = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://scp:scp@localhost:5432/coordinacion_policial",
)


def punto_en_bbox(lat: float, lon: float) -> bool:
    """True si el punto está dentro del bbox urbano configurado."""
    return (
        BBOX_VILLAHERMOSA["lat_min"] <= lat <= BBOX_VILLAHERMOSA["lat_max"]
        and BBOX_VILLAHERMOSA["lon_min"] <= lon <= BBOX_VILLAHERMOSA["lon_max"]
    )
