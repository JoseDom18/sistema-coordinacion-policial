"""Pruebas unitarias de PAI / PEI."""

from __future__ import annotations

from src.prediccion.metricas import calcular_pai, calcular_pei, pai_desde_ranking


def test_pai_basico():
    # 50% incidentes en 20% del área => PAI = 2.5
    pai = calcular_pai(50, 100, 20.0, 100.0)
    assert abs(pai - 2.5) < 1e-9


def test_pei_relacion_con_optimo():
    pai = 2.0
    pei = calcular_pei(pai, 4.0)
    assert abs(pei - 0.5) < 1e-9


def test_pai_desde_ranking_controlado():
    celdas = [f"c{i}" for i in range(10)]
    conteos = {f"c{i}": (10 - i) for i in range(10)}
    # Ranking de riesgo = ranking ideal
    pai, pei = pai_desde_ranking(celdas, conteos, fraccion_area=0.2)
    assert pai > 1.0
    assert abs(pei - 1.0) < 1e-9
