"""Análisis de rezago espacial — Moran's I global sobre celdas H3."""

from __future__ import annotations

from typing import Iterable

import numpy as np

from src.espacial.h3_indexacion import vecinos


def moran_i_global(
    valores_por_celda: dict[str, float],
) -> tuple[float, float | None]:
    """Calcula Moran's I con vecindad H3 k-ring=1.

    Returns:
        (moran_i, p_aproximado_o_None)
    """
    celdas = [c for c, v in valores_por_celda.items() if v is not None]
    if len(celdas) < 3:
        return 0.0, None

    x = np.array([float(valores_por_celda[c]) for c in celdas], dtype=float)
    n = len(x)
    media = float(x.mean())
    den = float(np.sum((x - media) ** 2))
    if den <= 1e-12:
        return 0.0, None

    indice = {c: i for i, c in enumerate(celdas)}
    numerador = 0.0
    w_sum = 0.0
    for c in celdas:
        i = indice[c]
        for v in vecinos(c, 1):
            if v == c or v not in indice:
                continue
            j = indice[v]
            numerador += (x[i] - media) * (x[j] - media)
            w_sum += 1.0

    if w_sum <= 0:
        return 0.0, None

    I = (n / w_sum) * (numerador / den)

    # p-valor aproximado bajo permutaciones simples (barato para demo)
    rng = np.random.default_rng(0)
    mayores = 0
    n_perm = 99
    for _ in range(n_perm):
        xp = rng.permutation(x)
        num_p = 0.0
        for c in celdas:
            i = indice[c]
            for v in vecinos(c, 1):
                if v == c or v not in indice:
                    continue
                j = indice[v]
                num_p += (xp[i] - media) * (xp[j] - media)
        Ip = (n / w_sum) * (num_p / den)
        if abs(Ip) >= abs(I):
            mayores += 1
    p = (mayores + 1) / (n_perm + 1)
    return float(I), float(p)


def conteos_a_dict(pares: Iterable[tuple[str, float]]) -> dict[str, float]:
    return {c: float(v) for c, v in pares}
