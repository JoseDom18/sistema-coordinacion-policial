"""Indexación hexagonal Uber H3 para el área urbana (API h3 v4+)."""

from __future__ import annotations

import h3

from src.config import H3_RESOLUCION


def latlon_a_h3(lat: float, lon: float, resolucion: int = H3_RESOLUCION) -> str:
    """Convierte lat/lon WGS84 a índice H3."""
    return h3.latlng_to_cell(lat, lon, resolucion)


def h3_a_latlon(h3_cell: str) -> tuple[float, float]:
    """Devuelve (lat, lon) del centroide de la celda."""
    lat, lon = h3.cell_to_latlng(h3_cell)
    return float(lat), float(lon)


def h3_boundary(h3_cell: str) -> list[tuple[float, float]]:
    """Polígono de la celda como lista de (lat, lon)."""
    return [(float(lat), float(lon)) for lat, lon in h3.cell_to_boundary(h3_cell)]


def h3_boundary_lonlat(h3_cell: str) -> list[list[float]]:
    """Polígono en formato [lon, lat] para PyDeck."""
    return [[lon, lat] for lat, lon in h3.cell_to_boundary(h3_cell)]


def vecinos(h3_cell: str, k: int = 1) -> list[str]:
    """Celdas vecinas en disco de radio k (incluye la propia)."""
    return list(h3.grid_disk(h3_cell, k))
