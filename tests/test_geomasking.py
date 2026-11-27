"""Pruebas unitarias de geomasking / K-anonimato espacial."""

from __future__ import annotations

import random

import pytest

from src.config import BBOX_VILLAHERMOSA, punto_en_bbox
from src.espacial.geomasking import Punto, aplicar_geomasking, distancia_metros


def test_geomasking_desplaza_al_menos_radio_minimo():
    rng = random.Random(0)
    lat, lon = 17.989, -92.947
    ofus = aplicar_geomasking(lat, lon, r_min_m=50, r_max_m=150, rng=rng)
    dist = distancia_metros(Punto(lat, lon), ofus)
    assert dist >= 40  # tolerancia por clip
    assert punto_en_bbox(ofus.lat, ofus.lon)


def test_geomasking_rechaza_fuera_de_bbox():
    with pytest.raises(ValueError):
        aplicar_geomasking(10.0, -90.0)


def test_geomasking_borde_permanece_en_bbox():
    rng = random.Random(1)
    lat = BBOX_VILLAHERMOSA["lat_min"] + 0.0005
    lon = BBOX_VILLAHERMOSA["lon_min"] + 0.0005
    ofus = aplicar_geomasking(lat, lon, r_min_m=50, r_max_m=150, rng=rng)
    assert punto_en_bbox(ofus.lat, ofus.lon)
    assert ofus.lat >= BBOX_VILLAHERMOSA["lat_min"]
    assert ofus.lon >= BBOX_VILLAHERMOSA["lon_min"]
