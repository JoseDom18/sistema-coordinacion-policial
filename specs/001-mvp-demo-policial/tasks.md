---
description: "Lista de tareas de implementación — MVP demo policial Villahermosa"
---

# Tasks: MVP Demostrable de Coordinación Policial (Villahermosa)

**Input**: Design documents from `/specs/001-mvp-demo-policial/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Incluidos — la spec (FR-016) y la constitución exigen pruebas unitarias de geomasking, H3 y PAI/PEI.

**Organization**: Tareas agrupadas por historia de usuario para implementación y prueba independiente.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Puede ejecutarse en paralelo (archivos distintos, sin dependencias pendientes)
- **[Story]**: Historia de usuario (US1, US2, US3)
- Cada descripción incluye rutas de archivo exactas

## Path Conventions

Monolito en raíz del repo: `src/`, `tests/`, `scripts/`, `db/`, `artefactos/` (según plan.md).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Inicializar estructura del proyecto y dependencias

- [x] T001 Crear árbol de directorios y paquetes vacíos según plan.md: `src/{datos,espacial,deteccion,prediccion,app}/`, `tests/`, `scripts/`, `db/init/`, `artefactos/` con `__init__.py` donde corresponda
- [x] T002 Definir proyecto Python 3.11+ y dependencias (`h3`, `scikit-learn`, `xgboost`, `torch`, `shapely`, `scipy`, `sqlalchemy`, `geoalchemy2`, `psycopg`, `streamlit`, `pydeck`, `pandas`, `numpy`, `pytest`) en `pyproject.toml`
- [x] T003 [P] Escribir `docker-compose.yml` con una sola instancia `postgis/postgis`, volumen, puerto 5432 y montaje de `db/init/`
- [x] T004 [P] Añadir `.gitignore` (`.venv/`, `artefactos/*` generados, `__pycache__/`, `.env`) y stub `artefactos/.gitkeep` en la raíz del repo
- [x] T005 [P] Redactar esqueleto de arranque mínimo en `README.md` (compose → install → setup_demo → pytest → streamlit) alineado a `specs/001-mvp-demo-policial/quickstart.md`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Infraestructura compartida que BLOQUEA todas las historias

**⚠️ CRITICAL**: No iniciar trabajo de US1–US3 hasta completar esta fase

- [x] T006 Implementar constantes de demo (bbox Villahermosa, H3 res 8, semilla, DSN/`DATABASE_URL`, catálogo de tipos de alto impacto) en `src/config.py`
- [x] T007 Crear schema PostGIS en `db/init/01_schema.sql`: extensión PostGIS; tabla `incidentes` con campos canónicos de data-model.md `Incidente` (`id`, `tipo`, `ocurrido_en`, `geom`, `h3_cell`, `origen`, `geomasking_aplicado`, `creado_en`); tabla `celdas_urbanas` con data-model.md `Celda urbana` (`h3_cell`, `luminarias`, `paraderos`, `comercios_nocturnos`, `centroide`); índice GiST sobre `Incidente.geom` e índices B-tree en `ocurrido_en`, `h3_cell`, `tipo`
- [x] T008 Implementar modelos SQLAlchemy/GeoAlchemy2 y repositorio CRUD básico (conexión, session, insert/list por bbox y ventana temporal) en `src/datos/repositorio.py`, respetando constraints de data-model.md `Incidente.tipo`, `Incidente.geom`, `Incidente.origen`, `Incidente.geomasking_aplicado` y `Celda urbana.*`
- [x] T009 [P] Implementar indexación H3 (lat/lon → cell res 8, cell → boundary/centroide) en `src/espacial/h3_indexacion.py`
- [x] T010 [P] Implementar geomasking con desplazamiento controlado + clip a bbox (sin persistir coordenada original) en `src/espacial/geomasking.py`
- [x] T011 [P] Escribir pruebas unitarias de geomasking (desplazamiento mínimo y punto ofuscado dentro de bbox) en `tests/test_geomasking.py`
- [x] T012 [P] Escribir pruebas unitarias de indexación H3 (estabilidad res 8, round-trip cell) en `tests/test_h3_indexacion.py`

**Checkpoint**: Fundación lista — se puede implementar por historia

---

## Phase 3: User Story 1 — Precarga de escenario realista de Villahermosa (Priority: P1) 🎯 MVP

**Goal**: Levantar PostGIS, generar incidentes sintéticos 60 días (solo alto impacto, brotes + ruido) con atributos urbanos por celda H3, y dejar datos listos para visualización vía `scripts/setup_demo.py` (parte datos; entrenamiento completo puede quedar stubeado hasta US2).

**Independent Test**: `docker compose up -d` + `python scripts/setup_demo.py --semilla 42` produce incidentes solo de alto impacto en bbox Villahermosa (últimos 60 días) con brotes y ruido, más celdas con atributos urbanos; consultables vía repositorio.

**Contract**: `contracts/cli-setup-demo.md` (precondiciones/postcondiciones de precarga)

### Tests for User Story 1

> Escribir primero; deben fallar hasta implementar el generador/setup de datos

- [x] T013 [P] [US1] Añadir aserciones de precarga (tipos permitidos, bbox, ventana 60 días) reutilizables desde tests o helpers en `tests/test_generador_sintetico.py`

### Implementation for User Story 1

- [x] T014 [US1] Implementar generador sintético reproducible (semilla fija, focos gaussianos + ruido, solo alto impacto) en `src/datos/generador_sintetico.py` produciendo registros conformes a data-model.md `Incidente.tipo`, `Incidente.ocurrido_en`, `Incidente.geom`, `Incidente.origen`=`sintetico`, `Incidente.geomasking_aplicado` y data-model.md `Celda urbana.luminarias|paraderos|comercios_nocturnos` (≥0, sin demografía)
- [x] T015 [US1] Asignar `Incidente.h3_cell` (data-model.md) vía `src/espacial/h3_indexacion.py` al materializar incidentes y celdas en el flujo de precarga dentro de `src/datos/generador_sintetico.py` / `src/datos/repositorio.py`
- [x] T016 [US1] Implementar CLI `scripts/setup_demo.py` según `contracts/cli-setup-demo.md`: flags `--semilla`/`--reset`, espera PostGIS, truncate opcional, inserta incidentes y celdas; por ahora puede omitir o stubear entrenamiento dejando mensaje claro si faltan módulos de predicción
- [x] T017 [US1] Validar en `scripts/setup_demo.py` rechazo de tipos fuera de catálogo y puntos fuera de bbox al insertar (data-model.md `Incidente.tipo`, `Incidente.geom`)
- [x] T018 [US1] Documentar en stdout de `scripts/setup_demo.py` conteos por tipo y ruta de datos cargados (contrato cli-setup-demo postcondiciones 2–3)

**Checkpoint**: US1 demostrable — escenario sintético en PostGIS sin panel completo

---

## Phase 4: User Story 2 — Panel policial de análisis y predicción (Priority: P2)

**Goal**: Pipeline offline XGBoost + Hawkes + CNN-LSTM con artefactos (PAI, PEI, Moran's I, riesgo 7d) y dashboard Streamlit con capas conmutables H3 / ST-DBSCAN / riesgo + métricas + aviso ético.

**Independent Test**: Con datos de US1 y artefactos generados, `streamlit run src/app/streamlit_app.py` muestra mapa Villahermosa, capas conmutables, sliders ST-DBSCAN, métricas auditables y aviso permanente de soporte humano.

**Contracts**: `contracts/panel-capas.md`, extensión train de `contracts/cli-setup-demo.md`

### Tests for User Story 2

- [x] T019 [P] [US2] Escribir pruebas unitarias de cálculo PAI/PEI en `tests/test_metricas_pai_pei.py` contra casos sintéticos controlados

### Implementation for User Story 2

- [x] T020 [P] [US2] Implementar ST-DBSCAN (eps1, eps2, minPts; etiqueta `-1` = ruido) en `src/deteccion/st_dbscan.py` alineado a entidad derivada data-model.md `Zona caliente` (`cluster_id`, parámetros)
- [x] T021 [P] [US2] Implementar Moran's I global sobre conteos por celda H3 en `src/espacial/moran.py` para poblar data-model.md métricas `moran_i` (y opcional `moran_p`)
- [x] T022 [P] [US2] Implementar PAI/PEI en `src/prediccion/metricas.py` (campos data-model.md `pai`, `pei`)
- [x] T023 [P] [US2] Implementar entrenamiento/inferencia de importancias urbanas con XGBoost (features solo luminarias/paraderos/comercios_nocturnos) en `src/prediccion/xgboost_modelo.py`
- [x] T024 [P] [US2] Implementar proceso Hawkes de contagio espaciotemporal por celda en `src/prediccion/hawkes.py`
- [x] T025 [US2] Implementar CNN-LSTM compacta CPU (train + save/load) en `src/prediccion/cnn_lstm.py` y serializar `artefactos/cnn_lstm.pt`
- [x] T026 [US2] Extender `scripts/setup_demo.py` para entrenar XGBoost+Hawkes+CNN-LSTM, escribir `artefactos/{xgboost_modelo,hawkes_params,cnn_lstm.pt,metricas.json,riesgo_7d.*}` respetando data-model.md `Pronóstico de riesgo` (`h3_cell`, `dia_offset` 1..7, `riesgo`, `fuente_modelo`) y data-model.md métricas (`pai`, `pei`, `moran_i`, `importancias`, `entrenado_en`, `semilla`)
- [x] T027 [US2] Crear app Streamlit base con aviso ético permanente y manejo de error si BD/artefactos faltan en `src/app/streamlit_app.py` (contrato panel-capas arranque)
- [x] T028 [US2] Añadir mapa PyDeck y toggle de capa calor H3 (agregación por `Incidente.h3_cell`) en `src/app/streamlit_app.py`
- [x] T029 [US2] Añadir capa zonas calientes + sliders eps1/eps2/minPts llamando `src/deteccion/st_dbscan.py` en `src/app/streamlit_app.py`, con mensaje explícito si todo es ruido
- [x] T030 [US2] Añadir capa riesgo predictivo 7d cargando artefactos (sin reentrenar) y panel de métricas PAI/PEI/Moran/importancias en `src/app/streamlit_app.py`

**Checkpoint**: US1 + US2 — demo analítica completa con modelos precargados

---

## Phase 5: User Story 3 — Simulador de denuncia anónima con privacidad espacial (Priority: P3)

**Goal**: Formulario de denuncia de alto impacto que aplica geomasking antes de persistir, confirma protección al usuario y refresca H3 + ST-DBSCAN + calor en la misma sesión sin reentrenar CNN-LSTM.

**Independent Test**: Enviar denuncia válida → confirmación de geomasking → incidente ofuscado en PostGIS (`origen=denuncia_anonima`, `geomasking_aplicado=true`) → mapa calor y zonas calientes actualizados; coordenada original no consultable.

**Contract**: `contracts/flujo-denuncia.md`

### Tests for User Story 3

- [x] T031 [P] [US3] Extender `tests/test_geomasking.py` con caso borde cerca del bbox (punto ofuscado permanece dentro) alineado a data-model.md `Incidente.geom`

### Implementation for User Story 3

- [x] T032 [US3] Implementar servicio/orquestador de denuncia que ejecute la secuencia obligatoria de `contracts/flujo-denuncia.md` (validar → geomask → H3 → insert con data-model.md `Incidente.origen`=`denuncia_anonima` y `Incidente.geomasking_aplicado`=`true` → invalidar caches) en `src/datos/repositorio.py` y/o módulo dedicado `src/datos/denuncia.py`
- [x] T033 [US3] Validar entrada de denuncia: catálogo `Incidente.tipo`, bbox `Incidente.geom`, ventana temporal `Incidente.ocurrido_en` (data-model.md) rechazando fuera de alcance en `src/datos/denuncia.py`
- [x] T034 [US3] Añadir formulario Streamlit (tipo, coordenadas o zona, fecha/hora) y mensajes de éxito/error según contrato en `src/app/streamlit_app.py`
- [x] T035 [US3] Tras INSERT exitoso, refrescar agregación H3 y ST-DBSCAN en la misma sesión Streamlit sin llamar a entrenamiento CNN-LSTM/XGBoost en `src/app/streamlit_app.py`
- [x] T036 [US3] Garantizar que la UI solo muestra punto/celda ofuscados y confirmación explícita de protección espacial (nunca lat/lon originales) en `src/app/streamlit_app.py`

**Checkpoint**: Flujo demo completo P1→P3 en <3 minutos con panel ya abierto

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Cierre de calidad, documentación y validación quickstart

- [x] T037 [P] Completar `README.md` con troubleshooting (PostGIS down, artefactos faltantes, torch CPU) y referencia ética (soporte humano, no órdenes automatizadas)
- [x] T038 Verificar que `pytest tests/test_geomasking.py tests/test_h3_indexacion.py tests/test_metricas_pai_pei.py -q` pasa al 100%
- [x] T039 Ejecutar validación manual según `specs/001-mvp-demo-policial/quickstart.md` escenarios V1–V5 y anotar desviaciones si las hay
- [x] T040 [P] Añadir tipado estático coherente (anotaciones) en módulos de dominio tocados bajo `src/espacial/`, `src/deteccion/`, `src/prediccion/` y `src/datos/`
- [x] T041 Revisar que no existan features demográficas/socioeconómicas ni reentrenamiento en caliente en el flujo de denuncia (constitución III + plan)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Sin dependencias — empezar de inmediato
- **Foundational (Phase 2)**: Depende de Setup — BLOQUEA todas las historias
- **US1 (Phase 3)**: Depende de Foundational — MVP de datos
- **US2 (Phase 4)**: Depende de Foundational; en la práctica usa datos de US1 para entrenar/visualizar
- **US3 (Phase 5)**: Depende de Foundational + panel US2 para refresco visual; geomasking/repositorio pueden avanzar en paralelo tras Phase 2
- **Polish (Phase 6)**: Depende de las historias que se quieran entregar

### User Story Dependencies

- **US1 (P1)**: Tras Phase 2 — no depende de US2/US3
- **US2 (P2)**: Tras Phase 2 — necesita incidentes/celdas (US1) para métricas/mapas reales
- **US3 (P3)**: Tras Phase 2 — integración UI asume mapa US2; el orquestador de denuncia puede desarrollarse en paralelo tras T008–T010

### Within Each User Story

- Tests marcados primero → fallan → implementación
- Generador/repositorio antes de CLI setup
- Modelos de predicción antes de extender setup_demo y capas de riesgo
- Formulario denuncia después del orquestador de dominio

### Parallel Opportunities

- T003, T004, T005 en paralelo (Phase 1)
- T009, T010, T011, T012 en paralelo tras T006–T008 (Phase 2)
- T020–T024 en paralelo (módulos predicción/detección/espacial distintos)
- T019 y T031 en paralelo a implementación de sus módulos
- Tras Phase 2: un desarrollador en US1 mientras otro esqueleta ST-DBSCAN/métricas (US2) en archivos distintos

---

## Parallel Example: User Story 1

```bash
# Tras Phase 2:
Task: "T013 [P] [US1] tests/test_generador_sintetico.py"
# Luego secuencial:
Task: "T014 [US1] src/datos/generador_sintetico.py"
Task: "T015 [US1] asignación H3 en generador/repositorio"
Task: "T016–T018 [US1] scripts/setup_demo.py"
```

## Parallel Example: User Story 2

```bash
# En paralelo (archivos distintos):
Task: "T020 src/deteccion/st_dbscan.py"
Task: "T021 src/espacial/moran.py"
Task: "T022 src/prediccion/metricas.py"
Task: "T023 src/prediccion/xgboost_modelo.py"
Task: "T024 src/prediccion/hawkes.py"
Task: "T019 tests/test_metricas_pai_pei.py"
# Luego:
Task: "T025 cnn_lstm.py → T026 setup_demo train → T027–T030 Streamlit capas"
```

## Parallel Example: User Story 3

```bash
Task: "T031 [P] tests/test_geomasking.py (borde bbox)"
Task: "T032–T033 src/datos/denuncia.py"
Task: "T034–T036 src/app/streamlit_app.py formulario + refresh"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Completar Phase 1 + Phase 2
2. Completar Phase 3 (US1)
3. **STOP y VALIDAR**: `setup_demo.py` carga escenario consultable
4. Demo parcial de datos si se requiere checkpoint académico temprano

### Incremental Delivery

1. Setup + Foundational → base lista
2. US1 → escenario sintético en PostGIS
3. US2 → entrenamiento + panel analítico (demo de IA)
4. US3 → denuncia anónima + refresco en vivo (demo completa <3 min)
5. Polish → README + pytest verde + quickstart V1–V5

### Parallel Team Strategy

1. Equipo cierra Phase 1–2 junto
2. Dev A: US1 (generador + setup datos)
3. Dev B: US2 módulos `deteccion`/`prediccion`/`espacial/moran`
4. Dev C: esqueleto Streamlit + luego US3 formulario
5. Integrar en `setup_demo.py` y `streamlit_app.py` al final de cada historia

---

## Notes

- [P] = archivos distintos sin dependencia pendiente
- Etiquetas [US1]/[US2]/[US3] trazan a spec.md P1/P2/P3
- Citas a data-model.md `Entity.field` son la fuente canónica de constraints; no duplicar reglas salvo que la tarea las estreche
- Commit por tarea o grupo lógico
- Evitar reentrenamiento CNN-LSTM en el flujo de denuncia (plan + contratos)
- Código, comentarios y docs de desarrollo en español (constitución IV)
