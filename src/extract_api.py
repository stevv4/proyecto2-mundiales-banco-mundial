"""PIEZA 2 - EXTRACT: API REST pública del Banco Mundial.

Consulta por internet (HTTP GET con `requests`) dos indicadores económicos de
todos los países, año por año, interpreta la respuesta JSON y la entrega como
DataFrame de pandas con UNA fila por (país, año).

Cómo responde la API (formato JSON documentado):
    [
      {"page": 1, "pages": 1, "per_page": 20000, "total": 16758, ...},  <- metadatos
      [ {"indicator": {"id": "SP.POP.TOTL", ...},                       <- registros
         "country": {"id": "CR", "value": "Costa Rica"},
         "countryiso3code": "CRI", "date": "2022", "value": 5081765, ...},
        ... ]
    ]
Si algo falla, la API responde con HTTP 200 y un mensaje de error:
    [ {"message": [{"id": "120", "key": "Invalid value", "value": "..."}]} ]

Qué puede salir mal con una API real y cómo lo manejamos:
- No responde o tarda       -> timeout explícito (nunca esperamos para siempre).
- Falla temporal (429, 5xx) -> reintentos automáticos con espera creciente.
- Responde con error        -> se valida la estructura del JSON y se lanza un
                               error claro (`ErrorAPI`), en vez de un KeyError raro.
- Cambia el formato         -> la misma validación detecta campos faltantes.
- Sin internet en la demo   -> caché local: si la descarga falla y existe una
                               copia anterior, se usa esa copia y se avisa.
- Muchas páginas            -> se recorren todas usando los metadatos `pages`.

Uso (desde la carpeta raíz del proyecto):
    python -m src.extract_api              # usa la caché si está vigente
    python -m src.extract_api --refrescar  # fuerza descargar de la API
"""
from __future__ import annotations

import argparse
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from src.config import (
    ANIO_FIN_API,
    ANIO_INICIO_API,
    CARPETA_CACHE_API,
    DIAS_VIGENCIA_CACHE,
    INDICADORES_BANCO_MUNDIAL,
    REINTENTOS_HTTP,
    TIMEOUT_SEGUNDOS,
    URL_BASE_BANCO_MUNDIAL,
)

log = logging.getLogger(__name__)

REGISTROS_POR_PAGINA = 20000  # el máximo práctico: casi siempre basta 1 página


class ErrorAPI(RuntimeError):
    """La API respondió, pero con un error o con un formato inesperado."""


# ---------------------------------------------------------------------------
# Cliente HTTP
# ---------------------------------------------------------------------------

def crear_sesion() -> requests.Session:
    """Sesión HTTP con reintentos automáticos ante fallas temporales del servidor."""
    reintentos = Retry(
        total=REINTENTOS_HTTP,
        backoff_factor=1,                       # espera 1 s, 2 s, 4 s...
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
    )
    sesion = requests.Session()
    sesion.mount("https://", HTTPAdapter(max_retries=reintentos))
    sesion.headers.update({"User-Agent": "BIS08-Proyecto2/1.0 (proyecto academico)"})
    return sesion


def _validar_pagina(datos: object, indicador: str) -> tuple[dict, list]:
    """Comprueba que el JSON tenga la forma documentada y devuelve (metadatos, registros)."""
    if not isinstance(datos, list) or not datos:
        raise ErrorAPI(f"[{indicador}] Respuesta inesperada: se esperaba una lista JSON.")

    metadatos = datos[0]
    if isinstance(metadatos, dict) and "message" in metadatos:
        detalle = "; ".join(m.get("value", str(m)) for m in metadatos["message"])
        raise ErrorAPI(f"[{indicador}] La API respondió con un error: {detalle}")

    if len(datos) != 2 or not isinstance(metadatos, dict) or "pages" not in metadatos:
        raise ErrorAPI(f"[{indicador}] Formato desconocido (¿cambió la API?).")

    registros = datos[1] or []  # la API manda null cuando no hay datos
    return metadatos, registros


