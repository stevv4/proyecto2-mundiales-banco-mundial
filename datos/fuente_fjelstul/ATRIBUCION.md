# Atribución de la fuente de datos

Los archivos CSV de esta carpeta provienen de la **Fjelstul World Cup Database**.

- Autor: Joshua C. Fjelstul, Ph.D.
- © 2023 Joshua C. Fjelstul, Ph.D.
- Repositorio: https://www.github.com/jfjelstul/worldcup
- Licencia: CC-BY-SA 4.0 — https://creativecommons.org/licenses/by-sa/4.0/legalcode

Archivos usados (sin modificar): `tournaments.csv`, `teams.csv`, `matches.csv`, `qualified_teams.csv`.

**Modificaciones realizadas:** el script `src/crear_bd.py` traduce las columnas al español y
reorganiza los datos en 5 tablas relacionales (`confederaciones`, `selecciones`, `torneos`,
`participaciones`, `partidos`) definidas en `sql/esquema.sql`. Los valores no se alteran.
Por la licencia CC-BY-SA, la base derivada `datos/mundiales.db` se comparte bajo la misma licencia.
