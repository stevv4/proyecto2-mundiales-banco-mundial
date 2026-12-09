"""Pruebas de la Pieza 3 (Transform) con datos pequeños hechos a mano.

Uso (desde la carpeta raíz del proyecto):
    python -m unittest discover -s tests -v
"""
import unittest

import numpy as np
import pandas as pd

from src import transform as tr


def fila_sql(id_sel, nombre, codigo, anio=2014, fase="group stage", campeon=0,
             g=1, e=1, p=1, sede="Brazil", torneo=None):
    return {
        "id_torneo": torneo or f"WC-{anio}", "anio": anio, "rama": "masculino",
        "pais_sede": sede, "id_seleccion": id_sel, "seleccion": nombre,
        "codigo_pais": codigo, "confederacion": "UEFA", "fase_alcanzada": fase,
        "partidos_segun_fuente": g + e + p, "es_campeon": campeon,
        "partidos": g + e + p, "ganados": g, "empatados": e, "perdidos": p,
        "goles_favor": 3, "goles_contra": 2,
    }


def datos_sql(filas):
    rendimiento = pd.DataFrame(filas)
    resumen = (rendimiento.groupby(["id_torneo", "anio"], as_index=False)
               .agg(pais_sede=("pais_sede", "first"))
               .assign(rama="masculino", campeon="x", cantidad_equipos=32, partidos=64,
                       goles_totales=150, promedio_goles_partido=2.3,
                       definiciones_por_penales=2))
    return {"rendimiento_selecciones": rendimiento, "resumen_torneos": resumen}


def datos_api(filas):
    return pd.DataFrame(filas, columns=["codigo_iso3", "pais_banco_mundial", "anio",
                                        "pib_per_capita_usd", "poblacion"])


# Un Mundial 2014 mínimo: 4 selecciones con dato directo + casos especiales
SQL_BASE = [
    fila_sql("T-17", "Costa Rica", "CRI", fase="quarter-finals", g=2, e=3, p=0),
    fila_sql("T-09", "Brazil", "BRA", fase="semi-finals"),
    fila_sql("T-31", "Germany", "DEU", fase="final", campeon=1, g=6, e=1, p=0),
    fila_sql("T-03", "Argentina", "ARG", fase="final"),
    fila_sql("T-28", "England", "ENG"),
]
API_BASE = [
    ("CRI", "Costa Rica", 2014, 10_000.0, 5_000_000),
    ("BRA", "Brazil", 2014, 12_000.0, 200_000_000),
    ("DEU", "Germany", 2014, 48_000.0, 81_000_000),
    ("ARG", "Argentina", 2014, 13_000.0, 43_000_000),
    ("GBR", "United Kingdom", 2014, 47_000.0, 65_000_000),
    ("DEU", "Germany", 1974, 5_600.0, 78_900_000),
]


