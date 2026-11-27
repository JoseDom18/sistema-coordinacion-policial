# Contract: Flujo de denuncia anónima (UI → dominio → PostGIS)

**Consumidor**: `src/app/streamlit_app.py`  
**Productor**: `src/espacial/geomasking.py` + `src/datos/repositorio.py`

## Entrada (formulario)

| Campo | Tipo | Obligatorio | Validación |
|-------|------|-------------|------------|
| `tipo` | enum | sí | Solo alto impacto |
| `lat`, `lon` **o** `zona` | float/float o catálogo | sí | Resuelve a punto WGS84 dentro de bbox |
| `ocurrido_en` | datetime | sí | No futuro lejano; dentro de ventana razonable |

## Secuencia obligatoria (orden innegociable)

```text
1. validar_entrada(entrada) -> PuntoOriginal | ErrorValidacion
2. geomask(PuntoOriginal) -> PuntoOfuscado
   - descartar PuntoOriginal de memoria de persistencia
3. asignar_h3(PuntoOfuscado) -> h3_cell
4. insertar_incidente(PuntoOfuscado, tipo, ocurrido_en,
                      origen="denuncia_anonima",
                      geomasking_aplicado=True)
5. invalidar_cache_capas()  # calor H3 + ST-DBSCAN
6. respuesta_ui(confirmacion_privacidad, punto_ofuscado_para_mapa)
```

## Salida UI (éxito)

- Mensaje **explícito**: la ubicación exacta fue protegida (K-anonimato / geomasking) antes de guardarse.
- El mapa muestra únicamente el punto/celda ofuscados.
- Capas de calor y zonas calientes reflejan el nuevo incidente sin reiniciar la app.

## Salida UI (error)

- Fuera de Villahermosa / tipo inválido / fecha inválida → no INSERT; mensaje accionable.
- Fallo de BD → mensaje que remite al arranque local; no afirmar que se guardó.

## Prohibiciones

- Persistir o loguear coordenadas originales.
- Reentrenar CNN-LSTM/XGBoost como parte de este flujo.
- Aceptar infracciones menores u otros tipos de delito.
