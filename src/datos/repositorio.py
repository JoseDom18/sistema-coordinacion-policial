"""Acceso a PostGIS mediante SQLAlchemy + GeoAlchemy2."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Sequence

from geoalchemy2 import Geometry, WKTElement
from geoalchemy2.shape import to_shape
from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    String,
    create_engine,
    select,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from src.config import DATABASE_URL, TIPOS_ALTO_IMPACTO, punto_en_bbox


class Base(DeclarativeBase):
    metadata = MetaData()


class CeldaUrbana(Base):
    __tablename__ = "celdas_urbanas"

    h3_cell: Mapped[str] = mapped_column(String, primary_key=True)
    luminarias: Mapped[int] = mapped_column(Integer, nullable=False)
    paraderos: Mapped[int] = mapped_column(Integer, nullable=False)
    comercios_nocturnos: Mapped[int] = mapped_column(Integer, nullable=False)
    centroide = mapped_column(Geometry(geometry_type="POINT", srid=4326))


class Incidente(Base):
    __tablename__ = "incidentes"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    tipo: Mapped[str] = mapped_column(String, nullable=False)
    ocurrido_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    geom = mapped_column(Geometry(geometry_type="POINT", srid=4326), nullable=False)
    h3_cell: Mapped[str] = mapped_column(
        String, ForeignKey("celdas_urbanas.h3_cell"), nullable=False
    )
    origen: Mapped[str] = mapped_column(String, nullable=False)
    geomasking_aplicado: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


def crear_engine(url: str = DATABASE_URL):
    return create_engine(url, pool_pre_ping=True)


def crear_session_factory(url: str = DATABASE_URL):
    return sessionmaker(bind=crear_engine(url), expire_on_commit=False)


def esperar_postgis(url: str = DATABASE_URL, intentos: int = 30, pausa_s: float = 1.0) -> None:
    import time

    engine = crear_engine(url)
    ultimo: Exception | None = None
    for _ in range(intentos):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return
        except Exception as exc:  # noqa: BLE001 — reintentos de arranque
            ultimo = exc
            time.sleep(pausa_s)
    raise RuntimeError(
        "PostGIS no está disponible. Ejecute: docker compose up -d"
    ) from ultimo


def asegurar_schema(session: Session) -> None:
    """Crea tablas si el volumen ya existía sin init scripts."""
    Base.metadata.create_all(session.get_bind())


def truncar_datos(session: Session) -> None:
    session.execute(text("TRUNCATE TABLE incidentes RESTART IDENTITY CASCADE"))
    session.execute(text("TRUNCATE TABLE celdas_urbanas CASCADE"))
    session.commit()


def upsert_celda(
    session: Session,
    *,
    h3_cell: str,
    luminarias: int,
    paraderos: int,
    comercios_nocturnos: int,
    lat: float,
    lon: float,
) -> None:
    existente = session.get(CeldaUrbana, h3_cell)
    wkt = WKTElement(f"POINT({lon} {lat})", srid=4326)
    if existente is None:
        session.add(
            CeldaUrbana(
                h3_cell=h3_cell,
                luminarias=max(0, luminarias),
                paraderos=max(0, paraderos),
                comercios_nocturnos=max(0, comercios_nocturnos),
                centroide=wkt,
            )
        )
    else:
        existente.luminarias = max(0, luminarias)
        existente.paraderos = max(0, paraderos)
        existente.comercios_nocturnos = max(0, comercios_nocturnos)
        existente.centroide = wkt


def insertar_incidente(
    session: Session,
    *,
    tipo: str,
    ocurrido_en: datetime,
    lat: float,
    lon: float,
    h3_cell: str,
    origen: str,
    geomasking_aplicado: bool,
) -> Incidente:
    if tipo not in TIPOS_ALTO_IMPACTO:
        raise ValueError(f"Tipo no permitido: {tipo}")
    if not punto_en_bbox(lat, lon):
        raise ValueError("Punto fuera del área urbana de Villahermosa")
    if origen == "denuncia_anonima" and not geomasking_aplicado:
        raise ValueError("Las denuncias anónimas requieren geomasking_aplicado=True")

    inc = Incidente(
        tipo=tipo,
        ocurrido_en=ocurrido_en,
        geom=WKTElement(f"POINT({lon} {lat})", srid=4326),
        h3_cell=h3_cell,
        origen=origen,
        geomasking_aplicado=geomasking_aplicado,
    )
    session.add(inc)
    session.flush()
    return inc


def listar_incidentes(session: Session) -> list[dict[str, Any]]:
    filas = session.scalars(select(Incidente).order_by(Incidente.ocurrido_en)).all()
    out: list[dict[str, Any]] = []
    for f in filas:
        shape = to_shape(f.geom)
        out.append(
            {
                "id": int(f.id),
                "tipo": f.tipo,
                "ocurrido_en": f.ocurrido_en,
                "lat": float(shape.y),
                "lon": float(shape.x),
                "h3_cell": f.h3_cell,
                "origen": f.origen,
                "geomasking_aplicado": bool(f.geomasking_aplicado),
            }
        )
    return out


def listar_celdas(session: Session) -> list[dict[str, Any]]:
    filas = session.scalars(select(CeldaUrbana)).all()
    out: list[dict[str, Any]] = []
    for f in filas:
        lat, lon = None, None
        if f.centroide is not None:
            shape = to_shape(f.centroide)
            lat, lon = float(shape.y), float(shape.x)
        out.append(
            {
                "h3_cell": f.h3_cell,
                "luminarias": int(f.luminarias),
                "paraderos": int(f.paraderos),
                "comercios_nocturnos": int(f.comercios_nocturnos),
                "lat": lat,
                "lon": lon,
            }
        )
    return out


def conteo_por_tipo(session: Session) -> dict[str, int]:
    rows = session.execute(
        text("SELECT tipo, COUNT(*) FROM incidentes GROUP BY tipo ORDER BY tipo")
    ).all()
    return {str(t): int(c) for t, c in rows}
