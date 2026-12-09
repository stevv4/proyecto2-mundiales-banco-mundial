"""PIEZA 3 - TRANSFORM: unir y limpiar las dos fuentes.

Entrada:
  - Pieza 1 (SQL): rendimiento de cada selección en cada Mundial.
  - Pieza 2 (API): PIB per cápita y población de cada país, año por año.
Salida:
  - `selecciones_mundial`: 1 fila por (Mundial, selección) con deporte + economía.
  - `resumen_torneos`: 1 fila por Mundial, con el contexto económico de sus participantes.

Llave de unión: (código de país ISO3, año del Mundial).

Problemas de calidad encontrados con los datos REALES y cómo se resuelven:

1. Mismo código, distinto país: en la fuente SQL "West Germany" usa el código
   DEU, igual que la Alemania actual. Unir solo por código le asignaría en
   silencio la población de la Alemania unificada (~78 M en vez de ~62 M), sin
   ningún error. Por eso los casos especiales se identifican por el ID de la
   selección, no por el código.
2. Selecciones que no son países en el Banco Mundial:
   - Inglaterra, Escocia, Gales, Irlanda del Norte (-> Reino Unido, GBR) y
     Alemania Occidental (-> Alemania, DEU): se usa el PIB per cápita del país
     que las contiene como aproximación del nivel de vida, pero NO su población
     (sería 67 M para Gales, por ejemplo). Se marcan como "aproximado".
   - URSS, Yugoslavia, Checoslovaquia, Alemania Oriental, Serbia y Montenegro:
     ya no existen y no tienen equivalente; quedan sin dato económico y se marcan.
3. Valores faltantes en la API: si falta el dato exacto del año del Mundial, se
   usa el año disponible más cercano (máximo ±3 años) y se registra qué año se
   usó. Si no hay nada cercano, queda vacío y se marca; la fila NO se borra,
   porque su información deportiva sigue siendo válida.
4. El Banco Mundial empieza en 1960: los Mundiales de 1930-1958 se excluyen.
5. Fases escritas de varias formas ("quarter-final" / "quarter-finals",
   "semi-final" / "semi-finals"): se normalizan a un catálogo en español con
   un orden numérico. Un texto desconocido detiene el pipeline (mejor fallar
   que clasificar mal en silencio).
6. Dólares de distintas décadas no son comparables (1962 vs 2022): por eso se
   calcula el PIB RELATIVO a los demás participantes del mismo Mundial.

Columnas calculadas que solo existen al combinar AMBAS fuentes:
   - pib_relativo_mundial   : PIB per cápita / mediana de los participantes de ese Mundial
   - nivel_economico_mundial: cuartil de PIB per cápita dentro de ese Mundial
   - puntos_por_millon_hab  : puntos obtenidos por cada millón de habitantes

Uso (desde la carpeta raíz del proyecto):
    python -m src.transform
"""
from __future__ import annotations

import logging

import numpy as np
import pandas as pd

from src.config import ANIO_INICIO_API

log = logging.getLogger(__name__)

# Máxima distancia (en años) para usar un dato económico de un año cercano
TOLERANCIA_ANIOS = 3

# --- Catálogo de fases: texto original -> (nombre en español, orden) -------
# El orden permite comparar "qué tan lejos llegó" cada selección.
# "second group stage" (1974-1982) reunía a los 8-12 mejores: equivale a cuartos.
# Quienes jugaron el "third-place match" fueron los semifinalistas eliminados.
CATALOGO_FASES = {
    "group stage":        ("Fase de grupos", 1),
    "round of 16":        ("Octavos de final", 2),
    "second group stage": ("Segunda fase de grupos", 3),
    "quarter-final":      ("Cuartos de final", 3),
    "quarter-finals":     ("Cuartos de final", 3),
    "semi-final":         ("Semifinal", 4),
    "semi-finals":        ("Semifinal", 4),
    "third-place match":  ("Semifinal", 4),
    "final round":        ("Ronda final", 4),
    "final":              ("Final", 5),
}
FASE_CAMPEON = ("Campeón", 6)

# --- Selecciones que no corresponden 1 a 1 con un país del Banco Mundial ----
# Todo se identifica por el ID de la selección (no por el código de país),
# porque West Germany comparte el código DEU con la Alemania actual.
#
# Aproximaciones: se usa el PIB per cápita del país que las contiene hoy como
# aproximación de su nivel de vida, pero NUNCA su población (sería falsa).
#   - Naciones del Reino Unido: compiten por separado en fútbol, pero el
#     Banco Mundial solo publica el Reino Unido completo (GBR).
#   - Alemania Occidental: era la mayor parte de la Alemania unificada (DEU).
APROXIMACIONES = {
    "T-28": "GBR",   # England
    "T-64": "GBR",   # Scotland
    "T-85": "GBR",   # Wales
    "T-52": "GBR",   # Northern Ireland
    "T-86": "DEU",   # West Germany
}

