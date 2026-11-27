"""Ensamble XGBoost para importancia de variables urbanas (sin demografía)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split

FEATURES = ("luminarias", "paraderos", "comercios_nocturnos")


def entrenar_importancias(
    df_celdas: pd.DataFrame,
    *,
    semilla: int = 42,
) -> dict[str, Any]:
    """Entrena RF+XGBoost-like ranking sobre conteo de incidentes por celda.

    Usa RandomForest como respaldo robusto; intenta XGBoost si está disponible.
    """
    X = df_celdas.loc[:, list(FEATURES)].astype(float)
    y = df_celdas["conteo"].astype(float)
    if len(df_celdas) < 8:
        # Fallback uniforme
        pesos = {f: 1.0 / len(FEATURES) for f in FEATURES}
        return {"importancias": pesos, "backend": "uniforme", "r2": 0.0}

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=semilla
    )

    backend = "random_forest"
    importancias: dict[str, float]
    r2 = 0.0

    try:
        from xgboost import XGBRegressor

        modelo = XGBRegressor(
            n_estimators=80,
            max_depth=3,
            learning_rate=0.1,
            objective="reg:squarederror",
            random_state=semilla,
            n_jobs=2,
        )
        modelo.fit(X_train, y_train)
        r2 = float(modelo.score(X_test, y_test))
        raw = modelo.feature_importances_
        backend = "xgboost"
        importancias = {f: float(v) for f, v in zip(FEATURES, raw, strict=True)}
        modelo_path_payload = {
            "backend": backend,
            "importancias": importancias,
            "r2": r2,
        }
    except Exception:  # noqa: BLE001
        modelo = RandomForestRegressor(
            n_estimators=100, max_depth=4, random_state=semilla, n_jobs=2
        )
        modelo.fit(X_train, y_train)
        r2 = float(modelo.score(X_test, y_test))
        raw = modelo.feature_importances_
        importancias = {f: float(v) for f, v in zip(FEATURES, raw, strict=True)}
        modelo_path_payload = {
            "backend": "random_forest",
            "importancias": importancias,
            "r2": r2,
        }

    s = sum(importancias.values()) or 1.0
    importancias = {k: v / s for k, v in importancias.items()}
    modelo_path_payload["importancias"] = importancias
    return modelo_path_payload


def guardar_modelo(payload: dict[str, Any], ruta: Path) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def cargar_modelo(ruta: Path) -> dict[str, Any]:
    return json.loads(ruta.read_text(encoding="utf-8"))


def score_riesgo_urbano(fila: dict[str, float], importancias: dict[str, float]) -> float:
    return float(sum(float(fila.get(f, 0.0)) * float(importancias.get(f, 0.0)) for f in FEATURES))
