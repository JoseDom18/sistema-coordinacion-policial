# Research: MVP Demostrable de Coordinación Policial

**Feature**: `001-mvp-demo-policial` | **Date**: 2026-11-27

Todas las decisiones quedan resueltas; no permanecen ítems NEEDS CLARIFICATION.

---

## 1. Contenedor espacial único

**Decision**: Un solo servicio en `docker-compose.yml` con imagen `postgis/postgis` (tag estable, p. ej. `16-3.4`), volumen nombrado, puerto `5432`, y montaje de `db/init/*.sql` en `/docker-entrypoint-initdb.d/`.

**Rationale**: Cumple la constitución (PostGIS obligatorio vía Compose) con máxima reproducibilidad y cero microservicios.

**Alternatives considered**:
- PostGIS instalado en el host → rechazado (no reproducible entre laptops).
- Imagen `postgres` + extensión manual → más frágil que `postgis/postgis`.

---

## 2. Acceso a datos: SQLAlchemy + GeoAlchemy2 + psycopg3

**Decision**: Usar `sqlalchemy` + `geoalchemy2` + `psycopg[binary]` para CRUD y geometrías WGS84 (`geometry(Point, 4326)`), con índice GiST creado en SQL de init.

**Rationale**: Tipado y mapeo geométrico claros sin ORM excesivo; `psycopg` solo también serviría, pero GeoAlchemy2 reduce errores de SRID/WKT en el MVP.

**Alternatives considered**:
- `psycopg` crudo + SQL string → viable pero más verboso para geometrías.
- GeoPandas + escritura CSV → no cumple persistencia espacial indexada GiST en demo.

---

## 3. Discretización H3

**Decision**: Resolución H3 **8** con librería `h3>=4` (API `latlng_to_cell` / `cell_to_boundary`); bbox aprox. lat `[17.92, 18.07]`, lon `[-93.00, -92.85]` (ajustable en `src/config.py`). Cada incidente se indexa a `h3_cell`; atributos urbanos viven por celda.

**Rationale**: Res 8 equilibra detalle vs. celdas manejables en CPU/PyDeck. `h3` v3 no compila en Python 3.14; v4 aporta wheels listos.

**Alternatives considered**:
- Res 7 → demasiado grueso para “olas” locales.
- Res 9 → más celdas; aceptable después si la demo lo requiere, no para v1.

---

## 4. Generador sintético reproducible

**Decision**: Semilla fija (`SEED=42`) en `generador_sintetico.py`: ~800–1500 puntos en 60 días; 2–3 focos gaussianos espacio-temporales (brotes) + ~15–25% ruido uniforme; solo tipos `homicidio_doloso`, `arma_fuego`, `robo_violento_vehiculo`. Atributos por celda: `luminarias`, `paraderos`, `comercios_nocturnos` (enteros sintéticos correlacionados débilmente con focos, **sin** demografía).

**Rationale**: Cumple FR-002–005 y SC-007; permite entrenar y ver clústeres sin APIs externas.

**Alternatives considered**:
- Descargar open data gubernamental → fuera de alcance / frágil para demo de clase.
- Solo ruido uniforme → no demuestra ST-DBSCAN ni Hawkes.

---

## 5. ST-DBSCAN

**Decision**: Implementación en Python (`scipy`/matriz de vecinos o bucle vectorizado liviano) sobre lon/lat proyectadas a metros aproximados (o haversine) + diferencia temporal en horas. Parámetros por defecto: `eps1≈300 m`, `eps2≈48 h`, `minPts=5`; expuestos como sliders en Streamlit. Etiqueta `-1` = ruido.

**Rationale**: Control interactivo exigido por la spec; no depende de PostGIS `ST_ClusterDBSCAN` (solo espacial) para la dimensión temporal.

**Alternatives considered**:
- Solo `ST_ClusterDBSCAN` en SQL → no cubre `eps2` temporal de forma natural.
- Biblioteca externa pesada → innecesaria para N≈10³.

---

## 6. Pipeline predictivo y separación train / inferencia

