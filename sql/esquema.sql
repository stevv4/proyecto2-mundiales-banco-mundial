-- =====================================================================
-- Esquema de la base de datos propia: mundiales.db
-- Proyecto 2 - BIS08 Estructuras de Datos
--
-- Fuente de los datos: Fjelstul World Cup Database
--   (c) 2023 Joshua C. Fjelstul, Ph.D. - Licencia CC-BY-SA 4.0
--   https://github.com/jfjelstul/worldcup
-- Modificaciones nuestras: se tradujo y normalizó la estructura a 5 tablas
-- relacionales con llaves primarias y foráneas (ver src/crear_bd.py).
--
-- Decisión de diseño: la base guarda los datos TAL COMO vienen de la fuente
-- (incluidas sus inconsistencias, p. ej. "quarter-final" vs "quarter-finals").
-- La limpieza es trabajo de la Pieza 3 (Transform), no de la carga.
-- =====================================================================

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS partidos;
DROP TABLE IF EXISTS participaciones;
DROP TABLE IF EXISTS torneos;
DROP TABLE IF EXISTS selecciones;
DROP TABLE IF EXISTS confederaciones;

-- Las 6 confederaciones de la FIFA (UEFA, CONMEBOL, CONCACAF, ...)
CREATE TABLE confederaciones (
    id_confederacion  TEXT PRIMARY KEY,          -- ej. 'CF-3'
    codigo            TEXT NOT NULL UNIQUE,      -- ej. 'CONCACAF'
    nombre            TEXT NOT NULL
);

-- Selecciones nacionales que alguna vez jugaron un Mundial
CREATE TABLE selecciones (
    id_seleccion      TEXT PRIMARY KEY,          -- ej. 'T-17'
    nombre            TEXT NOT NULL,             -- ej. 'Costa Rica'
    codigo_pais       TEXT NOT NULL,             -- código de 3 letras (casi siempre ISO 3166 alfa-3)
    region            TEXT,
    id_confederacion  TEXT NOT NULL REFERENCES confederaciones(id_confederacion),
    rama_masculina    INTEGER NOT NULL CHECK (rama_masculina IN (0, 1)),
    rama_femenina     INTEGER NOT NULL CHECK (rama_femenina IN (0, 1))
);

-- Cada edición de la Copa del Mundo (masculina y femenina)
CREATE TABLE torneos (
    id_torneo         TEXT PRIMARY KEY,          -- ej. 'WC-2014'
    nombre            TEXT NOT NULL,
    anio              INTEGER NOT NULL,
    rama              TEXT NOT NULL CHECK (rama IN ('masculino', 'femenino')),
    fecha_inicio      TEXT NOT NULL,             -- ISO 8601: AAAA-MM-DD
    fecha_fin         TEXT NOT NULL,
    pais_sede         TEXT NOT NULL,
    campeon           TEXT NOT NULL,
    cantidad_equipos  INTEGER NOT NULL CHECK (cantidad_equipos > 0)
);

-- Qué selección jugó qué torneo y hasta qué fase llegó (tabla puente N:M)
CREATE TABLE participaciones (
    id_torneo         TEXT NOT NULL REFERENCES torneos(id_torneo),
    id_seleccion      TEXT NOT NULL REFERENCES selecciones(id_seleccion),
    partidos_jugados  INTEGER NOT NULL CHECK (partidos_jugados >= 0),
    fase_alcanzada    TEXT NOT NULL,             -- ej. 'quarter-finals' (texto original)
    PRIMARY KEY (id_torneo, id_seleccion)
);

-- Cada partido jugado. Una tanda de penales NO cambia el marcador:
-- un 1-1 que se definió en penales queda registrado como 1-1.
CREATE TABLE partidos (
    id_partido        TEXT PRIMARY KEY,          -- ej. 'M-2014-25'
    id_torneo         TEXT NOT NULL REFERENCES torneos(id_torneo),
    fase              TEXT NOT NULL,             -- texto original de la fuente
    grupo             TEXT,
    fecha             TEXT NOT NULL,
    estadio           TEXT,
    ciudad            TEXT,
    pais              TEXT,
    id_local          TEXT NOT NULL REFERENCES selecciones(id_seleccion),
    id_visitante      TEXT NOT NULL REFERENCES selecciones(id_seleccion),
    goles_local       INTEGER NOT NULL CHECK (goles_local >= 0),
    goles_visitante   INTEGER NOT NULL CHECK (goles_visitante >= 0),
    tiempo_extra      INTEGER NOT NULL CHECK (tiempo_extra IN (0, 1)),
    tanda_penales     INTEGER NOT NULL CHECK (tanda_penales IN (0, 1)),
    penales_local     INTEGER,
    penales_visitante INTEGER,
    es_repeticion     INTEGER NOT NULL CHECK (es_repeticion IN (0, 1)),
    CHECK (id_local <> id_visitante)
);

-- Índices para acelerar los JOIN de la extracción
CREATE INDEX idx_partidos_torneo    ON partidos(id_torneo);
CREATE INDEX idx_partidos_local     ON partidos(id_local);
CREATE INDEX idx_partidos_visitante ON partidos(id_visitante);
CREATE INDEX idx_selecciones_conf   ON selecciones(id_confederacion);
