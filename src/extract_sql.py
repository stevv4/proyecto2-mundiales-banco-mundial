"""PIEZA 1 - EXTRACT: base de datos SQL propia (datos/mundiales.db).

Trae desde SQLite el rendimiento de cada selección en cada Mundial y un resumen
por torneo, y entrega ambos resultados como DataFrames de pandas.

Decisiones de diseño:
- La conexión es de SOLO LECTURA (`mode=ro`): extraer nunca debe poder
  modificar la fuente, ni por error.
- La agregación pesada (JOIN + GROUP BY) se hace dentro de SQL, que es donde
  esos datos viven; pandas recibe resultados ya resumidos.
- Una tanda de penales cuenta como EMPATE (el marcador queda igualado), que es
  el mismo criterio que usa la FIFA en sus estadísticas oficiales.
- Se valida el resultado antes de entregarlo, para que un error en la fuente
  se detecte aquí y no aparezca más adelante en el pipeline.

Uso (desde la carpeta raíz del proyecto):
    python -m src.extract_sql
"""
from __future__ import annotations

import logging
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

from src.config import RUTA_BD

log = logging.getLogger(__name__)

RAMAS_VALIDAS = {"masculino", "femenino", None}


# ---------------------------------------------------------------------------
# Consultas SQL
# ---------------------------------------------------------------------------

# Consulta principal (JOIN + GROUP BY): una fila por (torneo, selección).
# La tabla `partidos` guarda cada juego desde el punto de vista local/visitante;
# el CTE `perspectiva` la "voltea" para tener una fila por equipo y partido
# (UNION ALL), y así poder agrupar por selección.
SQL_RENDIMIENTO_SELECCIONES = """
WITH perspectiva AS (
    SELECT id_torneo, id_local     AS id_seleccion,
           goles_local     AS goles_favor, goles_visitante AS goles_contra
    FROM partidos
    UNION ALL
    SELECT id_torneo, id_visitante AS id_seleccion,
           goles_visitante AS goles_favor, goles_local     AS goles_contra
    FROM partidos
)
SELECT
    t.id_torneo,
    t.anio,
    t.rama,
    t.pais_sede,
    s.id_seleccion,
    s.nombre                                       AS seleccion,
    s.codigo_pais,
    c.codigo                                       AS confederacion,
    pa.fase_alcanzada,
    pa.partidos_jugados                            AS partidos_segun_fuente,
    CASE WHEN s.nombre = t.campeon THEN 1 ELSE 0 END AS es_campeon,
    COUNT(*)                                       AS partidos,
    SUM(p.goles_favor >  p.goles_contra)           AS ganados,
    SUM(p.goles_favor =  p.goles_contra)           AS empatados,
    SUM(p.goles_favor <  p.goles_contra)           AS perdidos,
    SUM(p.goles_favor)                             AS goles_favor,
    SUM(p.goles_contra)                            AS goles_contra
FROM perspectiva AS p
JOIN torneos         AS t  ON t.id_torneo        = p.id_torneo
JOIN selecciones     AS s  ON s.id_seleccion     = p.id_seleccion
JOIN confederaciones AS c  ON c.id_confederacion = s.id_confederacion
JOIN participaciones AS pa ON pa.id_torneo       = p.id_torneo
                          AND pa.id_seleccion    = p.id_seleccion
WHERE (:rama IS NULL OR t.rama = :rama)
GROUP BY t.id_torneo, s.id_seleccion
ORDER BY t.anio, s.nombre;
"""

# Consulta de contexto (JOIN + GROUP BY): una fila por torneo.
SQL_RESUMEN_TORNEOS = """
SELECT
    t.id_torneo,
    t.anio,
    t.rama,
    t.pais_sede,
    t.campeon,
    t.cantidad_equipos,
    COUNT(p.id_partido)                                   AS partidos,
    SUM(p.goles_local + p.goles_visitante)                AS goles_totales,
    ROUND(AVG(p.goles_local + p.goles_visitante), 2)      AS promedio_goles_partido,
    SUM(p.tanda_penales)                                  AS definiciones_por_penales
FROM torneos AS t
JOIN partidos AS p ON p.id_torneo = t.id_torneo
WHERE (:rama IS NULL OR t.rama = :rama)
GROUP BY t.id_torneo
ORDER BY t.anio;
"""


# ---------------------------------------------------------------------------
# Conexión y ejecución
# ---------------------------------------------------------------------------

def conectar_solo_lectura(ruta_bd: Path = RUTA_BD) -> sqlite3.Connection:
    """Abre la base en modo solo lectura. Falla con un mensaje claro si no existe."""
    if not ruta_bd.exists():
        raise FileNotFoundError(
            f"No existe la base de datos {ruta_bd}. "
            "Créala primero con:  python -m src.crear_bd"
        )
    # as_uri() produce 'file:///C:/...' bien codificado (sirve con espacios y tildes)
    return sqlite3.connect(f"{ruta_bd.resolve().as_uri()}?mode=ro", uri=True)


