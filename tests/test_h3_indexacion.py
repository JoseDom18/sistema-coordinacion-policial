"""Pruebas unitarias de indexación H3."""

from __future__ import annotations

from src.config import H3_RESOLUCION
from src.espacial.h3_indexacion import h3_a_latlon, h3_boundary, latlon_a_h3


def test_h3_roundtrip_centroide_cerca_del_punto():
    lat, lon = 17.989, -92.947
    cell = latlon_a_h3(lat, lon)
    assert isinstance(cell, str)
    assert len(cell) > 0
    clat, clon = h3_a_latlon(cell)
    assert abs(clat - lat) < 0.05
    assert abs(clon - lon) < 0.05


def test_h3_resolucion_estable():
    lat, lon = 17.995, -92.940
    c1 = latlon_a_h3(lat, lon, H3_RESOLUCION)
    c2 = latlon_a_h3(lat, lon, H3_RESOLUCION)
    assert c1 == c2


def test_h3_boundary_poligono():
    cell = latlon_a_h3(17.989, -92.947)
    poly = h3_boundary(cell)
    assert len(poly) >= 6
