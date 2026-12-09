"""Pieza 5: responde tres preguntas con tablas, gráficos y texto reproducible."""
from pathlib import Path

import pandas as pd
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import Patch

from src.transform import NIVELES_ECONOMICOS


def guardar_grafico(figura, carpeta, nombre):
    FigureCanvasAgg(figura).print_png(carpeta / nombre)


def analizar_campeones(torneos, carpeta):
    columna = "campeon_pib_relativo_mundial"
    medidos = torneos.dropna(subset=[columna]).sort_values("anio")
    ricos = medidos[columna].gt(1).sum()

    figura = Figure(figsize=(10, 4), layout="constrained")
    eje = figura.subplots()
    colores = medidos[columna].gt(1).map({True: "#007d73", False: "#c46b20"})
    eje.bar(medidos["anio"], medidos[columna], width=2.6, color=colores)
    eje.set_xticks(medidos["anio"])
    eje.axhline(1, color="#243247", linestyle="--", label="Mediana del torneo")
    eje.set(title="PIB per cápita de los campeones frente a su torneo",
            xlabel="Año del Mundial", ylabel="PIB per cápita / mediana de participantes")
    eje.tick_params(axis="x", labelrotation=45)
    manejadores, etiquetas = eje.get_legend_handles_labels()
    manejadores += [Patch(color="#007d73"), Patch(color="#c46b20")]
    etiquetas += ["Campeón por encima de la mediana", "Campeón por debajo de la mediana"]
    eje.legend(manejadores, etiquetas, loc="upper left")
    guardar_grafico(figura, carpeta, "01_campeones.png")

    tabla = torneos[["anio", "campeon", columna]].rename(columns={
        "anio": "Mundial", "campeon": "Campeón", columna: "PIB relativo",
    }).round(3).fillna("Sin dato")
    por_debajo = medidos.loc[medidos[columna].le(1), "campeon"].value_counts()
    return ricos, len(medidos), tabla, por_debajo


def analizar_semifinalistas(selecciones, carpeta):
    muestra = selecciones.dropna(subset=["nivel_economico_mundial"]).copy()
    muestra["semifinal_o_mas"] = muestra["orden_fase"].ge(4)
    resumen = (muestra.groupby("nivel_economico_mundial")["semifinal_o_mas"]
               .agg(participaciones="size", semifinal_o_mas="sum")
               .reindex(NIVELES_ECONOMICOS, fill_value=0))
    resumen["porcentaje"] = (100 * resumen["semifinal_o_mas"]
                             / resumen["participaciones"])

    figura = Figure(figsize=(8, 4), layout="constrained")
    eje = figura.subplots()
    eje.scatter(resumen.index, resumen["porcentaje"], color="#235ea5", s=90)
    eje.set(title="Participaciones que llegaron a semifinales o equivalente",
            xlabel="Cuartil de PIB per cápita dentro de cada Mundial",
            ylabel="Participaciones del cuartil (%)")
    eje.set_ylim(bottom=0)
    eje.grid(axis="y", alpha=.25)
    guardar_grafico(figura, carpeta, "02_semifinales.png")
    return resumen


def analizar_costa_rica(selecciones, carpeta):
    muestra = selecciones.dropna(subset=["puntos_por_millon_hab"]).copy()
    por_torneo = muestra.groupby("id_torneo")["puntos_por_millon_hab"]
    muestra["puesto"] = por_torneo.rank(ascending=False, method="min").astype(int)
    muestra["comparables"] = por_torneo.transform("size")
    costa_rica = muestra.loc[muestra["codigo_pais"].eq("CRI")].sort_values("anio")

    figura = Figure(figsize=(8, 4), layout="constrained")
    eje = figura.subplots()
    eje.plot(costa_rica["anio"], costa_rica["puntos_por_millon_hab"],
             marker="o", color="#a23b60")
    eje.set_xticks(costa_rica["anio"])
    eje.set(title="Rendimiento de Costa Rica ajustado por población",
            xlabel="Año del Mundial", ylabel="Puntos por millón de habitantes")
    eje.grid(axis="y", alpha=.25)
    guardar_grafico(figura, carpeta, "03_costa_rica.png")
    return costa_rica


