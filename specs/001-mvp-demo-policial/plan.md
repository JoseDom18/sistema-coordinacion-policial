# Implementation Plan: MVP Demostrable de Coordinación Policial (Villahermosa)

**Branch**: `001-mvp-demo-policial` | **Date**: 2026-11-27 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-mvp-demo-policial/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Implementar un MVP local demostrable en <3 minutos de flujo en vivo: PostGIS vía Docker Compose, datos sintéticos georreferenciados de Villahermosa (60 días, solo alto impacto), pipeline de entrenamiento offline (XGBoost + Hawkes + CNN-LSTM ligera) con artefactos en disco, y dashboard Streamlit con capas H3 / ST-DBSCAN / riesgo predictivo más simulador de denuncia anónima con geomasking obligatorio antes de persistir. Tras cada denuncia se refrescan H3 + ST-DBSCAN + calor **sin** reentrenar la red neuronal.

## Technical Context

**Language/Version**: Python 3.11+ (tipado estático en módulos de dominio; entorno `venv` o `uv`)

**Primary Dependencies**: `h3`, `scikit-learn`, `xgboost`, `torch` (CPU), `shapely`, `scipy`, `sqlalchemy` + `geoalchemy2` + `psycopg` (v3), `streamlit`, `pydeck`, `pandas`, `numpy`, `pytest`

**Storage**: PostgreSQL + PostGIS (`postgis/postgis` en Docker Compose, una sola instancia) con índice GiST; artefactos de modelo/métricas en `artefactos/` (disco local)

**Testing**: pytest — unitarias mínimas para geomasking, indexación H3 y PAI/PEI

**Target Platform**: Laptop Linux local (CPU; sin GPU obligatoria)

**Project Type**: Aplicación monolítica local (scripts CLI + dashboard Streamlit + PostGIS)

**Performance Goals**: Arranque del panel con modelos precargados en segundos; demo completa (mapas + métricas + denuncia + refresco) en <3 minutos; ST-DBSCAN interactivo sobre ~10²–10³ puntos en tiempo interactivo (<2 s típico)

**Constraints**: Sin apps móviles, sin microservicios, sin cloud; un solo `docker-compose.yml`; sin variables demográficas/socioeconómicas; geomasking antes de cualquier persistencia/visualización de denuncias; código y docs en español; CNN-LSTM compacta viable en CPU

**Scale/Scope**: ~500–2000 incidentes sintéticos / 60 días; un mapa urbano (Villahermosa); un panel Streamlit; horizonte predictivo 7 días; H3 resolución 8

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principio | Estado | Evidencia en el plan |
|-----------|--------|----------------------|
| I. Stack local-first (Python 3.11+, PostGIS vía Compose, H3/ST-DBSCAN/XGBoost/CNN-LSTM/Moran/PAI·PEI, Streamlit+mapas) | PASS | Technical Context + Project Structure + research.md |
| II. Anti-sobreingeniería (mínimo de comandos; sin móvil/microservicios/cloud; datos sintéticos Villahermosa) | PASS | Un Compose, un script `setup_demo`, un `streamlit run`; sin APIs externas |
| III. Ética/privacidad (geomasking antes de guardar/mostrar; solo alto impacto; soporte humano, no órdenes) | PASS | Flujo denuncia → geomasking → PostGIS; features urbanas acotadas; aviso UI obligatorio |
| IV. Modularidad + español + tests geomasking/H3/PAI·PEI | PASS | Árbol `src/{datos,espacial,deteccion,prediccion,app}` + `tests/` |

**Post-design re-check (Phase 1)**: PASS — data-model, contracts y quickstart no introducen servicios extra, cloud ni features prohibidas; contratos de denuncia exigen geomasking previo; predicción carga artefactos sin reentrenar en caliente.

## Project Structure

### Documentation (this feature)

```text
specs/001-mvp-demo-policial/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── cli-setup-demo.md
│   ├── flujo-denuncia.md
│   └── panel-capas.md
└── tasks.md             # Phase 2 (/speckit-tasks) — NO creado aquí
```

### Source Code (repository root)

```text
docker-compose.yml
db/
└── init/
    └── 01_schema.sql          # extensiones PostGIS, tablas, índice GiST
pyproject.toml                 # o requirements.txt equivalente
README.md
artefactos/                    # modelos, métricas, predicción 7d (generado por setup)
├── xgboost_modelo.json
├── hawkes_params.json
├── cnn_lstm.pt
├── metricas.json              # PAI, PEI, Moran'I, feature importances
└── riesgo_7d.parquet          # riesgo por celda H3
scripts/
└── setup_demo.py              # tablas + sintéticos + entrenamiento + artefactos
src/
├── __init__.py
├── config.py                  # bbox Villahermosa, H3 res, semilla, DSN
├── datos/
│   ├── __init__.py
│   ├── generador_sintetico.py
│   └── repositorio.py         # acceso PostGIS (SQLAlchemy/GeoAlchemy2)
├── espacial/
│   ├── __init__.py
│   ├── h3_indexacion.py
│   ├── geomasking.py          # Voronoi / desplazamiento controlado + clip bbox
│   └── moran.py
├── deteccion/
│   ├── __init__.py
│   └── st_dbscan.py
├── prediccion/
│   ├── __init__.py
│   ├── xgboost_modelo.py
│   ├── hawkes.py
│   ├── cnn_lstm.py
│   └── metricas.py            # PAI, PEI
└── app/
    ├── __init__.py
    └── streamlit_app.py       # panel + simulador denuncia
tests/
├── test_geomasking.py
├── test_h3_indexacion.py
└── test_metricas_pai_pei.py
```

**Structure Decision**: Monolito Python modular en la raíz del repo (opción single-project), alineado a la constitución: `datos`, `espacial`, `deteccion`, `prediccion`, `app`. Infraestructura mínima con un único servicio Compose y un script de preparación offline.

## Complexity Tracking

> Sin violaciones constitucionales que justificar. Tabla vacía a propósito.
