#!/usr/bin/env python3
"""Preparación offline: PostGIS + sintéticos + entrenamiento + artefactos."""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

# Asegurar import desde raíz del repo
RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from src.config import (  # noqa: E402
    DIR_ARTEFACTOS,
    HORIZONTE_RIESGO_DIAS,
    SEMILLA_DEFAULT,
)
from src.datos.generador_sintetico import (  # noqa: E402
    generar_escenario,
    resumen_tipos,
    validar_escenario,
)
from src.datos.repositorio import (  # noqa: E402
    asegurar_schema,
    conteo_por_tipo,
    crear_session_factory,
    esperar_postgis,
    insertar_incidente,
    truncar_datos,
    upsert_celda,
)
from src.espacial.moran import moran_i_global  # noqa: E402
from src.prediccion.cnn_lstm import (  # noqa: E402
    entrenar_cnn_lstm,
    guardar_modelo as guardar_cnn,
    predecir_horizonte,
)
from src.prediccion.hawkes import (  # noqa: E402
    estimar_params,
    guardar_params,
    proyectar_riesgo,
)
from src.prediccion.metricas import pai_desde_ranking  # noqa: E402
from src.prediccion.xgboost_modelo import (  # noqa: E402
    entrenar_importancias,
    guardar_modelo as guardar_xgb,
)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Precarga y entrenamiento del MVP demo")
    p.add_argument("--semilla", type=int, default=SEMILLA_DEFAULT)
    p.add_argument(
        "--reset",
        action="store_true",
        help="Trunca tablas antes de regenerar",
    )
    p.add_argument("--n-eventos", type=int, default=1000)
    return p.parse_args()


