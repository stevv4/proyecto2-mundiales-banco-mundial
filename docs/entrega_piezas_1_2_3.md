# Entrega de las Piezas 1, 2 y 3 (Extract SQL, Extract API, Transform)

Este documento es el "contrato" entre las dos mitades del proyecto: explica qué
entregan las Piezas 1-3 y qué recibe la Pieza 4 (Load) y la Pieza 5 (Analyze & Report).

## Cómo correrlo

Desde la carpeta raíz del proyecto (`Estructura-P2`):

```bash
pip install -r requirements.txt
python -m src.crear_bd           # construye datos/mundiales.db (solo la primera vez)
python -m src.extract_sql        # Pieza 1: prueba la extracción SQL
python -m src.extract_api        # Pieza 2: prueba la API (usa datos/cache_api/ si existe)
python -m src.transform          # Pieza 3: une ambas fuentes y muestra ejemplos
python -m unittest discover -s tests -v   # 22 pruebas automáticas
```

## Cómo usarlo desde la Pieza 4

```python
from src import extract_sql, extract_api, transform

datos = transform.transformar(extract_sql.extraer(), extract_api.extraer())

selecciones = datos["selecciones_mundial"]   # 400 filas: 1 por (Mundial, selección)
torneos     = datos["resumen_torneos"]       # 16 filas: 1 por Mundial (1962-2022)
```

`extract_api.extraer(refrescar=True)` fuerza descargar de nuevo desde internet.

## Fuentes

| # | Fuente | Tipo | Qué aporta |
|---|--------|------|------------|
| 1 | `datos/mundiales.db` (propia), construida con la Fjelstul World Cup Database (CC-BY-SA 4.0) | Base de datos SQL (SQLite) | Partidos, resultados y fases de los Mundiales masculinos |
| 2 | API REST del Banco Mundial (`api.worldbank.org/v2`), sin cuenta | API pública, JSON | PIB per cápita (US$ actuales) y población, por país y año |

Llave de unión: **código de país ISO3 + año del Mundial**.

## Diccionario de datos: `selecciones_mundial`

| Columna | Origen | Descripción |
|---|---|---|
| `id_torneo`, `anio`, `pais_sede` | SQL | Mundial (ej. `WC-2014`, 2014, Brazil) |
| `id_seleccion`, `seleccion`, `codigo_pais` | SQL | Selección (nombre en inglés, como en la fuente) |
| `confederacion` | SQL | UEFA, CONMEBOL, CONCACAF, CAF, AFC, OFC |
| `es_sede` | SQL (calculada) | 1 si la selección era anfitriona |
| `fase_alcanzada` | SQL (limpiada) | Fase de grupos, Octavos de final, Segunda fase de grupos, Cuartos de final, Semifinal, Ronda final, Final, Campeón |
| `orden_fase` | SQL (calculada) | 1 = grupos … 5 = final, 6 = campeón. Sirve para ordenar y graficar |
| `es_campeon` | SQL | 1 si ganó ese Mundial |
| `partidos`, `ganados`, `empatados`, `perdidos` | SQL | Una tanda de penales cuenta como empate (criterio FIFA) |
| `goles_favor`, `goles_contra`, `diferencia_goles` | SQL | |
| `puntos`, `puntos_por_partido` | SQL (calculada) | 3 por victoria, 1 por empate |
| `codigo_banco_mundial` | Transform | Código usado para buscar en el Banco Mundial (vacío si no hay equivalente) |
| `pib_per_capita_usd` | API | PIB per cápita en US$ del año del Mundial |
| `anio_dato_pib_per_capita_usd` | Transform | Año del que se tomó el PIB (puede ser ±3 años si faltaba el exacto) |
| `poblacion_millones`, `anio_dato_poblacion` | API | Población en millones y año del dato |
| `calidad_dato_economico` | Transform | `directo`, `aproximado (solo PIB per cápita)`, `estado histórico sin equivalente`, `sin dato en el Banco Mundial` |
| **`pib_relativo_mundial`** | **SQL + API** | PIB per cápita ÷ mediana de los participantes de ese Mundial. 1.0 = economía "promedio" de ese torneo; 2.0 = el doble |
| **`nivel_economico_mundial`** | **SQL + API** | Cuartil de PIB per cápita dentro de ese Mundial: `Q1 - más bajo` … `Q4 - más alto` |
| **`puntos_por_millon_hab`** | **SQL + API** | Puntos ÷ población en millones: rendimiento según el tamaño del país |