def generar_informe(carpeta: Path) -> None:
    selecciones = pd.read_csv(carpeta / "selecciones_mundial.csv")
    torneos = pd.read_csv(carpeta / "resumen_torneos.csv")
    ricos, campeones_medidos, tabla_campeones, por_debajo = analizar_campeones(torneos, carpeta)
    semifinales = analizar_semifinalistas(selecciones, carpeta)
    costa_rica = analizar_costa_rica(selecciones, carpeta)
    q1, q4 = semifinales["porcentaje"].iloc[[0, -1]]
    mejor_cr = costa_rica.loc[costa_rica["puntos_por_millon_hab"].idxmax()]
    segundo_cr = costa_rica.nlargest(2, "puntos_por_millon_hab").iloc[-1]
    campeones_abajo = " y ".join(f"{pais} ({veces})" for pais, veces in por_debajo.items())
    porcentajes = semifinales["porcentaje"]
    creciente = porcentajes.is_monotonic_increasing
    q2, q3 = porcentajes.iloc[[1, 2]]
    tendencia_cuartiles = (
        "El porcentaje sube en cada cuartil." if creciente else
        f"Sin embargo, la subida no es perfecta: el segundo cuartil ({q2:.1f}%) "
        f"supera al tercero ({q3:.1f}%), así que la relación es una tendencia general "
        "y no una regla."
    )
    comparacion = (costa_rica[["anio", "fase_alcanzada", "puntos", "poblacion_millones",
                               "puntos_por_millon_hab", "puesto", "comparables"]]
                   .set_axis(["Mundial", "Fase", "Puntos", "Población (M)",
                              "Puntos por millón", "Puesto", "Comparables"], axis=1))

    informe = f"""# Mundiales y Banco Mundial

El análisis cubre {len(torneos)} Mundiales masculinos entre {torneos["anio"].min()} y
{torneos["anio"].max()}, con {len(selecciones)} participaciones de selecciones.
Cada observación representa una selección en una edición. Hay datos de PIB per cápita
en {selecciones["pib_per_capita_usd"].count()} participaciones y de población en
{selecciones["poblacion_millones"].count()}.

## 1. ¿Cuántos campeones superaron la mediana económica de su Mundial?

**{ricos} de {campeones_medidos} campeones** con datos se ubicaron por encima de la
mediana del PIB per cápita de las selecciones con datos en su edición.
La línea punteada marca el valor 1, que representa esa mediana.

![PIB relativo por año del campeonato](01_campeones.png)

{tabla_campeones.to_markdown(index=False)}

## 2. ¿Con qué frecuencia llegaron a semifinales las selecciones de cada cuartil económico?

El {q4:.1f}% de las participaciones del cuartil más alto alcanzó semifinales o
una fase equivalente, frente al {q1:.1f}% del cuartil más bajo.
Cada porcentaje usa como denominador las participaciones de su cuartil.
Se cuentan las fases con orden 4 o superior. El partido por el tercer lugar
cuenta como evidencia de haber alcanzado semifinales.

![Porcentaje de semifinalistas por cuartil económico](02_semifinales.png)

{semifinales.round(1).to_markdown()}

## 3. ¿En qué Mundial rindió más Costa Rica por millón de habitantes?

Su máximo fue en **{mejor_cr["anio"]}**, con
**{mejor_cr["puntos_por_millon_hab"]:.3f} puntos por millón de habitantes**. Ocupó el puesto {mejor_cr["puesto"]} entre
{mejor_cr["comparables"]} selecciones comparables de esa edición.
El puesto se calcula por edición y los empates reciben el mismo puesto.

![Evolución de Costa Rica en puntos por millón](03_costa_rica.png)

{comparacion.to_markdown(index=False)}

## Conclusiones

1. **La mayoría de campeones fueron países más ricos que la mediana de su Mundial**
   ({ricos} de {campeones_medidos}). Las excepciones tienen un patrón muy claro: los
   {campeones_medidos - ricos} campeones por debajo de la mediana son {campeones_abajo}.
   Las dos potencias sudamericanas son la excepción: ganaron Mundiales siendo economías
   por debajo de la mediana de su torneo.
2. **Las selecciones de países más ricos llegan más lejos con mayor frecuencia.**
   El cuartil más alto llegó a semifinales en el {q4:.1f}% de sus participaciones,
   frente al {q1:.1f}% del cuartil más bajo. {tendencia_cuartiles}
3. **Costa Rica tuvo su mejor rendimiento para su tamaño en {mejor_cr["anio"]}**
   ({mejor_cr["puntos_por_millon_hab"]:.3f} puntos por millón de habitantes), seguido muy de
   cerca por {segundo_cr["anio"]} ({segundo_cr["puntos_por_millon_hab"]:.3f}, fase alcanzada:
   {segundo_cr["fase_alcanzada"].lower()}).

Estos resultados muestran **asociaciones, no causas**: los datos no prueban que el
dinero haga ganar partidos.

## Limitaciones

Los dos recuentos económicos miden resultados distintos: ganar un torneo y alcanzar
la fase de semifinales. La comparación por cuartiles describe una asociación entre
economía y rendimiento dentro de la muestra. El diseño observacional deja abiertas
otras explicaciones, entre ellas el formato del torneo y las diferencias deportivas
entre confederaciones. Una misma selección puede aparecer en varias ediciones.

La unión conserva participaciones sin indicadores. Las comparaciones económicas
omiten los casos sin PIB y la métrica poblacional omite casos sin población.
Para algunas selecciones se aproxima el PIB con el del país contenedor. Cuando falta
un indicador anual, se admite un dato a hasta tres años de distancia. Los formatos de
competición cambiaron durante el período y los puntos por habitante favorecen a
países pequeños y dependen del número de partidos. Se usa una regla uniforme de
3 puntos por victoria y 1 por empate, incluidas las igualdades resueltas por penales.
"""
    (carpeta / "informe.md").write_text(informe, encoding="utf-8")
