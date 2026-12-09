# Declaración de uso de IA

## Piezas 1, 2 y 3 (Steven Juárez)

**Herramienta:** Claude (Anthropic), usado como asistente de programación.

**Qué se hizo con ayuda de IA:**
- **Elección de fuentes.** La IA propuso varios temas y APIs. Decidimos crear una base de datos
  propia sobre los Mundiales en vez de usar `tienda_retro.db`, y combinarla con la API del Banco
  Mundial porque ambas comparten una llave limpia: el código de país y el año.
- **Base de datos (`sql/esquema.sql`, `src/crear_bd.py`).** La IA diseñó el esquema de 5 tablas con
  llaves primarias, foráneas y restricciones `CHECK`, y el script que carga los CSV reales de la
  Fjelstul World Cup Database.
- **Pieza 1 (`src/extract_sql.py`).** La IA escribió las consultas con `JOIN` y `GROUP BY`, la
  conexión de solo lectura y las validaciones.
- **Pieza 2 (`src/extract_api.py`).** La IA escribió el cliente de la API con `requests`, los
  reintentos, el límite de tiempo, la paginación, la caché y la conversión de JSON a DataFrame.
- **Pieza 3 (`src/transform.py`).** La IA escribió la unión de las fuentes, la limpieza y las
  columnas calculadas.
- **Pruebas (`tests/`).** La IA escribió 22 pruebas automáticas, 11 para la API y 11 para la
  transformación.

**Decisiones que tomamos al revisar los resultados:**
- Al correr la unión con los datos reales apareció que *West Germany* usa el mismo código (`DEU`)
  que la Alemania actual. Una unión simple le asignaba la población equivocada sin dar ningún error.
  Por eso los casos especiales se identifican por el ID de la selección y no por el código.
- Primero Alemania Occidental quedaba sin datos económicos, y así se perdían dos campeones (1974 y
  1990). Decidimos usar el PIB per cápita de Alemania como aproximación, pero no su población,
  igual que con Inglaterra y el Reino Unido.

**Cómo lo comprobamos antes de aceptarlo:**
1. **Contra resultados reales conocidos.** Costa Rica 2014: 2 victorias, 3 empates y 0 derrotas,
   con 5 goles a favor y 2 en contra. Costa Rica 2022: 3 goles a favor y 11 en contra. Argentina
   2022: 4-2-1. Total de goles de Qatar 2022: 172. Todo coincidió con lo que saca la consulta SQL.
2. **Con la API real.** Corrimos `python -m src.extract_api --refrescar` en la computadora de
   Steven. Llegaron 16 758 registros por indicador, y la población de Costa Rica en 2022
   (5 081 765) coincide con una consulta hecha por separado a la misma API.
3. **Con pruebas automáticas.** Las 22 pruebas simulan los errores que son difíciles de provocar a
   propósito: caída de internet, error de la API, cambio de formato, varias páginas y caché vieja.
   Todas pasan.
4. **Sin duplicados.** Construimos la base y corrimos la transformación dos veces seguidas; los
   conteos (1248 partidos, 400 participaciones) no cambiaron.
5. **Revisión del código.** Leímos cada pieza para poder explicar en la defensa las decisiones de
   diseño (ver `docs/entrega_piezas_1_2_3.md`).

## Piezas 4 y 5, README y guion (Estiff Moreno)

En la fase final usamos ChatGPT (Codex) para revisar los requisitos del
proyecto y completar la carga de los resultados en SQLite y CSV, integrar
las etapas en un solo comando y preparar el informe con sus gráficos.
También lo usamos para redactar el README y el guion de la exposición.

Verificamos el trabajo ejecutando el pipeline completo. Confirmamos que
dos ejecuciones produjeron las mismas 400 participaciones y 16 torneos,
sin duplicar registros, y que los datos guardados en SQLite coincidían
con los CSV. También ejecutamos las 22 pruebas del repositorio en la
computadora de Estiff y todas pasaron. En esa ejecución, los indicadores
del Banco Mundial se leyeron de la caché incluida en el proyecto.

## Revisión final (Steven Juárez)

Con Claude revisamos el proyecto completo antes de la entrega: clonamos el repositorio desde cero,
corrimos el pipeline dos veces y comprobamos que los números del informe coincidieran con los datos.
A partir de esa revisión agregamos al informe conclusiones explícitas (por ejemplo, que los 7
campeones por debajo de la mediana económica son Brasil y Argentina) y una leyenda de colores al
gráfico 1.
