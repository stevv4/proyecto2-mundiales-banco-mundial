# Declaración de uso de IA

Las piezas 1 a 3 (extracción de SQLite, consulta a la API del Banco Mundial
y transformación de datos) se incorporaron a partir del avance de un
integrante del equipo. Durante la fase final revisamos ese código para
entender cómo se extraían y combinaban los datos. El uso de IA durante la
elaboración inicial de esas piezas queda pendiente de confirmar por su autor.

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