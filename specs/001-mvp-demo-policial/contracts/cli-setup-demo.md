# Contract: CLI `scripts/setup_demo.py`

**Consumidor**: Operador de demo / README  
**Productor**: Script de preparación offline

## Invocación

```bash
python scripts/setup_demo.py [--semilla 42] [--reset]
```

| Flag | Default | Semántica |
|------|---------|-----------|
| `--semilla` | `42` | Semilla reproducible del generador y splits |
| `--reset` | off | Trunca tablas de incidentes/celdas antes de regenerar |

## Precondiciones

1. `docker compose up -d` con PostGIS saludable.
2. Variables/DSN alcanzable (p. ej. `DATABASE_URL=postgresql+psycopg://...` o defaults en `src/config.py`).
3. Dependencias Python instaladas (`pyproject.toml`).

## Postcondiciones (éxito, exit code 0)

1. Tablas `incidentes` y `celdas_urbanas` existen (o se crean si el init SQL no bastó).
2. Incidentes sintéticos insertados: solo tipos de alto impacto, dentro de bbox Villahermosa, ventana 60 días, con brotes + ruido.
3. Celdas H3 res 8 con `luminarias`, `paraderos`, `comercios_nocturnos`.
4. Artefactos escritos bajo `artefactos/`:
   - modelo XGBoost
   - parámetros Hawkes
   - pesos CNN-LSTM
   - `metricas.json` (PAI, PEI, Moran's I, importancias)
   - `riesgo_7d.*` (riesgo por celda y día 1..7)
5. Stdout resume conteos y rutas de artefactos.

## Errores (exit code ≠ 0)

| Condición | Mensaje orientativo |
|-----------|---------------------|
| PostGIS no reachable | Indicar `docker compose up -d` y reintentar |
| Fallo de entrenamiento | No sobrescribir artefactos previos a medias; fallar limpio |
| Bbox/semilla inválidos | Validación de argumentos |

## No garantiza

- Reentrenamiento durante `streamlit run`.
- Publicación a cloud o APIs externas.
