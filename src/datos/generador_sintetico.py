"""Generador de incidentes sintéticos georreferenciados en Villahermosa."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import numpy as np

from src.config import (
    BBOX_VILLAHERMOSA,
    SEMILLA_DEFAULT,
    TIPOS_ALTO_IMPACTO,
    VENTANA_DIAS,
    punto_en_bbox,
)
from src.espacial.h3_indexacion import h3_a_latlon, latlon_a_h3


@dataclass
class IncidenteSintetico:
    tipo: str
    ocurrido_en: datetime
    lat: float
    lon: float
    h3_cell: str
    origen: str = "sintetico"
    geomasking_aplicado: bool = False


@dataclass
class CeldaSintetica:
    h3_cell: str
    luminarias: int
    paraderos: int
    comercios_nocturnos: int
    lat: float
    lon: float


# Focos aproximados (lat, lon) dentro del bbox
_FOCOS = [
    (17.989, -92.947, 0.012, 0.012),  # centro
    (17.975, -92.930, 0.010, 0.010),  # sureste
    (18.010, -92.960, 0.011, 0.011),  # norte
]


def _clip(lat: float, lon: float) -> tuple[float, float]:
    lat = min(max(lat, BBOX_VILLAHERMOSA["lat_min"] + 0.001), BBOX_VILLAHERMOSA["lat_max"] - 0.001)
    lon = min(max(lon, BBOX_VILLAHERMOSA["lon_min"] + 0.001), BBOX_VILLAHERMOSA["lon_max"] - 0.001)
    return lat, lon


def generar_escenario(
    *,
    semilla: int = SEMILLA_DEFAULT,
    n_eventos: int = 1000,
    dias: int = VENTANA_DIAS,
    fraccion_ruido: float = 0.20,
) -> tuple[list[IncidenteSintetico], list[CeldaSintetica]]:
    """Genera brotes gaussianos + ruido aislado (solo alto impacto)."""
    rng = np.random.default_rng(semilla)
    ahora = datetime.now(timezone.utc)
    inicio = ahora - timedelta(days=dias)

    n_ruido = int(n_eventos * fraccion_ruido)
    n_brote = n_eventos - n_ruido
    por_foco = max(1, n_brote // len(_FOCOS))

    incidentes: list[IncidenteSintetico] = []

    # Brotes
    for f_idx, (flat, flon, slat, slon) in enumerate(_FOCOS):
        n = por_foco if f_idx < len(_FOCOS) - 1 else (n_brote - por_foco * (len(_FOCOS) - 1))
        # Ola temporal centrada en una ventana del periodo
        centro_dia = 10 + f_idx * 15
        for _ in range(n):
            lat = float(rng.normal(flat, slat))
            lon = float(rng.normal(flon, slon))
            lat, lon = _clip(lat, lon)
            if not punto_en_bbox(lat, lon):
                continue
            dia = float(np.clip(rng.normal(centro_dia, 4.0), 0, dias - 1))
            hora = float(rng.uniform(0, 23.99))
            ts = min(inicio + timedelta(days=dia, hours=hora), ahora)
            tipo = str(rng.choice(TIPOS_ALTO_IMPACTO, p=[0.25, 0.40, 0.35]))
            cell = latlon_a_h3(lat, lon)
            incidentes.append(
                IncidenteSintetico(
                    tipo=tipo,
                    ocurrido_en=ts,
                    lat=lat,
                    lon=lon,
                    h3_cell=cell,
                )
            )

    # Ruido aislado
    for _ in range(n_ruido):
        lat = float(rng.uniform(BBOX_VILLAHERMOSA["lat_min"], BBOX_VILLAHERMOSA["lat_max"]))
        lon = float(rng.uniform(BBOX_VILLAHERMOSA["lon_min"], BBOX_VILLAHERMOSA["lon_max"]))
        dia = float(rng.uniform(0, dias - 1))
        ts = min(inicio + timedelta(days=dia, hours=float(rng.uniform(0, 23.99))), ahora)
        tipo = str(rng.choice(TIPOS_ALTO_IMPACTO))
        cell = latlon_a_h3(lat, lon)
        incidentes.append(
            IncidenteSintetico(
                tipo=tipo,
                ocurrido_en=ts,
                lat=lat,
                lon=lon,
                h3_cell=cell,
            )
        )

    # Atributos urbanos por celda (sin demografía)
    celdas_map: dict[str, CeldaSintetica] = {}
    for inc in incidentes:
        if inc.h3_cell in celdas_map:
            continue
        clat, clon = h3_a_latlon(inc.h3_cell)
        # Correlación débil con cercanía a focos
        boost = 0
        for flat, flon, _, _ in _FOCOS:
            if abs(clat - flat) < 0.02 and abs(clon - flon) < 0.02:
                boost = 8
                break
        celdas_map[inc.h3_cell] = CeldaSintetica(
            h3_cell=inc.h3_cell,
            luminarias=int(rng.integers(2, 20) + boost),
            paraderos=int(rng.integers(0, 6) + (boost > 0)),
            comercios_nocturnos=int(rng.integers(0, 12) + boost // 2),
            lat=clat,
            lon=clon,
        )

    return incidentes, list(celdas_map.values())


def resumen_tipos(incidentes: list[IncidenteSintetico]) -> dict[str, int]:
    out: dict[str, int] = {t: 0 for t in TIPOS_ALTO_IMPACTO}
    for i in incidentes:
        out[i.tipo] = out.get(i.tipo, 0) + 1
    return out


def validar_escenario(incidentes: list[IncidenteSintetico]) -> list[str]:
    """Devuelve lista de errores de validación (vacía si OK)."""
    errores: list[str] = []
    if not incidentes:
        errores.append("No hay incidentes generados")
    for i in incidentes:
        if i.tipo not in TIPOS_ALTO_IMPACTO:
            errores.append(f"Tipo inválido: {i.tipo}")
        if not punto_en_bbox(i.lat, i.lon):
            errores.append(f"Fuera de bbox: {i.lat},{i.lon}")
    return errores
