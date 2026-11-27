# Quickstart de validación: MVP Coordinación Policial

**Feature**: `001-mvp-demo-policial`  
**Objetivo**: Verificar el flujo demostrable de punta a punta en una laptop Linux.

Contratos: [cli-setup-demo.md](./contracts/cli-setup-demo.md) · [panel-capas.md](./contracts/panel-capas.md) · [flujo-denuncia.md](./contracts/flujo-denuncia.md)  
Modelo de datos: [data-model.md](./data-model.md)

---

## Prerrequisitos

- Docker + Docker Compose
- Python 3.11+
- Git (rama `001-mvp-demo-policial`)

---

## Arranque (comandos mínimos)

```bash
# 1) PostGIS
docker compose up -d

# 2) Entorno Python
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
# (alternativa: uv sync --extra dev)

# 3) Precarga + entrenamiento offline
python scripts/setup_demo.py --semilla 42

# 4) Pruebas unitarias obligatorias
pytest tests/ -q

# 5) Panel
streamlit run src/app/streamlit_app.py
```

Tiempo esperado tras el paso 3: panel abre con mapas y métricas ya disponibles (sin reentrenar al iniciar).

---

## Escenarios de validación

### V1 — Precarga realista (historia P1)

1. Tras `setup_demo.py`, confirmar en logs/stdout conteo de incidentes > 0 y solo tipos de alto impacto.
2. Abrir el panel: mapa de Villahermosa visible sin pasos extra de carga.
3. Activar capa calor H3: hexágonos con densidad variable (brotes vs zonas vacías).

**Éxito**: Escenario 60 días listo; atributos urbanos presentes en celdas (ver sidebar o tooltip si aplica).

### V2 — Análisis y métricas (historia P2)

1. Activar zonas calientes; mover `eps1` / `eps2` / `minPts` y observar reclasificación clúster vs ruido.
2. Activar riesgo predictivo (7 días) desde artefactos.
3. Verificar PAI, PEI, Moran's I e importancias visibles.
4. Confirmar aviso ético permanente en pantalla.

**Éxito**: Capas conmutables + métricas auditables + aviso visible sin explicación oral.

### V3 — Denuncia anónima y refresco (historia P3)

1. Enviar denuncia válida (tipo alto impacto, punto dentro de Villahermosa, fecha razonable).
2. Debe aparecer confirmación de geomasking **antes/al** confirmar persistencia.
3. Calor H3 y ST-DBSCAN se actualizan en la misma sesión.
4. El punto en mapa no coincide con la coordenada exacta tecleada (desplazamiento controlado).

**Éxito**: Privacidad espacial demostrable + impacto visual inmediato sin reiniciar Streamlit.

### V4 — Cronómetro de demo (<3 min)

Con panel ya abierto (pasos 1–5 hechos de antemano):

1. Mostrar capas y métricas.
2. Registrar una denuncia con confirmación de protección.
3. Mostrar mapa actualizado.

**Éxito**: Flujo completo cronometrado bajo 3 minutos (SC-002).

### V5 — Pruebas automatizadas

```bash
pytest tests/test_geomasking.py tests/test_h3_indexacion.py tests/test_metricas_pai_pei.py -q
```

**Éxito**: 100% pass (SC-005 / FR-016).

---

## Fallos esperados (regresión negativa)

| Acción | Resultado esperado |
|--------|--------------------|
| Streamlit sin Docker | Error claro pidiendo `docker compose up -d` |
| Denuncia fuera de bbox | Rechazo; sin INSERT |
| Tipo no catalogado | No disponible o rechazado |
| ST-DBSCAN extremo sin clústeres | Mensaje “sin zonas calientes / todo ruido” |

---

## Fuera de esta guía

Implementación interna de modelos, migraciones detalladas y suite completa → fase `/speckit-tasks` e implementación.