def main() -> int:
    args = parse_args()
    print("==> Esperando PostGIS (docker compose up -d)...")
    try:
        esperar_postgis()
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    SessionLocal = crear_session_factory()
    with SessionLocal() as session:
        asegurar_schema(session)
        if args.reset:
            print("==> Truncando tablas (--reset)...")
            truncar_datos(session)

        print(f"==> Generando escenario sintético (semilla={args.semilla})...")
        incidentes, celdas = generar_escenario(
            semilla=args.semilla, n_eventos=args.n_eventos
        )
        errores = validar_escenario(incidentes)
        if errores:
            print("ERROR de validación:", errores[:5], file=sys.stderr)
            return 1

        for c in celdas:
            upsert_celda(
                session,
                h3_cell=c.h3_cell,
                luminarias=c.luminarias,
                paraderos=c.paraderos,
                comercios_nocturnos=c.comercios_nocturnos,
                lat=c.lat,
                lon=c.lon,
            )
        session.flush()

        for inc in incidentes:
            insertar_incidente(
                session,
                tipo=inc.tipo,
                ocurrido_en=inc.ocurrido_en,
                lat=inc.lat,
                lon=inc.lon,
                h3_cell=inc.h3_cell,
                origen=inc.origen,
                geomasking_aplicado=inc.geomasking_aplicado,
            )
        session.commit()

        conteos = conteo_por_tipo(session)
        print("==> Incidentes cargados por tipo:")
        for t, n in conteos.items():
            print(f"    {t}: {n}")
        print(f"    TOTAL: {sum(conteos.values())}")
        print(f"    celdas H3: {len(celdas)}")

    # --- Entrenamiento offline ---
    print("==> Entrenando pipeline híbrido (XGBoost/RF + Hawkes + CNN-LSTM)...")
    DIR_ARTEFACTOS.mkdir(parents=True, exist_ok=True)

    conteo_cell: dict[str, int] = defaultdict(int)
    tiempos: dict[str, list] = defaultdict(list)
    attrs = {c.h3_cell: c for c in celdas}
    for inc in incidentes:
        conteo_cell[inc.h3_cell] += 1
        tiempos[inc.h3_cell].append(inc.ocurrido_en)

    rows = []
    for cell, c in attrs.items():
        rows.append(
            {
                "h3_cell": cell,
                "luminarias": c.luminarias,
                "paraderos": c.paraderos,
                "comercios_nocturnos": c.comercios_nocturnos,
                "conteo": conteo_cell.get(cell, 0),
            }
        )
    df = pd.DataFrame(rows)
    xgb_payload = entrenar_importancias(df, semilla=args.semilla)
    guardar_xgb(xgb_payload, DIR_ARTEFACTOS / "xgboost_modelo.json")

    hawkes_params = estimar_params(tiempos)
    guardar_params(hawkes_params, DIR_ARTEFACTOS / "hawkes_params.json")
    proy_hawkes = proyectar_riesgo(hawkes_params, horizonte_dias=HORIZONTE_RIESGO_DIAS)

    # Tensor (N, T=14, F=4): conteo diario sintético + features urbanas
    cells = list(attrs.keys())
    T = 14
    F = 4
    tensor = np.zeros((len(cells), T, F), dtype=np.float32)
    for i, cell in enumerate(cells):
        c = attrs[cell]
        base = conteo_cell.get(cell, 0) / max(1, T)
        for t in range(T):
            tensor[i, t, 0] = base * (1.0 + 0.1 * np.sin(t / 2))
            tensor[i, t, 1] = c.luminarias
            tensor[i, t, 2] = c.paraderos
            tensor[i, t, 3] = c.comercios_nocturnos

    modelo, meta_cnn = entrenar_cnn_lstm(tensor, epocas=5, semilla=args.semilla)
    guardar_cnn(modelo, DIR_ARTEFACTOS / "cnn_lstm.pt")
    preds = predecir_horizonte(modelo, tensor, horizonte=HORIZONTE_RIESGO_DIAS)

    # Combinar Hawkes + CNN + importancia urbana
    importancias = xgb_payload["importancias"]
    riesgo_rows = []
    score_celda: dict[str, float] = {}
    for i, cell in enumerate(cells):
        c = attrs[cell]
        urb = (
            c.luminarias * importancias.get("luminarias", 0)
            + c.paraderos * importancias.get("paraderos", 0)
            + c.comercios_nocturnos * importancias.get("comercios_nocturnos", 0)
        )
        hawkes_serie = proy_hawkes.get(cell, [0.0] * HORIZONTE_RIESGO_DIAS)
        for d in range(HORIZONTE_RIESGO_DIAS):
            r = 0.45 * float(preds[i, d]) + 0.35 * float(hawkes_serie[d]) + 0.20 * float(urb)
            riesgo_rows.append(
                {
                    "h3_cell": cell,
                    "dia_offset": d + 1,
                    "riesgo": r,
                    "fuente_modelo": "cnn_lstm+hawkes+xgboost",
                }
            )
        score_celda[cell] = float(np.mean([row["riesgo"] for row in riesgo_rows[-HORIZONTE_RIESGO_DIAS:]]))

    # Normalizar riesgo a [0,1]
    mx = max((r["riesgo"] for r in riesgo_rows), default=1.0) or 1.0
    for r in riesgo_rows:
        r["riesgo"] = float(r["riesgo"] / mx)
    for k in score_celda:
        score_celda[k] = float(score_celda[k] / mx)

    df_riesgo = pd.DataFrame(riesgo_rows)
    df_riesgo.to_parquet(DIR_ARTEFACTOS / "riesgo_7d.parquet", index=False)

    orden = sorted(score_celda.keys(), key=lambda c: score_celda[c], reverse=True)
    pai, pei = pai_desde_ranking(orden, dict(conteo_cell), fraccion_area=0.2)
    moran, moran_p = moran_i_global({c: float(conteo_cell.get(c, 0)) for c in cells})

    metricas = {
        "pai": pai,
        "pei": pei,
        "moran_i": moran,
        "moran_p": moran_p,
        "importancias": importancias,
        "entrenado_en": datetime.now(timezone.utc).isoformat(),
        "semilla": args.semilla,
        "cnn_meta": meta_cnn,
        "xgb_backend": xgb_payload.get("backend"),
    }
    (DIR_ARTEFACTOS / "metricas.json").write_text(
        json.dumps(metricas, indent=2), encoding="utf-8"
    )

    print("==> Artefactos escritos en:", DIR_ARTEFACTOS)
    print(f"    PAI={pai:.3f}  PEI={pei:.3f}  Moran I={moran:.3f}")
    print("==> Setup demo completado.")
    print("    Siguiente: streamlit run src/app/streamlit_app.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
