"""Validaciones de precarga sintética (US1)."""

from __future__ import annotations

from datetime import datetime, timezone

from src.config import TIPOS_ALTO_IMPACTO, VENTANA_DIAS, punto_en_bbox
from src.datos.generador_sintetico import generar_escenario, validar_escenario


def test_generador_solo_alto_impacto_y_bbox():
    incidentes, celdas = generar_escenario(semilla=42, n_eventos=200)
    assert validar_escenario(incidentes) == []
    assert all(i.tipo in TIPOS_ALTO_IMPACTO for i in incidentes)
    assert all(punto_en_bbox(i.lat, i.lon) for i in incidentes)
    assert len(celdas) > 0
    assert all(c.luminarias >= 0 and c.paraderos >= 0 and c.comercios_nocturnos >= 0 for c in celdas)


def test_generador_ventana_aproximada_60_dias():
    incidentes, _ = generar_escenario(semilla=7, n_eventos=300)
    ahora = datetime.now(timezone.utc)
    for i in incidentes:
        age = (ahora - i.ocurrido_en).total_seconds() / 86400.0
        assert 0 <= age <= VENTANA_DIAS + 1


def test_generador_reproducible():
    a, _ = generar_escenario(semilla=42, n_eventos=100)
    b, _ = generar_escenario(semilla=42, n_eventos=100)
    assert [(i.tipo, round(i.lat, 5), round(i.lon, 5)) for i in a] == [
        (i.tipo, round(i.lat, 5), round(i.lon, 5)) for i in b
    ]
