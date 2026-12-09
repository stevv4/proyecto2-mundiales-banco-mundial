"""Ejecuta las cinco piezas del proyecto desde la raíz del repositorio."""
import argparse
import logging

from src import analyze, extract_api, extract_sql, load, transform
from src.config import CARPETA_SALIDAS


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refrescar", action="store_true",
                        help="Intenta consultar el Banco Mundial aunque la caché esté vigente.")
    opciones = parser.parse_args()

    datos_sql = extract_sql.extraer()
    datos_api = extract_api.extraer(refrescar=opciones.refrescar)
    datos = transform.transformar(datos_sql, datos_api)
    load.cargar(datos)
    analyze.generar_informe(CARPETA_SALIDAS)
    logging.info("Informe disponible en %s", CARPETA_SALIDAS / "informe.md")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    main()