# Estados que ya no existen y no tienen un equivalente razonable.
# (Alemania Oriental tenía una economía muy distinta de la Alemania actual.)
ESTADOS_HISTORICOS = {
    "T-24": "East Germany",
    "T-72": "Soviet Union",
    "T-21": "Czechoslovakia",
    "T-87": "Yugoslavia",
    "T-67": "Serbia and Montenegro",
}

# Nombres de sede que no coinciden con el nombre de la selección
SEDES_A_SELECCION = {"Korea": "South Korea"}

CALIDAD_DIRECTO = "directo"
CALIDAD_APROXIMADO = "aproximado (solo PIB per cápita)"
CALIDAD_HISTORICO = "estado histórico sin equivalente"
CALIDAD_SIN_DATO = "sin dato en el Banco Mundial"

NIVELES_ECONOMICOS = ["Q1 - más bajo", "Q2 - medio bajo", "Q3 - medio alto", "Q4 - más alto"]


# ---------------------------------------------------------------------------
# Limpieza de cada fuente por separado
# ---------------------------------------------------------------------------

def limpiar_rendimiento(df: pd.DataFrame) -> pd.DataFrame:
    """Limpia la salida de la Pieza 1 (fuente SQL)."""
    df = df.copy()

    # 4) Solo Mundiales con datos económicos disponibles
    antes = len(df)
    df = df[df["anio"] >= ANIO_INICIO_API]
    log.info("Mundiales anteriores a %d excluidos: %d filas", ANIO_INICIO_API, antes - len(df))

    # 5) Normalizar fases
    fase = df["fase_alcanzada"].str.strip().str.lower()
    desconocidas = set(fase) - set(CATALOGO_FASES)
    if desconocidas:
        raise ValueError(f"Fases no reconocidas en la fuente SQL: {desconocidas}")
    df["fase_alcanzada"] = fase.map(lambda f: CATALOGO_FASES[f][0])
    df["orden_fase"] = fase.map(lambda f: CATALOGO_FASES[f][1])
    campeon = df["es_campeon"] == 1
    df.loc[campeon, "fase_alcanzada"] = FASE_CAMPEON[0]
    df.loc[campeon, "orden_fase"] = FASE_CAMPEON[1]

    # Columnas calculadas con la información deportiva
    df["puntos"] = 3 * df["ganados"] + df["empatados"]          # criterio FIFA actual
    df["puntos_por_partido"] = (df["puntos"] / df["partidos"]).round(3)
    df["diferencia_goles"] = df["goles_favor"] - df["goles_contra"]
    df["es_sede"] = df.apply(_es_sede, axis=1).astype(int)

    return df.drop(columns=["partidos_segun_fuente"])


def _es_sede(fila: pd.Series) -> bool:
    sedes = [SEDES_A_SELECCION.get(s.strip(), s.strip()) for s in fila["pais_sede"].split(",")]
    return fila["seleccion"] in sedes


def limpiar_banco_mundial(df: pd.DataFrame) -> pd.DataFrame:
    """Limpia la salida de la Pieza 2 (API)."""
    df = df.copy()
    # Agrupaciones regionales sin código ISO3 no sirven para unir con países
    df = df[df["codigo_iso3"].fillna("").str.len() == 3]
    df["anio"] = df["anio"].astype("int64")
    # Un PIB o una población <= 0 es un error, no un dato
    for col in ("pib_per_capita_usd", "poblacion"):
        df.loc[df[col] <= 0, col] = np.nan
    return df


# ---------------------------------------------------------------------------
# Unión de las fuentes
# ---------------------------------------------------------------------------

