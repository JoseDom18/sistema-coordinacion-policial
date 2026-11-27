# Contract: Panel policial — capas y métricas

**Consumidor**: Demostrador / evaluador académico  
**Productor**: `src/app/streamlit_app.py` + módulos `espacial`, `deteccion`, `prediccion`

## Arranque

```bash
streamlit run src/app/streamlit_app.py
```

Precondiciones: PostGIS arriba, `setup_demo.py` ejecutado, `artefactos/` presente.

Si faltan artefactos o BD: mostrar error claro (no mapa vacío “válido”).

## Elementos UI obligatorios

| Elemento | Comportamiento |
|----------|----------------|
| Aviso ético | Visible de forma permanente: soporte probabilístico a decisión humana; nunca órdenes automatizadas |
| Mapa base | Área urbana Villahermosa, interactivo |
| Toggle capa calor H3 | Agrega incidentes por celda H3 res 8 |
| Toggle zonas calientes | ST-DBSCAN; color distinto para clúster vs ruido (`-1`) |
| Controles ST-DBSCAN | `eps1` (distancia), `eps2` (tiempo), `minPts`; al cambiar → recalcular |
| Toggle riesgo predictivo | Lee `artefactos/riesgo_7d.*` (horizonte 7 días); no reentrena |
| Panel métricas | PAI, PEI, Moran's I, top importancias XGBoost desde `metricas.json` |
| Simulador denuncia | Cumple [flujo-denuncia.md](./flujo-denuncia.md) |

## Semántica de capas

- Capas independientes y conmutables (cualquier combinación on/off).
- Tras denuncia exitosa: calor H3 + ST-DBSCAN se refrescan en la misma sesión; riesgo predictivo puede permanecer en el artefacto precargado.
- Si ST-DBSCAN no encuentra clústeres: mensaje “sin zonas calientes / todo ruido”, sin excepción no manejada.

## Fuera de contrato

- Autenticación de usuarios.
- Exportación a sistemas policiales productivos.
- Edición manual de incidentes históricos.