def ejecutar_consulta(sql: str, parametros: dict | None = None,
                      ruta_bd: Path = RUTA_BD) -> pd.DataFrame:
    """Ejecuta una consulta parametrizada y devuelve el resultado como DataFrame.

    Se usan parámetros (`:rama`) en vez de pegar texto en el SQL: así se evita
    inyección SQL y errores de comillas.
    """
    with closing(conectar_solo_lectura(ruta_bd)) as conexion:
        return pd.read_sql_query(sql, conexion, params=parametros or {})


# ---------------------------------------------------------------------------
# Validaciones
# ---------------------------------------------------------------------------

def _validar_no_vacio(df: pd.DataFrame, nombre: str) -> None:
    if df.empty:
        raise ValueError(f"La extracción '{nombre}' no devolvió filas.")


def _validar_rendimiento(df: pd.DataFrame) -> None:
    _validar_no_vacio(df, "rendimiento_selecciones")

    # 1) Nunca debe haber dos filas para la misma selección en el mismo torneo.
    duplicados = df.duplicated(["id_torneo", "id_seleccion"]).sum()
    if duplicados:
        raise ValueError(f"Hay {duplicados} filas (torneo, selección) duplicadas.")

    # 2) Ganados + empatados + perdidos debe dar el total de partidos.
    if not (df["ganados"] + df["empatados"] + df["perdidos"] == df["partidos"]).all():
        raise ValueError("G + E + P no coincide con el total de partidos.")

    # 3) Cada torneo debe tener exactamente un campeón.
    campeones = df.groupby("id_torneo")["es_campeon"].sum()
    if not (campeones == 1).all():
        raise ValueError(f"Torneos sin campeón único: {list(campeones[campeones != 1].index)}")

    # 4) Contraste con la fuente: los partidos que contamos vs. los que reporta
    #    la tabla de participaciones. Diferencias se reportan, no se ocultan.
    distintos = df[df["partidos"] != df["partidos_segun_fuente"]]
    if not distintos.empty:
        log.warning(
            "%d participaciones cuentan distinto número de partidos que la fuente "
            "(p. ej. partidos de desempate): %s",
            len(distintos),
            distintos[["id_torneo", "seleccion", "partidos", "partidos_segun_fuente"]]
            .to_dict("records"),
        )


# ---------------------------------------------------------------------------
# Funciones públicas de la Pieza 1
# ---------------------------------------------------------------------------

def extraer_rendimiento_selecciones(rama: str | None = "masculino") -> pd.DataFrame:
    """Rendimiento de cada selección en cada Mundial (1 fila por torneo-selección)."""
    if rama not in RAMAS_VALIDAS:
        raise ValueError(f"rama debe ser una de {RAMAS_VALIDAS}, no {rama!r}")
    df = ejecutar_consulta(SQL_RENDIMIENTO_SELECCIONES, {"rama": rama})
    _validar_rendimiento(df)
    log.info("Rendimiento por selección: %d filas, %d torneos, %d selecciones",
             len(df), df["id_torneo"].nunique(), df["id_seleccion"].nunique())
    return df


def extraer_resumen_torneos(rama: str | None = "masculino") -> pd.DataFrame:
    """Resumen de cada Mundial: partidos, goles y definiciones por penales."""
    if rama not in RAMAS_VALIDAS:
        raise ValueError(f"rama debe ser una de {RAMAS_VALIDAS}, no {rama!r}")
    df = ejecutar_consulta(SQL_RESUMEN_TORNEOS, {"rama": rama})
    _validar_no_vacio(df, "resumen_torneos")
    log.info("Resumen de torneos: %d filas", len(df))
    return df


def extraer(rama: str | None = "masculino") -> dict[str, pd.DataFrame]:
    """Punto de entrada de la Pieza 1 para el pipeline completo."""
    return {
        "rendimiento_selecciones": extraer_rendimiento_selecciones(rama),
        "resumen_torneos": extraer_resumen_torneos(rama),
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    pd.set_option("display.width", 160, "display.max_columns", 20)

    resultado = extraer()
    rendimiento = resultado["rendimiento_selecciones"]

    print("\n=== Ejemplo: Costa Rica en los Mundiales ===")
    print(rendimiento.loc[rendimiento["seleccion"] == "Costa Rica",
                          ["anio", "fase_alcanzada", "partidos", "ganados",
                           "empatados", "perdidos", "goles_favor", "goles_contra"]]
          .to_string(index=False))

    print("\n=== Últimos 5 Mundiales ===")
    print(resultado["resumen_torneos"].tail().to_string(index=False))
