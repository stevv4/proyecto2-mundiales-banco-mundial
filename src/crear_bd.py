"""Crea la base de datos propia `datos/mundiales.db` a partir de datos reales.

Fuente: Fjelstul World Cup Database (c) 2023 Joshua C. Fjelstul, Ph.D.,
licencia CC-BY-SA 4.0, https://github.com/jfjelstul/worldcup
Los CSV originales están versionados en `datos/fuente_fjelstul/` para que la
base se pueda reconstruir sin internet.

El script es IDEMPOTENTE: cada vez que corre, borra y reconstruye la base
desde cero. Así, correrlo dos veces NUNCA duplica registros (el problema de
"reprocesar los mismos datos dos veces" visto en la clase de ETL).

Uso (desde la carpeta raíz del proyecto):
    python -m src.crear_bd
"""
from __future__ import annotations

import logging
import sqlite3

import pandas as pd

from src.config import CARPETA_FUENTE_CSV, RUTA_BD, RUTA_ESQUEMA

log = logging.getLogger(__name__)


def _leer_csv(nombre: str) -> pd.DataFrame:
    ruta = CARPETA_FUENTE_CSV / f"{nombre}.csv"
    if not ruta.exists():
        raise FileNotFoundError(f"No se encontró el archivo fuente: {ruta}")
    return pd.read_csv(ruta, keep_default_na=False)


def _preparar_tablas() -> dict[str, pd.DataFrame]:
    """Lee los CSV en inglés y los adapta a las tablas (en español) del esquema."""
    equipos = _leer_csv("teams")
    torneos = _leer_csv("tournaments")
    clasificados = _leer_csv("qualified_teams")
    partidos = _leer_csv("matches")

    confederaciones = (
        equipos[["confederation_id", "confederation_code", "confederation_name"]]
        .drop_duplicates()
        .rename(columns={
            "confederation_id": "id_confederacion",
            "confederation_code": "codigo",
            "confederation_name": "nombre",
        })
    )

    selecciones = equipos.rename(columns={
        "team_id": "id_seleccion",
        "team_name": "nombre",
        "team_code": "codigo_pais",
        "region_name": "region",
        "confederation_id": "id_confederacion",
        "mens_team": "rama_masculina",
        "womens_team": "rama_femenina",
    })[["id_seleccion", "nombre", "codigo_pais", "region", "id_confederacion",
        "rama_masculina", "rama_femenina"]]

    torneos = torneos.assign(
        rama=torneos["tournament_name"].str.contains("Women", case=False)
        .map({True: "femenino", False: "masculino"})
    ).rename(columns={
        "tournament_id": "id_torneo",
        "tournament_name": "nombre",
        "year": "anio",
        "start_date": "fecha_inicio",
        "end_date": "fecha_fin",
        "host_country": "pais_sede",
        "winner": "campeon",
        "count_teams": "cantidad_equipos",
    })[["id_torneo", "nombre", "anio", "rama", "fecha_inicio", "fecha_fin",
        "pais_sede", "campeon", "cantidad_equipos"]]

    participaciones = clasificados.rename(columns={
        "tournament_id": "id_torneo",
        "team_id": "id_seleccion",
        "count_matches": "partidos_jugados",
        "performance": "fase_alcanzada",
    })[["id_torneo", "id_seleccion", "partidos_jugados", "fase_alcanzada"]]

    # Los penales vienen vacíos cuando no hubo tanda: los dejamos como NULL.
    for col in ("home_team_score_penalties", "away_team_score_penalties"):
        partidos[col] = partidos[col].where(partidos["penalty_shootout"] == 1)

    partidos = partidos.rename(columns={
        "match_id": "id_partido",
        "tournament_id": "id_torneo",
        "stage_name": "fase",
        "group_name": "grupo",
        "match_date": "fecha",
        "stadium_name": "estadio",
        "city_name": "ciudad",
        "country_name": "pais",
        "home_team_id": "id_local",
        "away_team_id": "id_visitante",
        "home_team_score": "goles_local",
        "away_team_score": "goles_visitante",
        "extra_time": "tiempo_extra",
        "penalty_shootout": "tanda_penales",
        "home_team_score_penalties": "penales_local",
        "away_team_score_penalties": "penales_visitante",
        "replay": "es_repeticion",
    })[["id_partido", "id_torneo", "fase", "grupo", "fecha", "estadio", "ciudad",
        "pais", "id_local", "id_visitante", "goles_local", "goles_visitante",
        "tiempo_extra", "tanda_penales", "penales_local", "penales_visitante",
        "es_repeticion"]]
    partidos["grupo"] = partidos["grupo"].replace({"not applicable": None})

    # El orden importa: primero las tablas "padre", luego las que las referencian.
    return {
        "confederaciones": confederaciones,
        "selecciones": selecciones,
        "torneos": torneos,
        "participaciones": participaciones,
        "partidos": partidos,
    }


def crear_base() -> None:
    tablas = _preparar_tablas()

    RUTA_BD.parent.mkdir(parents=True, exist_ok=True)
    # Reconstrucción completa: nunca duplicamos datos. También se borran los
    # archivos auxiliares de SQLite (-journal, -wal, -shm) que pudiera haber
    # dejado una ejecución interrumpida; si quedaran, SQLite intentaría
    # "recuperarlos" sobre la base nueva y la corrompería.
    for sufijo in ("", "-journal", "-wal", "-shm"):
        archivo = RUTA_BD.with_name(RUTA_BD.name + sufijo)
        if archivo.exists():
            archivo.unlink()

    with sqlite3.connect(RUTA_BD) as conexion:
        conexion.executescript(RUTA_ESQUEMA.read_text(encoding="utf-8"))
        conexion.execute("PRAGMA foreign_keys = ON;")

        for nombre, df in tablas.items():
            columnas = ", ".join(df.columns)
            marcadores = ", ".join("?" for _ in df.columns)
            filas = df.astype(object).where(df.notna(), None).itertuples(index=False, name=None)
            conexion.executemany(
                f"INSERT INTO {nombre} ({columnas}) VALUES ({marcadores})", filas
            )
            log.info("Tabla %-16s -> %5d filas", nombre, len(df))

        # Verificación final: SQLite confirma que ninguna llave foránea quedó rota.
        rotas = conexion.execute("PRAGMA foreign_key_check;").fetchall()
        if rotas:
            raise RuntimeError(f"Llaves foráneas rotas en la base: {rotas[:5]}")

    log.info("Base creada en %s", RUTA_BD)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    crear_base()
