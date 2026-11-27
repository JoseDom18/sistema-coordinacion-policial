"""Dashboard Streamlit: panel policial + simulador de denuncia anónima."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pydeck as pdk
import streamlit as st

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from src.config import (  # noqa: E402
    BBOX_VILLAHERMOSA,
    DIR_ARTEFACTOS,
    TIPOS_ALTO_IMPACTO,
    ZONAS_NOMBRADAS,
)
from src.datos.denuncia import (  # noqa: E402
    ErrorValidacionDenuncia,
    registrar_denuncia_anonima,
)
from src.datos.repositorio import (  # noqa: E402
    crear_session_factory,
    esperar_postgis,
    listar_celdas,
    listar_incidentes,
)
from src.deteccion.st_dbscan import PuntoST, st_dbscan  # noqa: E402
from src.espacial.h3_indexacion import h3_boundary_lonlat  # noqa: E402

st.set_page_config(
    page_title="Coordinación Policial — Villahermosa (MVP)",
    layout="wide",
)


def _cargar_metricas() -> dict | None:
    ruta = DIR_ARTEFACTOS / "metricas.json"
    if not ruta.exists():
        return None
    return json.loads(ruta.read_text(encoding="utf-8"))


def _cargar_riesgo() -> pd.DataFrame | None:
    ruta = DIR_ARTEFACTOS / "riesgo_7d.parquet"
    if not ruta.exists():
        return None
    return pd.read_parquet(ruta)


@st.cache_data(ttl=30)
def _incidentes_df() -> pd.DataFrame:
    SessionLocal = crear_session_factory()
    with SessionLocal() as session:
        rows = listar_incidentes(session)
    return pd.DataFrame(rows)


@st.cache_data(ttl=30)
def _celdas_df() -> pd.DataFrame:
    SessionLocal = crear_session_factory()
    with SessionLocal() as session:
        rows = listar_celdas(session)
    return pd.DataFrame(rows)


def _agregar_h3(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["h3_cell", "conteo", "polygon"])
    g = df.groupby("h3_cell").size().reset_index(name="conteo")
    g["polygon"] = g["h3_cell"].map(h3_boundary_lonlat)
    return g


def main() -> None:
    st.title("Sistema de Coordinación Policial — Villahermosa (MVP local)")
    st.warning(
        "**Aviso ético innegociable:** estos mapas son soporte probabilístico para "
        "decisión humana. Nunca constituyen órdenes policiales automatizadas, "
        "arrestos ni sanciones."
    )

    # Health checks
    try:
        esperar_postgis(intentos=3, pausa_s=0.5)
    except RuntimeError:
        st.error(
            "PostGIS no está disponible. Ejecute `docker compose up -d` y "
            "`python scripts/setup_demo.py --semilla 42`."
        )
        st.stop()

    metricas = _cargar_metricas()
    riesgo = _cargar_riesgo()
    if metricas is None or riesgo is None:
        st.error(
            "Faltan artefactos de entrenamiento en `artefactos/`. "
            "Ejecute `python scripts/setup_demo.py --semilla 42`."
        )
        st.stop()

    try:
        df = _incidentes_df()
        celdas = _celdas_df()
    except Exception as exc:  # noqa: BLE001
        st.error(f"No se pudieron leer incidentes: {exc}")
        st.stop()

    if df.empty:
        st.warning("No hay incidentes cargados. Ejecute el script de precarga.")
        st.stop()

    # --- Sidebar métricas ---
    with st.sidebar:
        st.header("Métricas auditables")
        st.metric("PAI", f"{metricas.get('pai', 0):.3f}")
        st.metric("PEI", f"{metricas.get('pei', 0):.3f}")
        st.metric("Moran's I", f"{metricas.get('moran_i', 0):.3f}")
        st.caption(f"p≈{metricas.get('moran_p')}")
        st.subheader("Importancia urbana (XGBoost/RF)")
        for k, v in (metricas.get("importancias") or {}).items():
            st.write(f"- **{k}**: {v:.3f}")
        st.caption(f"Semilla: {metricas.get('semilla')} · {metricas.get('entrenado_en')}")

        st.divider()
        st.subheader("Capas del mapa")
        capa_calor = st.checkbox("Calor H3", value=True)
        capa_clusters = st.checkbox("Zonas calientes ST-DBSCAN", value=True)
        capa_riesgo = st.checkbox("Riesgo predictivo 7 días", value=False)

        st.subheader("Parámetros ST-DBSCAN")
        eps1 = st.slider("eps1 distancia (m)", 50, 1000, 300, 25)
        eps2 = st.slider("eps2 tiempo (h)", 1, 168, 48, 1)
        min_pts = st.slider("minPts", 2, 20, 5, 1)

    # --- ST-DBSCAN ---
    puntos = [
        PuntoST(
            id=int(r.id),
            lat=float(r.lat),
            lon=float(r.lon),
            tiempo=r.ocurrido_en.to_pydatetime()
            if hasattr(r.ocurrido_en, "to_pydatetime")
            else r.ocurrido_en,
        )
        for r in df.itertuples()
    ]
    labels = st_dbscan(puntos, eps1_m=float(eps1), eps2_h=float(eps2), min_pts=int(min_pts))
    df = df.copy()
    df["cluster_id"] = df["id"].map(labels).fillna(-1).astype(int)
    n_clusters = int(df.loc[df["cluster_id"] >= 0, "cluster_id"].nunique())
    if n_clusters == 0:
        st.info("Sin zonas calientes / todo ruido con los parámetros actuales.")

    layers: list[pdk.Layer] = []
    view = pdk.ViewState(
        latitude=(BBOX_VILLAHERMOSA["lat_min"] + BBOX_VILLAHERMOSA["lat_max"]) / 2,
        longitude=(BBOX_VILLAHERMOSA["lon_min"] + BBOX_VILLAHERMOSA["lon_max"]) / 2,
        zoom=11,
        pitch=0,
    )

    if capa_calor:
        agg = _agregar_h3(df)
        layers.append(
            pdk.Layer(
                "PolygonLayer",
                data=agg,
                get_polygon="polygon",
                get_fill_color="[255, 140 - conteo * 8, 0, 140]",
                pickable=True,
                stroked=True,
                get_line_color=[80, 80, 80],
                line_width_min_pixels=1,
            )
        )

    if capa_riesgo:
        dia = st.sidebar.slider("Día del horizonte", 1, 7, 1)
        r = riesgo[riesgo["dia_offset"] == dia].copy()
        r["polygon"] = r["h3_cell"].map(h3_boundary_lonlat)
        r["alpha"] = (r["riesgo"].clip(0, 1) * 180).astype(int)
        layers.append(
            pdk.Layer(
                "PolygonLayer",
                data=r,
                get_polygon="polygon",
                get_fill_color="[30, 60, 200, alpha]",
                pickable=True,
            )
        )

    if capa_clusters:
        ruido = df[df["cluster_id"] < 0]
        hot = df[df["cluster_id"] >= 0]
        if not ruido.empty:
            layers.append(
                pdk.Layer(
                    "ScatterplotLayer",
                    data=ruido,
                    get_position="[lon, lat]",
                    get_radius=40,
                    get_fill_color=[160, 160, 160, 160],
                )
            )
        if not hot.empty:
            layers.append(
                pdk.Layer(
                    "ScatterplotLayer",
                    data=hot,
                    get_position="[lon, lat]",
                    get_radius=70,
                    get_fill_color=[220, 20, 60, 200],
                )
            )

    st.pydeck_chart(
        pdk.Deck(
            layers=layers,
            initial_view_state=view,
            tooltip={"text": "H3/cluster"},
            map_style=None,
        )
    )

    c1, c2, c3 = st.columns(3)
    c1.metric("Incidentes", len(df))
    c2.metric("Clústeres activos", n_clusters)
    c3.metric("Celdas urbanas", 0 if celdas.empty else len(celdas))

    st.divider()
    st.header("Simulador de denuncia ciudadana anónima")
    st.caption("Solo delitos de alto impacto. La ubicación exacta se ofusca antes de persistir.")

    with st.form("denuncia"):
        tipo = st.selectbox("Tipo de delito", TIPOS_ALTO_IMPACTO)
        modo = st.radio("Ubicación", ["Zona de la ciudad", "Coordenadas"], horizontal=True)
        zona = None
        lat = lon = None
        if modo == "Zona de la ciudad":
            zona = st.selectbox("Zona", list(ZONAS_NOMBRADAS.keys()))
        else:
            lat = st.number_input("Latitud", value=17.989, format="%.6f")
            lon = st.number_input("Longitud", value=-92.947, format="%.6f")
        ocurrido = st.datetime_input("Fecha y hora", value=datetime.now())
        enviar = st.form_submit_button("Registrar denuncia anónima")

    if enviar:
        try:
            SessionLocal = crear_session_factory()
            with SessionLocal() as session:
                if ocurrido.tzinfo is None:
                    ocurrido_tz = ocurrido.replace(tzinfo=timezone.utc)
                else:
                    ocurrido_tz = ocurrido
                res = registrar_denuncia_anonima(
                    session,
                    tipo=tipo,
                    ocurrido_en=ocurrido_tz,
                    lat=None if zona else float(lat),
                    lon=None if zona else float(lon),
                    zona=zona,
                )
            st.success(res.mensaje)
            st.info(
                f"Incidente #{res.incidente_id} · H3 `{res.h3_cell}` · "
                f"punto ofuscado ({res.lat_ofuscada:.5f}, {res.lon_ofuscada:.5f})"
            )
            _incidentes_df.clear()
            _celdas_df.clear()
            st.rerun()
        except ErrorValidacionDenuncia as exc:
            st.error(str(exc))
        except Exception as exc:  # noqa: BLE001
            st.error(f"No se pudo guardar la denuncia. Revise el arranque local. Detalle: {exc}")


if __name__ == "__main__":
    main()