def asignar_codigo_banco_mundial(df: pd.DataFrame, codigos_validos: set[str]) -> pd.DataFrame:
    """Decide qué código del Banco Mundial le corresponde a cada selección."""
    df = df.copy()
    historico = df["id_seleccion"].isin(ESTADOS_HISTORICOS)
    aproximado = df["id_seleccion"].isin(APROXIMACIONES)

    df["codigo_banco_mundial"] = df["codigo_pais"]
    df.loc[aproximado, "codigo_banco_mundial"] = df.loc[aproximado, "id_seleccion"].map(APROXIMACIONES)
    df.loc[historico, "codigo_banco_mundial"] = None
    sin_pais = ~df["codigo_banco_mundial"].isin(codigos_validos)
    df.loc[sin_pais, "codigo_banco_mundial"] = None

    df["calidad_dato_economico"] = CALIDAD_DIRECTO
    df.loc[aproximado, "calidad_dato_economico"] = CALIDAD_APROXIMADO
    df.loc[historico | (sin_pais & ~aproximado), "calidad_dato_economico"] = CALIDAD_HISTORICO
    return df


def _dato_mas_cercano(izquierda: pd.DataFrame, bm: pd.DataFrame, columna: str) -> pd.DataFrame:
    """Trae `columna` del año más cercano disponible (±TOLERANCIA_ANIOS) por país."""
    serie = (bm.loc[bm[columna].notna(), ["codigo_iso3", "anio", columna]]
             .rename(columns={"codigo_iso3": "codigo_banco_mundial", "anio": "anio_dato"})
             .sort_values("anio_dato"))
    con_codigo = izquierda[izquierda["codigo_banco_mundial"].notna()].sort_values("anio")

    unido = pd.merge_asof(
        con_codigo[["id_torneo", "id_seleccion", "codigo_banco_mundial", "anio"]],
        serie, left_on="anio", right_on="anio_dato", by="codigo_banco_mundial",
        direction="nearest", tolerance=TOLERANCIA_ANIOS,
    )
    return unido[["id_torneo", "id_seleccion", columna, "anio_dato"]].rename(
        columns={"anio_dato": f"anio_dato_{columna}"})


def unir_fuentes(rendimiento: pd.DataFrame, bm: pd.DataFrame) -> pd.DataFrame:
    df = asignar_codigo_banco_mundial(rendimiento, set(bm["codigo_iso3"]))
    filas_antes = len(df)

    for columna in ("pib_per_capita_usd", "poblacion"):
        df = df.merge(_dato_mas_cercano(df, bm, columna),
                      on=["id_torneo", "id_seleccion"], how="left",
                      validate="one_to_one")  # falla si la unión duplicara filas

    if len(df) != filas_antes or df.duplicated(["id_torneo", "id_seleccion"]).any():
        raise RuntimeError("La unión de fuentes duplicó o perdió filas.")

    # La población del país contenedor no representa a la selección (Gales != Reino Unido)
    aproximado = df["calidad_dato_economico"] == CALIDAD_APROXIMADO
    df.loc[aproximado, ["poblacion", "anio_dato_poblacion"]] = np.nan

    sin_pib = (df["calidad_dato_economico"] == CALIDAD_DIRECTO) & df["pib_per_capita_usd"].isna()
    df.loc[sin_pib, "calidad_dato_economico"] = CALIDAD_SIN_DATO

    usados_otro_anio = (df["anio_dato_pib_per_capita_usd"].notna()
                        & (df["anio_dato_pib_per_capita_usd"] != df["anio"])).sum()
    log.info("Datos de PIB tomados de un año cercano (±%d): %d filas",
             TOLERANCIA_ANIOS, usados_otro_anio)
    return df


# ---------------------------------------------------------------------------
# Columnas calculadas que combinan ambas fuentes
# ---------------------------------------------------------------------------

def _cuartil(serie: pd.Series) -> pd.Series:
    validos = serie.dropna()
    if validos.nunique() < 4:
        return pd.Series(pd.NA, index=serie.index, dtype="object")
    return pd.qcut(serie, 4, labels=NIVELES_ECONOMICOS).astype("object")