**Decision**:
- **Offline** (`scripts/setup_demo.py`): features por celda-día → XGBoost (importancias) → intensidad Hawkes por celda → tensores para CNN-LSTM compacta (CPU, pocas épocas) → guardar artefactos + calcular PAI/PEI/Moran's I + grilla `riesgo_7d`.
- **Online** (Streamlit): cargar artefactos; pintar capa de riesgo desde `riesgo_7d`; al denuncia nueva: geomask → INSERT → reindex H3 → ST-DBSCAN → refresh calor. **No** reentrenar CNN-LSTM ni XGBoost en la sesión de demo.

**Rationale**: Arranque rápido y demo <3 min; alineado a supuesto de la spec y principio anti-sobreingeniería.

**Alternatives considered**:
- Reentrenar en cada denuncia → rompe el cronómetro de demo y sobrecarga laptop.
- Solo XGBoost sin CNN-LSTM/Hawkes → incumple constitución y FR-009.

---

## 7. CNN-LSTM ligera (CPU)

**Decision**: Arquitectura mínima: Conv2d/Conv1d sobre grilla o secuencia de vecindarios H3 + LSTM de hidden size pequeño (p. ej. 32–64), entrenamiento ≤5–10 épocas, batch pequeño, `torch` CPU. Entrada = series de conteos/riesgo Hawkes + features urbanas normalizadas.

**Rationale**: Demostrable académicamente sin GPU; artefactos pequeños en `artefactos/`.

**Alternatives considered**:
- Modelo profundo grande → inviable en laptop de clase.
- Solo LSTM tabular → debilita el componente espacial exigido por el marco teórico.

---

## 8. Geomasking / K-anonimato espacial

**Decision**: Desplazamiento controlado: radio aleatorio uniforme en anillo `[r_min, r_max]` (p. ej. 50–150 m) con rechazo hasta caer dentro del bbox urbano; opcionalmente anclar a centroide de celda Voronoi/H3 vecina para reforzar indistinguibilidad. **Nunca** persistir coordenada original; la UI muestra solo confirmación + punto ofuscado.

**Rationale**: Cumple principio III y FR-013; implementable y testeable unitariamente (distancia mínima de desplazamiento + dentro de bbox).

**Alternatives considered**:
- Publicar punto exacto “solo en memoria” → riesgo de fuga a mapa; rechazado.
- Agregación solo a centroide H3 sin jitter → válido pero menos didáctico para “Voronoi/desplazamiento”.

---

## 9. Métricas PAI / PEI y Moran's I

**Decision**: PAI = (% de incidentes capturados en área predicha de alto riesgo) / (% del área total seleccionada). PEI = PAI relativo al PAI óptimo teórico para el mismo presupuesto de área. Moran's I global sobre conteos por celda H3 con matriz de vecindad H3 (k-ring 1). Persistir en `artefactos/metricas.json`.

**Rationale**: Exigido por constitución y FR-010; fórmulas estándar del dominio crime forecasting.

**Alternatives considered**:
- Solo accuracy/F1 puntual → no es el lenguaje del marco teórico del curso.

---

## 10. UI: Streamlit + PyDeck

**Decision**: Una sola app `src/app/streamlit_app.py` con: aviso ético permanente (`st.warning`/`st.info` fijo), checkboxes de capas, sliders ST-DBSCAN, métricas en sidebar/columnas, formulario de denuncia, mapa PyDeck (PolygonLayer H3 + Scatterplot capas).

**Rationale**: Constitución permite PyDeck o Folium; PyDeck renderiza hexágonos H3 de forma más natural.

**Alternatives considered**:
- Folium → aceptable fallback si PyDeck falla en algún entorno.
- Dash/Gradio → fuera del stack constitucional.

---

## 11. Gestión de dependencias

**Decision**: `pyproject.toml` con dependencias de runtime + grupo `dev` (`pytest`); README documenta `python -m venv .venv && pip install -e ".[dev]"` o `uv sync`. Fijar `torch` CPU en instrucciones para evitar descargas CUDA enormes.

**Rationale**: Reproducible y alineado a Python 3.11+ local-first.

**Alternatives considered**:
- Solo `requirements.txt` → también válido; preferimos `pyproject.toml` como fuente única.
