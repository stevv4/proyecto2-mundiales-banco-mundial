# Guion para una demo de 4 minutos

| Tiempo | Qué mostrar y explicar |
|---|---|
| 0:00–0:35 | Abrir el README. Presentar la pregunta y las dos fuentes. Ejecutar `python -m src.pipeline`. |
| 0:35–1:20 | En `extract_sql.py`, mostrar `JOIN` y `GROUP BY`. En `extract_api.py`, señalar `sesion.get`, la paginación y la caché. |
| 1:20–2:00 | En `transform.py`, mostrar la unión por código y año, la validación uno a uno y `puntos_por_millon_hab`. Explicar por qué se conservan los nulos cuando no hay datos. |
| 2:00–2:35 | En `load.py`, señalar el reemplazo transaccional de las dos tablas y abrir el CSV en `salidas/`. Explicar por qué repetir la ejecución no añade filas. |
| 2:35–3:40 | Mostrar los tres gráficos. Señalar 9 de 16 campeones por encima de la mediana, 22.3% frente a 6.2% en los cuartiles extremos y el máximo costarricense de 1.922 en 1990. Explicar que el resultado sobre cuartiles es una asociación. |
| 3:40–4:00 | Explicar la asistencia de IA en las piezas correspondientes y las comprobaciones hechas con pruebas y datos. |

Ejecutar antes de exponer para tener el informe disponible y comprobar que la
copia local de la API está presente. Para demostrar una descarga en vivo se puede
usar `--refrescar` si hay conexión estable y tiempo para esperar la respuesta.