def descargar_indicador(indicador: str, sesion: requests.Session | None = None) -> list[dict]:
    """Descarga TODAS las páginas de un indicador y devuelve la lista de registros crudos."""
    sesion = sesion or crear_sesion()
    url = f"{URL_BASE_BANCO_MUNDIAL}/country/all/indicator/{indicador}"
    parametros = {
        "format": "json",
        "date": f"{ANIO_INICIO_API}:{ANIO_FIN_API}",
        "per_page": REGISTROS_POR_PAGINA,
        "page": 1,
    }

    registros: list[dict] = []
    while True:
        respuesta = sesion.get(url, params=parametros, timeout=TIMEOUT_SEGUNDOS)
        respuesta.raise_for_status()  # 4xx/5xx que sobrevivieron a los reintentos
        try:
            datos = respuesta.json()
        except ValueError as error:
            raise ErrorAPI(f"[{indicador}] La respuesta no es JSON válido.") from error

        metadatos, pagina = _validar_pagina(datos, indicador)
        registros.extend(pagina)
        log.info("[%s] página %s de %s (%d registros)",
                 indicador, metadatos["page"], metadatos["pages"], len(pagina))

        if int(metadatos["page"]) >= int(metadatos["pages"]):
            break
        parametros["page"] += 1

    total_esperado = int(metadatos.get("total", len(registros)))
    if len(registros) != total_esperado:
        raise ErrorAPI(f"[{indicador}] Llegaron {len(registros)} registros, "
                       f"la API anunció {total_esperado}.")
    return registros


# ---------------------------------------------------------------------------
# Caché local
# ---------------------------------------------------------------------------

def _ruta_cache(indicador: str, carpeta: Path) -> Path:
    return carpeta / f"{indicador}.json"


def _leer_cache(ruta: Path) -> tuple[list[dict], datetime]:
    contenido = json.loads(ruta.read_text(encoding="utf-8"))
    return contenido["registros"], datetime.fromisoformat(contenido["descargado_en"])


def _guardar_cache(ruta: Path, indicador: str, registros: list[dict]) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    contenido = {
        "indicador": indicador,
        "fuente": f"{URL_BASE_BANCO_MUNDIAL}/country/all/indicator/{indicador}",
        "rango_anios": [ANIO_INICIO_API, ANIO_FIN_API],
        "descargado_en": datetime.now().isoformat(timespec="seconds"),
        "registros": registros,
    }
    ruta.write_text(json.dumps(contenido, ensure_ascii=False), encoding="utf-8")


def obtener_indicador(indicador: str, refrescar: bool = False,
                      carpeta_cache: Path = CARPETA_CACHE_API,
                      sesion: requests.Session | None = None) -> list[dict]:
    """Devuelve los registros de un indicador desde la caché o desde la API.

    1. Si hay caché vigente y no se pidió refrescar -> se usa la caché.
    2. Si no, se descarga de la API y se actualiza la caché.
    3. Si la descarga falla pero existe una caché (aunque sea vieja) -> se usa
       y se avisa. Si no hay caché, el error se propaga con un mensaje claro.
    """
    ruta = _ruta_cache(indicador, carpeta_cache)

    if ruta.exists() and not refrescar:
        registros, fecha = _leer_cache(ruta)
        if datetime.now() - fecha < timedelta(days=DIAS_VIGENCIA_CACHE):
            log.info("[%s] usando caché del %s", indicador, fecha.date())
            return registros

    try:
        registros = descargar_indicador(indicador, sesion)
    except (requests.RequestException, ErrorAPI) as error:
        if ruta.exists():
            registros, fecha = _leer_cache(ruta)
            log.warning("[%s] No se pudo consultar la API (%s). "
                        "Se usa la copia guardada del %s.", indicador, error, fecha.date())
            return registros
        raise ErrorAPI(f"[{indicador}] No se pudo consultar la API y no hay copia "
                       f"guardada. Revise la conexión a internet. Detalle: {error}") from error

    _guardar_cache(ruta, indicador, registros)
    log.info("[%s] %d registros descargados y guardados en caché", indicador, len(registros))
    return registros