class TestTransform(unittest.TestCase):

    def ejecutar(self, sql=SQL_BASE, api=API_BASE):
        return tr.transformar(datos_sql(sql), datos_api(api))["selecciones_mundial"]

    def fila(self, df, nombre):
        return df[df["seleccion"] == nombre].iloc[0]

    def test_la_union_no_duplica_ni_pierde_filas(self):
        df = self.ejecutar()
        self.assertEqual(len(df), len(SQL_BASE))
        self.assertFalse(df.duplicated(["id_torneo", "id_seleccion"]).any())

    def test_columnas_que_combinan_ambas_fuentes(self):
        cr = self.fila(self.ejecutar(), "Costa Rica")
        self.assertEqual(cr["puntos"], 9)                        # 2G*3 + 3E
        self.assertAlmostEqual(cr["poblacion_millones"], 5.0)
        self.assertAlmostEqual(cr["puntos_por_millon_hab"], 1.8)  # 9 / 5
        # Mediana del PIB 2014 de los 5 participantes = 13 000
        self.assertAlmostEqual(cr["pib_relativo_mundial"], round(10_000 / 13_000, 3))

    def test_alemania_occidental_no_recibe_poblacion_de_alemania_actual(self):
        sql = SQL_BASE + [fila_sql("T-86", "West Germany", "DEU", anio=1974,
                                   sede="West Germany", campeon=1, fase="final")]
        rfa = self.fila(self.ejecutar(sql=sql), "West Germany")
        self.assertEqual(rfa["calidad_dato_economico"], tr.CALIDAD_APROXIMADO)
        self.assertAlmostEqual(rfa["pib_per_capita_usd"], 5_600.0)
        self.assertTrue(np.isnan(rfa["poblacion_millones"]))
        self.assertEqual(rfa["es_sede"], 1)

    def test_inglaterra_usa_pib_del_reino_unido_pero_no_su_poblacion(self):
        ing = self.fila(self.ejecutar(), "England")
        self.assertEqual(ing["codigo_banco_mundial"], "GBR")
        self.assertAlmostEqual(ing["pib_per_capita_usd"], 47_000.0)
        self.assertTrue(np.isnan(ing["poblacion_millones"]))

    def test_estado_historico_queda_sin_dato_y_marcado(self):
        sql = SQL_BASE + [fila_sql("T-72", "Soviet Union", "SUN")]
        urss = self.fila(self.ejecutar(sql=sql), "Soviet Union")
        self.assertEqual(urss["calidad_dato_economico"], tr.CALIDAD_HISTORICO)
        self.assertTrue(np.isnan(urss["pib_per_capita_usd"]))

    def test_usa_el_anio_mas_cercano_dentro_de_la_tolerancia(self):
        api = [f for f in API_BASE if f[0] != "CRI"] + [
            ("CRI", "Costa Rica", 2014, np.nan, 5_000_000),   # falta el año exacto
            ("CRI", "Costa Rica", 2012, 9_000.0, 4_900_000),
            ("CRI", "Costa Rica", 2005, 4_000.0, 4_200_000),  # fuera de la tolerancia
        ]
        cr = self.fila(self.ejecutar(api=api), "Costa Rica")
        self.assertAlmostEqual(cr["pib_per_capita_usd"], 9_000.0)
        self.assertEqual(cr["anio_dato_pib_per_capita_usd"], 2012)

    def test_sin_dato_cercano_queda_vacio_y_marcado(self):
        api = [f for f in API_BASE if f[0] != "CRI"] + [("CRI", "Costa Rica", 2000, 4_000.0, 4e6)]
        cr = self.fila(self.ejecutar(api=api), "Costa Rica")
        self.assertTrue(np.isnan(cr["pib_per_capita_usd"]))
        self.assertEqual(cr["calidad_dato_economico"], tr.CALIDAD_SIN_DATO)

    def test_fases_se_normalizan_y_el_campeon_va_primero(self):
        sql = SQL_BASE + [fila_sql("T-30", "France", "FRA", fase="quarter-final")]
        api = API_BASE + [("FRA", "France", 2014, 42_000.0, 66_000_000)]
        df = self.ejecutar(sql=sql, api=api)
        self.assertEqual(self.fila(df, "France")["fase_alcanzada"], "Cuartos de final")
        self.assertEqual(self.fila(df, "Costa Rica")["fase_alcanzada"], "Cuartos de final")
        self.assertEqual(self.fila(df, "Germany")["fase_alcanzada"], "Campeón")
        self.assertEqual(df.iloc[0]["seleccion"], "Germany")

    def test_fase_desconocida_detiene_el_pipeline(self):
        sql = SQL_BASE + [fila_sql("T-30", "France", "FRA", fase="fase inventada")]
        with self.assertRaisesRegex(ValueError, "Fases no reconocidas"):
            self.ejecutar(sql=sql)

    def test_mundiales_anteriores_a_1960_se_excluyen(self):
        sql = SQL_BASE + [fila_sql("T-84", "Uruguay", "URY", anio=1950, sede="Brazil")]
        self.assertNotIn(1950, set(self.ejecutar(sql=sql)["anio"]))

    def test_transformar_dos_veces_da_el_mismo_resultado(self):
        pd.testing.assert_frame_equal(self.ejecutar(), self.ejecutar())


if __name__ == "__main__":
    unittest.main()