def agregar_columnas_combinadas(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["poblacion_millones"] = (df["poblacion"] / 1e6).round(3)

    # PIB relativo: 1.0 = igual a la mediana de los participantes de ESE Mundial.
    # Compara economías dentro de una misma época y evita mezclar dólares de 1962 y 2022.
    mediana = df.groupby("id_torneo")["pib_per_capita_usd"].transform("median")
    df["pib_relativo_mundial"] = (df["pib_per_capita_usd"] / mediana).round(3)

    df["nivel_economico_mundial"] = (
        df.groupby("id_torneo", group_keys=False)["pib_per_capita_usd"].apply(_cuartil)
    )

    # ¿Cuánto rinde una selección para su tamaño? (Costa Rica vs. Brasil, p. ej.)
    df["puntos_por_millon_hab"] = (df["puntos"] / df["poblacion_millones"]).round(3)
    return df


def resumir_torneos(resumen: pd.DataFrame, selecciones: pd.DataFrame) -> pd.DataFrame:
    """Agrega al resumen de cada Mundial el contexto económico de sus participantes."""
    economia = selecciones.groupby("id_torneo").agg(
        pib_pc_mediano_participantes=("pib_per_capita_usd", "median"),
        poblacion_total_participantes_millones=("poblacion_millones", "sum"),
        participantes_con_dato_economico=("pib_per_capita_usd", "count"),
    ).round(2)
    campeones = (selecciones[selecciones["es_campeon"] == 1]
                 .set_index("id_torneo")[["pib_relativo_mundial", "nivel_economico_mundial"]]
                 .add_prefix("campeon_"))
    resultado = (resumen[resumen["anio"] >= ANIO_INICIO_API]
                 .merge(economia, on="id_torneo", how="left", validate="one_to_one")
                 .merge(campeones, on="id_torneo", how="left", validate="one_to_one"))
    return resultado


# ---------------------------------------------------------------------------
# Punto de entrada de la Pieza 3
# ---------------------------------------------------------------------------

COLUMNAS_FINALES = [
    # Identificación
    "id_torneo", "anio", "pais_sede", "id_seleccion", "seleccion", "codigo_pais",
    "confederacion", "es_sede",
    # Rendimiento deportivo (fuente SQL)
    "fase_alcanzada", "orden_fase", "es_campeon", "partidos", "ganados", "empatados",
    "perdidos", "goles_favor", "goles_contra", "diferencia_goles", "puntos",
    "puntos_por_partido",
    # Economía (fuente API)
    "codigo_banco_mundial", "pib_per_capita_usd", "anio_dato_pib_per_capita_usd",
    "poblacion_millones", "anio_dato_poblacion", "calidad_dato_economico",
    # Combinación de ambas fuentes
    "pib_relativo_mundial", "nivel_economico_mundial", "puntos_por_millon_hab",
]


def transformar(datos_sql: dict[str, pd.DataFrame], datos_api: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Recibe la salida de las Piezas 1 y 2 y devuelve los datos listos para la Pieza 4."""
    rendimiento = limpiar_rendimiento(datos_sql["rendimiento_selecciones"])
    bm = limpiar_banco_mundial(datos_api)

    selecciones = agregar_columnas_combinadas(unir_fuentes(rendimiento, bm))
    selecciones = (selecciones[COLUMNAS_FINALES]
                   .astype({"anio_dato_pib_per_capita_usd": "Int64",
                            "anio_dato_poblacion": "Int64"})
                   .sort_values(["anio", "orden_fase", "puntos"], ascending=[True, False, False])
                   .reset_index(drop=True))

    torneos = resumir_torneos(datos_sql["resumen_torneos"], selecciones)

    _reportar_calidad(selecciones)
    return {"selecciones_mundial": selecciones, "resumen_torneos": torneos}


def _reportar_calidad(df: pd.DataFrame) -> None:
    log.info("Resultado: %d filas (Mundial-selección), %d Mundiales, %d selecciones",
             len(df), df["id_torneo"].nunique(), df["id_seleccion"].nunique())
    for calidad, cantidad in df["calidad_dato_economico"].value_counts().items():
        log.info("  calidad '%s': %d filas", calidad, cantidad)


if __name__ == "__main__":
    from src import extract_api, extract_sql

    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    pd.set_option("display.width", 200, "display.max_columns", 30)

    resultado = transformar(extract_sql.extraer(), extract_api.extraer())
    sel = resultado["selecciones_mundial"]

    print("\n=== Costa Rica: deporte + economía ===")
    print(sel.loc[sel["seleccion"] == "Costa Rica",
                  ["anio", "fase_alcanzada", "puntos", "pib_per_capita_usd",
                   "pib_relativo_mundial", "nivel_economico_mundial",
                   "poblacion_millones", "puntos_por_millon_hab"]].to_string(index=False))

    print("\n=== Casos especiales de calidad de datos ===")
    print(sel.loc[sel["calidad_dato_economico"] != CALIDAD_DIRECTO,
                  ["anio", "seleccion", "calidad_dato_economico", "pib_per_capita_usd",
                   "poblacion_millones"]].drop_duplicates("seleccion").to_string(index=False))

    print("\n=== Campeones y su nivel económico en su Mundial ===")
    print(resultado["resumen_torneos"][["anio", "campeon", "pib_pc_mediano_participantes",
                                        "campeon_pib_relativo_mundial",
                                        "campeon_nivel_economico_mundial"]].to_string(index=False))