# ---------------------------------------------------------------------------
# JSON -> DataFrame
# ---------------------------------------------------------------------------

def registros_a_dataframe(registros: list[dict], indicador: str) -> pd.DataFrame:
    """Convierte los registros JSON (anidados) en una tabla larga y plana."""
    if not registros:
        raise ErrorAPI(f"[{indicador}] No llegó ningún registro.")

    df = pd.json_normalize(registros)  # aplana {"country": {"value": ..}} -> "country.value"
    faltantes = {"countryiso3code", "country.value", "date", "value"} - set(df.columns)
    if faltantes:
        raise ErrorAPI(f"[{indicador}] Faltan campos esperados en el JSON: {faltantes}")

    df = df.rename(columns={
        "countryiso3code": "codigo_iso3",
        "country.value": "pais_banco_mundial",
        "date": "anio",
        "value": "valor",
    })[["codigo_iso3", "pais_banco_mundial", "anio", "valor"]]

    df["anio"] = pd.to_numeric(df["anio"], errors="coerce").astype("Int64")
    df["valor"] = pd.to_numeric(df["valor"], errors="coerce")  # null de la API -> NaN
    df["indicador"] = INDICADORES_BANCO_MUNDIAL.get(indicador, indicador)
    return df


def extraer(refrescar: bool = False,
            carpeta_cache: Path = CARPETA_CACHE_API,
            sesion: requests.Session | None = None) -> pd.DataFrame:
    """Punto de entrada de la Pieza 2 para el pipeline completo.

    Devuelve una tabla ANCHA con una fila por (codigo_iso3, anio) y una columna
    por indicador. Los valores faltantes que reporta la propia API se dejan como
    NaN a propósito: decidir qué hacer con ellos es trabajo de la Pieza 3.
    """
    sesion = sesion or crear_sesion()
    largas = [
        registros_a_dataframe(
            obtener_indicador(codigo, refrescar, carpeta_cache, sesion), codigo
        )
        for codigo in INDICADORES_BANCO_MUNDIAL
    ]
    larga = pd.concat(largas, ignore_index=True)

    # Se incluye el nombre en la llave porque algunas agrupaciones regionales
    # del Banco Mundial pueden venir sin código ISO3.
    claves = ["codigo_iso3", "pais_banco_mundial", "anio"]
    duplicados = larga.duplicated(claves + ["indicador"]).sum()
    if duplicados:
        raise ErrorAPI(f"La API devolvió {duplicados} registros repetidos (país, año, indicador).")

    # De formato largo (1 fila por indicador) a ancho (1 columna por indicador).
    # set_index + unstack conserva los NaN, a diferencia de pivot_table.
    ancha = (
        larga.set_index(claves + ["indicador"])["valor"]
        .unstack("indicador")
        .reset_index()
        .rename_axis(columns=None)
    )
    log.info("Banco Mundial: %d filas (país-año), %d países/agrupaciones, años %s-%s",
             len(ancha), ancha["codigo_iso3"].nunique(),
             ancha["anio"].min(), ancha["anio"].max())
    return ancha


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Pieza 2: extrae datos del Banco Mundial.")
    parser.add_argument("--refrescar", action="store_true",
                        help="ignora la caché y descarga de nuevo desde la API")
    argumentos = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    pd.set_option("display.width", 160, "display.max_columns", 20)

    try:
        tabla = extraer(refrescar=argumentos.refrescar)
    except ErrorAPI as error:
        log.error("%s", error)
        raise SystemExit(1)

    print("\n=== Ejemplo: Costa Rica en años de Mundial ===")
    print(tabla.query("codigo_iso3 == 'CRI' and anio in [1990, 2002, 2006, 2014, 2018, 2022]")
          .to_string(index=False))

    print("\n=== Valores faltantes que reporta la API (por columna) ===")
    print(tabla[list(INDICADORES_BANCO_MUNDIAL.values())].isna().sum().to_string())
