"""Pruebas de la Pieza 2 (API del Banco Mundial) SIN usar internet.

Se reemplaza la sesión HTTP por una "sesión falsa" que devuelve respuestas con
el mismo formato JSON que la API real. Así se pueden probar los casos que en la
vida real son difíciles de provocar: errores de la API, caídas de red, varias
páginas, caché vieja, etc.

Uso (desde la carpeta raíz del proyecto):
    python -m unittest discover -s tests -v
"""
import json
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

import requests

from src import extract_api as api


# --------------------------------------------------------------------- utilidades

def registro(indicador, iso3, pais, anio, valor):
    """Un registro con la misma forma que los que manda la API real."""
    return {
        "indicator": {"id": indicador, "value": "..."},
        "country": {"id": iso3[:2], "value": pais},
        "countryiso3code": iso3,
        "date": str(anio),
        "value": valor,
        "unit": "", "obs_status": "", "decimal": 0,
    }


def pagina(registros, pagina_actual=1, paginas=1, total=None):
    meta = {"page": pagina_actual, "pages": paginas, "per_page": 20000,
            "total": len(registros) if total is None else total,
            "sourceid": "2", "lastupdated": "2026-11-11"}
    return [meta, registros]


class RespuestaFalsa:
    def __init__(self, datos, estado=200):
        self._datos, self.status_code = datos, estado

    def json(self):
        if isinstance(self._datos, Exception):
            raise self._datos
        return self._datos

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


class SesionFalsa:
    """Devuelve respuestas según (indicador, número de página)."""

    def __init__(self, respuestas=None, error=None):
        self.respuestas, self.error, self.llamadas = respuestas or {}, error, []

    def get(self, url, params=None, timeout=None):
        assert timeout is not None, "Toda petición debe llevar timeout"
        indicador = url.rsplit("/", 1)[-1]
        self.llamadas.append((indicador, params["page"]))
        if self.error:
            raise self.error
        return self.respuestas[(indicador, params["page"])]


PIB, POB = "NY.GDP.PCAP.CD", "SP.POP.TOTL"


def sesion_normal():
    return SesionFalsa({
        (PIB, 1): RespuestaFalsa(pagina([
            registro(PIB, "CRI", "Costa Rica", 2022, 13365.4),
            registro(PIB, "CRI", "Costa Rica", 2018, None),   # faltante real de la API
        ])),
        (POB, 1): RespuestaFalsa(pagina([
            registro(POB, "CRI", "Costa Rica", 2022, 5081765),
            registro(POB, "CRI", "Costa Rica", 2018, 4999441),
        ])),
    })


# --------------------------------------------------------------------- pruebas

class TestExtractAPI(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.cache = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_json_se_convierte_en_tabla_ancha(self):
        df = api.extraer(carpeta_cache=self.cache, sesion=sesion_normal())
        self.assertEqual(len(df), 2)  # 1 fila por (país, año)
        self.assertEqual(
            set(df.columns),
            {"codigo_iso3", "pais_banco_mundial", "anio", "pib_per_capita_usd", "poblacion"},
        )
        fila_2022 = df[df["anio"] == 2022].iloc[0]
        self.assertAlmostEqual(fila_2022["pib_per_capita_usd"], 13365.4)
        self.assertEqual(fila_2022["poblacion"], 5081765)

    def test_valor_null_de_la_api_queda_como_nan(self):
        df = api.extraer(carpeta_cache=self.cache, sesion=sesion_normal())
        self.assertTrue(df.loc[df["anio"] == 2018, "pib_per_capita_usd"].isna().all())

    def test_recorre_todas_las_paginas(self):
        sesion = SesionFalsa({
            (POB, 1): RespuestaFalsa(pagina([registro(POB, "CRI", "Costa Rica", 2021, 1)],
                                            1, 2, total=2)),
            (POB, 2): RespuestaFalsa(pagina([registro(POB, "CRI", "Costa Rica", 2022, 2)],
                                            2, 2, total=2)),
        })
        registros = api.descargar_indicador(POB, sesion)
        self.assertEqual(len(registros), 2)
        self.assertEqual(sesion.llamadas, [(POB, 1), (POB, 2)])

    def test_mensaje_de_error_de_la_api_lanza_ErrorAPI(self):
        error = [{"message": [{"id": "120", "key": "Invalid value",
                               "value": "The provided parameter value is not valid"}]}]
        sesion = SesionFalsa({(POB, 1): RespuestaFalsa(error)})
        with self.assertRaisesRegex(api.ErrorAPI, "not valid"):
            api.descargar_indicador(POB, sesion)

    def test_formato_inesperado_lanza_ErrorAPI(self):
        sesion = SesionFalsa({(POB, 1): RespuestaFalsa({"cambio": "de formato"})})
        with self.assertRaises(api.ErrorAPI):
            api.descargar_indicador(POB, sesion)

    def test_respuesta_que_no_es_json_lanza_ErrorAPI(self):
        sesion = SesionFalsa({(POB, 1): RespuestaFalsa(ValueError("no es JSON"))})
        with self.assertRaises(api.ErrorAPI):
            api.descargar_indicador(POB, sesion)

    def test_error_http_que_sobrevive_reintentos(self):
        sesion = SesionFalsa({(POB, 1): RespuestaFalsa(None, estado=503)})
        with self.assertRaises(requests.HTTPError):
            api.descargar_indicador(POB, sesion)

    def test_segunda_ejecucion_usa_cache_y_no_llama_a_la_api(self):
        api.extraer(carpeta_cache=self.cache, sesion=sesion_normal())
        sin_red = SesionFalsa(error=AssertionError("no debía llamar a la API"))
        df = api.extraer(carpeta_cache=self.cache, sesion=sin_red)
        self.assertEqual(len(df), 2)
        self.assertEqual(sin_red.llamadas, [])

    def test_sin_internet_usa_cache_vieja(self):
        api.extraer(carpeta_cache=self.cache, sesion=sesion_normal())
        # Envejecemos la caché para obligar a intentar descargar
        for archivo in self.cache.glob("*.json"):
            contenido = json.loads(archivo.read_text(encoding="utf-8"))
            contenido["descargado_en"] = (datetime.now() - timedelta(days=365)).isoformat()
            archivo.write_text(json.dumps(contenido), encoding="utf-8")

        sin_red = SesionFalsa(error=requests.ConnectionError("sin internet"))
        with self.assertLogs(api.log, level="WARNING"):
            df = api.extraer(carpeta_cache=self.cache, sesion=sin_red)
        self.assertEqual(len(df), 2)

    def test_sin_internet_y_sin_cache_da_error_claro(self):
        sin_red = SesionFalsa(error=requests.ConnectionError("sin internet"))
        with self.assertRaisesRegex(api.ErrorAPI, "conexión a internet"):
            api.extraer(carpeta_cache=self.cache, sesion=sin_red)

    def test_refrescar_ignora_la_cache(self):
        api.extraer(carpeta_cache=self.cache, sesion=sesion_normal())
        sesion = sesion_normal()
        api.extraer(refrescar=True, carpeta_cache=self.cache, sesion=sesion)
        self.assertEqual(len(sesion.llamadas), 2)  # una por indicador


if __name__ == "__main__":
    unittest.main()
