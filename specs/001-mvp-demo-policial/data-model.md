# Data Model: MVP Demostrable de Coordinación Policial

**Feature**: `001-mvp-demo-policial` | **Date**: 2026-11-27

SRID por defecto: **EPSG:4326**. Geometrías de incidente: `Point`.

---

## Entidades persistentes (PostGIS)

### Incidente

Evento de alto impacto georreferenciado (sintético o denuncia simulada).

| Campo | Tipo | Reglas |
|-------|------|--------|
| `id` | UUID / BIGSERIAL | PK |
| `tipo` | ENUM/TEXT | MUST ∈ {`homicidio_doloso`, `arma_fuego`, `robo_violento_vehiculo`} |
| `ocurrido_en` | TIMESTAMPTZ | Dentro de ventana válida (precarga: últimos 60 días; denuncia: no futuro >1 h, no anterior a ventana −60 d sin aviso) |
| `geom` | geometry(Point,4326) | MUST estar dentro del bbox urbano de Villahermosa; para denuncias es **siempre** la coordenada ofuscada |
| `h3_cell` | TEXT | Índice H3 res 8 derivado de `geom` |
| `origen` | TEXT | `sintetico` \| `denuncia_anonima` |
| `geomasking_aplicado` | BOOLEAN | `true` obligatorio si `origen=denuncia_anonima` |
| `creado_en` | TIMESTAMPTZ | Default `now()` |

**Índices**: GiST sobre `geom`; B-tree sobre `ocurrido_en`, `h3_cell`, `tipo`.

**Validación**: Rechazar tipos fuera del catálogo; rechazar puntos fuera de bbox; denuncias sin `geomasking_aplicado=true` no se insertan.

---

### Celda urbana (H3)

Atributos del entorno físico por hexágono (sin demografía).

| Campo | Tipo | Reglas |
|-------|------|--------|
| `h3_cell` | TEXT | PK, resolución 8 |
| `luminarias` | INTEGER | ≥ 0 |
| `paraderos` | INTEGER | ≥ 0 |
| `comercios_nocturnos` | INTEGER | ≥ 0 |
| `centroide` | geometry(Point,4326) | Opcional cache; derivable de H3 |

**Relación**: Un `Incidente.h3_cell` → una `Celda urbana`.

---

## Entidades derivadas / en memoria o artefacto

### Zona caliente (ST-DBSCAN)

No requiere tabla persistente en el MVP; se calcula al vuelo.

| Campo | Tipo | Notas |
|-------|------|-------|
| `cluster_id` | INT | `-1` = ruido |
| `incidente_ids` | lista | Miembros del clúster |
| `parametros` | eps1, eps2, minPts | Los del panel en esa sesión |

**Transición**: Cambio de sliders o nueva denuncia → recalcular etiquetas → refrescar capa.

---

### Pronóstico de riesgo (7 días)

Persistido en disco tras `setup_demo` (`artefactos/riesgo_7d.parquet` o JSON).

| Campo | Tipo | Notas |
|-------|------|-------|
| `h3_cell` | TEXT | Clave |
| `dia_offset` | INT | 1..7 |
| `riesgo` | FLOAT | [0, 1] o score normalizado |
| `fuente_modelo` | TEXT | Identificador de artefacto CNN-LSTM + Hawkes |

**Regla MVP**: No se regenera automáticamente al insertar una denuncia; la capa predictiva usa el último artefacto de entrenamiento.

---

### Métricas de evaluación

Archivo `artefactos/metricas.json`:

| Campo | Descripción |
|-------|-------------|
| `pai` | Prediction Accuracy Index |
| `pei` | Prediction Efficiency Index |
| `moran_i` | Moran's I global |
| `moran_p` | p-valor aproximado (opcional) |
| `importancias` | Mapa variable urbana → peso XGBoost |
| `entrenado_en` | Timestamp ISO |
| `semilla` | Semilla de datos |

---

### Denuncia anónima (entrada de UI, no tabla aparte)

Flujo de datos transitorio:

1. Entrada usuario: `tipo`, `lat/lon` o zona→coordenada, `ocurrido_en`.
2. Validación de catálogo + bbox + tiempo.
3. `geom_ofuscada = geomasking(geom_original)` — **descartar** `geom_original`.
4. Persistencia como `Incidente` con `origen=denuncia_anonima`, `geomasking_aplicado=true`.
5. Recalcular `h3_cell`, refrescar agregados y ST-DBSCAN.

**Invariante**: Tras el paso 3, la coordenada original no se escribe en logs, sesión ni base de datos.

---

## Diagrama de relaciones (textual)

```text
CeldaUrbana (1) ──< (N) Incidente
Incidente (N) ──agregación H3──> Capas mapa (calor)
Incidente (N) ──ST-DBSCAN──> ZonaCaliente (derivada)
CeldaUrbana + series Incidente ──train offline──> Artefactos (riesgo_7d, metricas, modelos)
```

---

## Estados relevantes

| Objeto | Estados | Transiciones |
|--------|---------|--------------|
| Entorno demo | vacío → preparado | `docker compose up` + `setup_demo.py` |
| Incidente denuncia | borrador UI → ofuscado → persistido → visible en mapa | geomasking obligatorio antes de persistido |
| Capa ST-DBSCAN | parámetros → etiquetas | slider change / nueva denuncia |
| Capa riesgo | artefactos cargados \| no disponibles | solo carga en arranque Streamlit |
