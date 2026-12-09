"""Pieza 4: persiste los resultados en SQLite y en CSV."""
from contextlib import closing
import logging
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

import pandas as pd

from src.config import RUTA_BD, CARPETA_SALIDAS

log = logging.getLogger(__name__)
TABLAS_RESULTADO = ("selecciones_mundial", "resumen_torneos")


def cargar(datos: dict[str, pd.DataFrame]) -> None:
    CARPETA_SALIDAS.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=CARPETA_SALIDAS) as temporal:
        archivos = []
        for nombre in TABLAS_RESULTADO:
            archivo = Path(temporal) / f"{nombre}.csv"
            datos[nombre].to_csv(archivo, index=False, encoding="utf-8-sig")
            archivos.append(archivo)

        # to_sql confirma cada escritura por separado. Preparamos las tablas en
        # una base temporal y publicamos las dos en una sola transacción.
        staging = Path(temporal) / "carga.db"
        with closing(sqlite3.connect(staging)) as conexion:
            for nombre in TABLAS_RESULTADO:
                datos[nombre].to_sql(nombre, conexion, index=False)

        with closing(sqlite3.connect(RUTA_BD)) as conexion, conexion:
            conexion.execute("ATTACH DATABASE ? AS carga", (str(staging),))
            conexion.execute("BEGIN IMMEDIATE")
            for nombre in TABLAS_RESULTADO:
                tabla = f"resultado_{nombre}"
                conexion.execute(f"DROP TABLE IF EXISTS {tabla}")
                conexion.execute(f"CREATE TABLE {tabla} AS SELECT * FROM carga.{nombre}")

        for archivo in archivos:
            archivo.replace(CARPETA_SALIDAS / archivo.name)

    for nombre in TABLAS_RESULTADO:
        log.info("resultado_%s y %s.csv: %d filas", nombre, nombre, len(datos[nombre]))