Las tres últimas son las columnas que **solo existen al combinar ambas fuentes** (requisito de la Pieza 3).

## Diccionario de datos: `resumen_torneos`

Columnas de la Pieza 1 (`id_torneo`, `anio`, `rama`, `pais_sede`, `campeon`, `cantidad_equipos`,
`partidos`, `goles_totales`, `promedio_goles_partido`, `definiciones_por_penales`) más:

| Columna | Descripción |
|---|---|
| `pib_pc_mediano_participantes` | Mediana del PIB per cápita de las selecciones de ese Mundial |
| `poblacion_total_participantes_millones` | Suma de la población de los participantes con dato |
| `participantes_con_dato_economico` | Cuántas selecciones tienen PIB |
| `campeon_pib_relativo_mundial`, `campeon_nivel_economico_mundial` | Nivel económico del campeón dentro de su Mundial |

## Decisiones de limpieza (para el informe y la defensa)

1. **Solo Mundiales 1962-2022.** El Banco Mundial publica datos desde 1960, así que se excluyen los Mundiales de 1930 a 1958 (89 filas).
2. **Mismo código, distinto país.** "West Germany" usa el código `DEU`, igual que la Alemania actual. Una unión ingenua por código le daba en silencio la población de la Alemania unificada (~78 M). Por eso los casos especiales se identifican por el ID de la selección.
3. **Aproximaciones (30 filas).** Inglaterra, Escocia, Gales e Irlanda del Norte usan el PIB per cápita del Reino Unido, y Alemania Occidental el de Alemania. **No** se usa su población, porque no las representa.
4. **Estados históricos (17 filas).** La URSS, Yugoslavia, Checoslovaquia, Alemania Oriental y Serbia y Montenegro quedan sin dato económico.
5. **Faltantes de la API (12 filas).** El Banco Mundial no tiene PIB de Bulgaria, Hungría, Polonia y Rumania en la época comunista, ni de Corea del Norte. Si falta el año exacto se usa el más cercano (±3 años); si no hay ninguno, el valor queda vacío. **Las filas no se borran**, porque su información deportiva es válida.
6. **Fases inconsistentes.** "quarter-final" y "quarter-finals" (o "semi-final" y "semi-finals") se unifican en un catálogo en español. Un valor desconocido detiene el pipeline.
7. **Dólares de distintas décadas.** El PIB de 1962 y el de 2022 no son comparables. Para comparar entre Mundiales conviene usar `pib_relativo_mundial` o `nivel_economico_mundial`, no `pib_per_capita_usd`.
8. **No se reprocesan datos.** La base se reconstruye desde cero en cada ejecución, la unión valida que no se dupliquen filas (`validate="one_to_one"`) y transformar dos veces da exactamente el mismo resultado (hay una prueba para eso).

## Para la Pieza 5: cómo filtrar

- Preguntas **económicas**: filtrar `pib_per_capita_usd.notna()` (371 filas).
- Preguntas **por población** (`puntos_por_millon_hab`): filtrar `poblacion_millones.notna()` (353 filas).
- Preguntas **solo deportivas**: usar las 400 filas.

Ideas de preguntas que los datos permiten responder:
- ¿Los campeones suelen ser países ricos dentro de su Mundial? (`resumen_torneos`)
- ¿Llegan más lejos las selecciones del cuartil más rico? (`nivel_economico_mundial` vs `orden_fase`)
- ¿Qué países rinden más para su tamaño? (`puntos_por_millon_hab`: Uruguay y Croacia encabezan; ¿dónde queda Costa Rica?)
- ¿Ser sede ayuda? (`es_sede` vs `puntos_por_partido`)
