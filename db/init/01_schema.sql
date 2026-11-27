CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE IF NOT EXISTS celdas_urbanas (
    h3_cell TEXT PRIMARY KEY,
    luminarias INTEGER NOT NULL CHECK (luminarias >= 0),
    paraderos INTEGER NOT NULL CHECK (paraderos >= 0),
    comercios_nocturnos INTEGER NOT NULL CHECK (comercios_nocturnos >= 0),
    centroide geometry(Point, 4326)
);

CREATE TABLE IF NOT EXISTS incidentes (
    id BIGSERIAL PRIMARY KEY,
    tipo TEXT NOT NULL CHECK (
        tipo IN ('homicidio_doloso', 'arma_fuego', 'robo_violento_vehiculo')
    ),
    ocurrido_en TIMESTAMPTZ NOT NULL,
    geom geometry(Point, 4326) NOT NULL,
    h3_cell TEXT NOT NULL REFERENCES celdas_urbanas (h3_cell),
    origen TEXT NOT NULL CHECK (origen IN ('sintetico', 'denuncia_anonima')),
    geomasking_aplicado BOOLEAN NOT NULL DEFAULT FALSE,
    creado_en TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT denuncia_requiere_geomasking CHECK (
        origen <> 'denuncia_anonima' OR geomasking_aplicado = TRUE
    )
);

CREATE INDEX IF NOT EXISTS idx_incidentes_geom_gist ON incidentes USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_incidentes_ocurrido_en ON incidentes (ocurrido_en);
CREATE INDEX IF NOT EXISTS idx_incidentes_h3_cell ON incidentes (h3_cell);
CREATE INDEX IF NOT EXISTS idx_incidentes_tipo ON incidentes (tipo);
