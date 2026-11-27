# Sistema de Coordinación Policial y Prevención Comunitaria (Villahermosa)

MVP **local-first** para la materia Fundamentos de Inteligencia Artificial: datos sintéticos georreferenciados, PostGIS, H3, ST-DBSCAN, XGBoost/Hawkes/CNN-LSTM, métricas PAI/PEI/Moran's I y dashboard Streamlit con simulador de denuncia anónima (geomasking obligatorio).

> **Ética:** los mapas son soporte probabilístico para decisión humana. **Nunca** órdenes policiales automatizadas.

## Requisitos

- Docker + Docker Compose
- Python 3.11+ (probado también en 3.14; usa `h3>=4`)
- Linux (probado en Arch)

## Arranque rápido

```bash
# 1) PostGIS
docker compose up -d

# 2) Entorno Python (torch CPU recomendado en laptop)
python -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -e ".[dev]"

# 3) Precarga + entrenamiento offline
python scripts/setup_demo.py --semilla 42 --reset

# 4) Pruebas
pytest tests/ -q

# 5) Panel
streamlit run src/app/streamlit_app.py
```

Demo en vivo (<3 min con panel ya abierto): capas H3 / ST-DBSCAN / riesgo → métricas → denuncia anónima → mapa actualizado.

## Estructura

```text
src/datos/       # generador sintético, PostGIS, denuncia
src/espacial/    # H3, geomasking, Moran
src/deteccion/   # ST-DBSCAN
src/prediccion/  # XGBoost, Hawkes, CNN-LSTM, PAI/PEI
src/app/         # Streamlit
scripts/setup_demo.py
db/init/01_schema.sql
artefactos/      # modelos y métricas generados
```

## Troubleshooting

| Problema | Acción |
|----------|--------|
| Streamlit no conecta BD | `docker compose up -d` y esperar healthcheck |
| Faltan artefactos | `python scripts/setup_demo.py --semilla 42` |
| Torch descarga CUDA enorme | Instalar rueda CPU: `pip install torch --index-url https://download.pytorch.org/whl/cpu` y luego `pip install -e ".[dev]"` |
| Volumen PostGIS viejo sin schema | `docker compose down -v && docker compose up -d` (borra datos) o confiar en `asegurar_schema` del setup |

## Alcance (fuera)

Apps móviles nativas, microservicios y despliegue cloud **no** forman parte de este MVP.
