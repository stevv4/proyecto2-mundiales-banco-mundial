# Mundiales y Banco Mundial

El análisis cubre 16 Mundiales masculinos entre 1962 y
2022, con 400 participaciones de selecciones.
Cada observación representa una selección en una edición. Hay datos de PIB per cápita
en 371 participaciones y de población en
353.

## 1. ¿Cuántos campeones superaron la mediana económica de su Mundial?

**9 de 16 campeones** con datos se ubicaron por encima de la
mediana del PIB per cápita de las selecciones con datos en su edición.
La línea punteada marca el valor 1, que representa esa mediana.

![PIB relativo por año del campeonato](01_campeones.png)

|   Mundial | Campeón      |   PIB relativo |
|----------:|:-------------|---------------:|
|      1962 | Brazil       |          0.369 |
|      1966 | England      |          2.17  |
|      1970 | Brazil       |          0.308 |
|      1974 | West Germany |          1.748 |
|      1978 | Argentina    |          0.754 |
|      1982 | Italy        |          1.19  |
|      1986 | Argentina    |          0.942 |
|      1990 | West Germany |          1.595 |
|      1994 | Brazil       |          0.309 |
|      1998 | France       |          3.026 |
|      2002 | Brazil       |          0.402 |
|      2006 | Italy        |          2.37  |
|      2010 | Spain        |          1.359 |
|      2014 | Germany      |          3.41  |
|      2018 | France       |          2.604 |
|      2022 | Argentina    |          0.508 |

## 2. ¿Con qué frecuencia llegaron a semifinales las selecciones de cada cuartil económico?

El 22.3% de las participaciones del cuartil más alto alcanzó semifinales o
una fase equivalente, frente al 6.2% del cuartil más bajo.
Cada porcentaje usa como denominador las participaciones de su cuartil.
Se cuentan las fases con orden 4 o superior. El partido por el tercer lugar
cuenta como evidencia de haber alcanzado semifinales.

![Porcentaje de semifinalistas por cuartil económico](02_semifinales.png)

| nivel_economico_mundial   |   participaciones |   semifinal_o_mas |   porcentaje |
|:--------------------------|------------------:|------------------:|-------------:|
| Q1 - más bajo             |                96 |                 6 |          6.2 |
| Q2 - medio bajo           |                93 |                17 |         18.3 |
| Q3 - medio alto           |                88 |                15 |         17   |
| Q4 - más alto             |                94 |                21 |         22.3 |

## 3. ¿En qué Mundial rindió más Costa Rica por millón de habitantes?

Su máximo fue en **1990**, con
**1.922 puntos por millón de habitantes**. Ocupó el puesto 1 entre
18 selecciones comparables de esa edición.
El puesto se calcula por edición y los empates reciben el mismo puesto.

![Evolución de Costa Rica en puntos por millón](03_costa_rica.png)

|   Mundial | Fase             |   Puntos |   Población (M) |   Puntos por millón |   Puesto |   Comparables |
|----------:|:-----------------|---------:|----------------:|--------------------:|---------:|--------------:|
|      1990 | Octavos de final |        6 |           3.122 |               1.922 |        1 |            18 |
|      2002 | Fase de grupos   |        4 |           4.076 |               0.981 |        3 |            31 |
|      2006 | Fase de grupos   |        0 |           4.321 |               0     |       29 |            30 |
|      2014 | Cuartos de final |        9 |           4.767 |               1.888 |        1 |            31 |
|      2018 | Fase de grupos   |        1 |           4.958 |               0.202 |       13 |            31 |
|      2022 | Fase de grupos   |        3 |           5.082 |               0.59  |        6 |            30 |

## Conclusiones

1. **La mayoría de campeones fueron países más ricos que la mediana de su Mundial**
   (9 de 16). Las excepciones tienen un patrón muy claro: los
   7 campeones por debajo de la mediana son Brazil (4) y Argentina (3).
   Las dos potencias sudamericanas son la excepción: ganaron Mundiales siendo economías
   por debajo de la mediana de su torneo.
2. **Las selecciones de países más ricos llegan más lejos con mayor frecuencia.**
   El cuartil más alto llegó a semifinales en el 22.3% de sus participaciones,
   frente al 6.2% del cuartil más bajo. Sin embargo, la subida no es perfecta: el segundo cuartil (18.3%) supera al tercero (17.0%), así que la relación es una tendencia general y no una regla.
3. **Costa Rica tuvo su mejor rendimiento para su tamaño en 1990**
   (1.922 puntos por millón de habitantes), seguido muy de
   cerca por 2014 (1.888, fase alcanzada:
   cuartos de final).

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
