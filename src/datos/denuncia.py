"""Orquestación de denuncia anónima con geomasking obligatorio."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from src.config import (
    TIPOS_ALTO_IMPACTO,
    VENTANA_DIAS,
    ZONAS_NOMBRADAS,
    punto_en_bbox,
)
from src.datos.repositorio import insertar_incidente, upsert_celda
from src.espacial.geomasking import aplicar_geomasking
from src.espacial.h3_indexacion import h3_a_latlon, latlon_a_h3


@dataclass
class ResultadoDenuncia:
    incidente_id: int
    tipo: str
    lat_ofuscada: float
    lon_ofuscada: float
    h3_cell: str
    mensaje: str


class ErrorValidacionDenuncia(ValueError):
    pass


def resolver_ubicacion(
    *,
    lat: float | None,
    lon: float | None,
    zona: str | None,
) -> tuple[float, float]:
    if zona:
        key = zona.strip().lower().replace(" ", "_")
        if key not in ZONAS_NOMBRADAS:
            raise ErrorValidacionDenuncia(
                f"Zona desconocida. Opciones: {', '.join(ZONAS_NOMBRADAS)}"
            )
        return ZONAS_NOMBRADAS[key]
    if lat is None or lon is None:
        raise ErrorValidacionDenuncia("Debe indicar coordenadas o una zona de la ciudad")
    return float(lat), float(lon)


def validar_entrada(
    *,
    tipo: str,
    lat: float,
    lon: float,
    ocurrido_en: datetime,
) -> None:
    if tipo not in TIPOS_ALTO_IMPACTO:
        raise ErrorValidacionDenuncia(
            "Solo se admiten delitos de alto impacto: "
            + ", ".join(TIPOS_ALTO_IMPACTO)
        )
    if not punto_en_bbox(lat, lon):
        raise ErrorValidacionDenuncia(
            "La ubicación está fuera del área urbana de Villahermosa"
        )
    ahora = datetime.now(timezone.utc)
    if ocurrido_en.tzinfo is None:
        ocurrido_en = ocurrido_en.replace(tzinfo=timezone.utc)
    if ocurrido_en > ahora + timedelta(hours=1):
        raise ErrorValidacionDenuncia("La fecha/hora no puede estar en el futuro lejano")
    if ocurrido_en < ahora - timedelta(days=VENTANA_DIAS):
        raise ErrorValidacionDenuncia(
            f"La fecha está fuera de la ventana de análisis ({VENTANA_DIAS} días)"
        )


def registrar_denuncia_anonima(
    session: Session,
    *,
    tipo: str,
    ocurrido_en: datetime,
    lat: float | None = None,
    lon: float | None = None,
    zona: str | None = None,
) -> ResultadoDenuncia:
    """Secuencia: validar → geomask → H3 → insert (nunca persiste coordenada original)."""
    lat0, lon0 = resolver_ubicacion(lat=lat, lon=lon, zona=zona)
    validar_entrada(tipo=tipo, lat=lat0, lon=lon0, ocurrido_en=ocurrido_en)

    ofuscado = aplicar_geomasking(lat0, lon0)
    # Descartar lat0/lon0 del flujo de persistencia
    del lat0, lon0

    h3_cell = latlon_a_h3(ofuscado.lat, ofuscado.lon)
    clat, clon = h3_a_latlon(h3_cell)
    upsert_celda(
        session,
        h3_cell=h3_cell,
        luminarias=5,
        paraderos=1,
        comercios_nocturnos=2,
        lat=clat,
        lon=clon,
    )
    inc = insertar_incidente(
        session,
        tipo=tipo,
        ocurrido_en=ocurrido_en,
        lat=ofuscado.lat,
        lon=ofuscado.lon,
        h3_cell=h3_cell,
        origen="denuncia_anonima",
        geomasking_aplicado=True,
    )
    session.commit()

    return ResultadoDenuncia(
        incidente_id=int(inc.id),
        tipo=tipo,
        lat_ofuscada=ofuscado.lat,
        lon_ofuscada=ofuscado.lon,
        h3_cell=h3_cell,
        mensaje=(
            "Ubicación exacta protegida con K-anonimato espacial (geomasking) "
            "ANTES de guardarse. Solo se almacena la coordenada ofuscada."
        ),
    )
