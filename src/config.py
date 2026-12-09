"""Configuración central del pipeline: rutas y constantes compartidas.

Todas las rutas se calculan a partir de la ubicación de este archivo, así el
proyecto corre igual en Windows, macOS o Linux y desde cualquier carpeta.
"""
from pathlib import Path

# Carpeta raíz del proyecto (la que contiene src/, sql/ y datos/)
RAIZ = Path(__file__).resolve().parent.parent

# --- Fuente 1: base de datos SQL propia ---
CARPETA_DATOS = RAIZ / "datos"
CARPETA_FUENTE_CSV = CARPETA_DATOS / "fuente_fjelstul"
RUTA_BD = CARPETA_DATOS / "mundiales.db"
RUTA_ESQUEMA = RAIZ / "sql" / "esquema.sql"

# --- Fuente 2: API pública del Banco Mundial (sin cuenta ni API key) ---
# Documentación: https://datahelpdesk.worldbank.org/knowledgebase/articles/889392
URL_BASE_BANCO_MUNDIAL = "https://api.worldbank.org/v2"

# Indicadores que pedimos: código oficial del Banco Mundial -> nombre de columna
INDICADORES_BANCO_MUNDIAL = {
    "NY.GDP.PCAP.CD": "pib_per_capita_usd",   # PIB per cápita (US$ a precios actuales)
    "SP.POP.TOTL": "poblacion",               # Población total
}

# El Banco Mundial publica series desde 1960; el último Mundial de la base es 2022.
ANIO_INICIO_API = 1960
ANIO_FIN_API = 2022

# Caché local de las respuestas crudas de la API (JSON tal como llegó)
CARPETA_CACHE_API = CARPETA_DATOS / "cache_api"
DIAS_VIGENCIA_CACHE = 30          # después de esto se intenta descargar de nuevo

# Parámetros de red
TIMEOUT_SEGUNDOS = (5, 30)        # (conectar, leer)
REINTENTOS_HTTP = 3

# Resultados generados por las piezas 4 y 5.
CARPETA_SALIDAS = RAIZ / "salidas"
