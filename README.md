# Mundiales y Banco Mundial

**Proyecto 2 · BIS08 Estructuras de Datos**

Integrantes: Estiff Moreno y Steven Juárez ([@stevv4](https://github.com/stevv4)).

¿Qué relación se observa entre la economía de los países y el rendimiento de sus
selecciones en los Mundiales masculinos? El proyecto cruza resultados deportivos
con PIB per cápita y población para comparar campeones, semifinalistas y el
rendimiento de Costa Rica por millón de habitantes.

El [informe final](analisis.ipynb) contiene tres preguntas, sus tablas y gráficos.
El comando del pipeline también genera una versión Markdown del informe con los
resultados de cada ejecución.

## Cómo ejecutarlo

Requiere Python 3.10 o superior. Desde la carpeta raíz del repositorio:

```powershell
python -m pip install -r requirements.txt
python -m src.pipeline
python -m unittest discover -s tests -v
```

Abre `salidas/informe.md` con la vista previa de Markdown en VS Code.
Para correr el notebook en VS Code, instala la extensión Jupyter y ejecuta
`python -m pip install ipykernel`. Luego abre `analisis.ipynb`, selecciona
el mismo intérprete y usa **Ejecutar todo** después de correr el pipeline.

La base de entrada viene incluida. Si hace falta reconstruirla desde los CSV
originales, ejecuta `python -m src.crear_bd` antes del pipeline. Ese comando
recrea `datos/mundiales.db`; vuelve a correr el pipeline para generar las tablas
de resultados.

Para solicitar datos nuevos al Banco Mundial, usa `python -m src.pipeline --refrescar`.
Para actualizar solo la caché, usa `python -m src.extract_api --refrescar`.
La ejecución normal reutiliza la caché vigente. Cuando intenta descargar y la
consulta falla, registra el motivo y usa la última copia disponible.

## Fuentes

- **SQLite.** `datos/mundiales.db` se construyó con los CSV de la Fjelstul
  World Cup Database, © 2023 Joshua C. Fjelstul, Ph.D., bajo licencia CC BY-SA 4.0.
  [Fuente original](https://github.com/jfjelstul/worldcup) · [Atribución y licencia](datos/fuente_fjelstul/ATRIBUCION.md)
- **API pública del Banco Mundial.** La extracción hace peticiones GET con
  `requests`, interpreta el JSON y lo convierte en DataFrames de pandas.
  Solicita PIB per cápita en US$ corrientes (`NY.GDP.PCAP.CD`) y población total
  (`SP.POP.TOTL`) para 1960–2022. [Documentación de la API](https://datahelpdesk.worldbank.org/knowledgebase/articles/889392)

## Las cinco piezas

| Pieza | Código | Qué hace |
|---|---|---|
| Extract SQL | [src/extract_sql.py](src/extract_sql.py) | Usa JOIN y GROUP BY para calcular resultados por selección y torneo. |
| Extract API | [src/extract_api.py](src/extract_api.py) | Trae los indicadores, recorre sus páginas y valida la respuesta. |
| Transform | [src/transform.py](src/transform.py) | Une selección e indicadores por código de país y año, conserva datos faltantes y verifica que la unión sea uno a uno. |
| Load | [src/load.py](src/load.py) | Reemplaza dos tablas de resultados y exporta los CSV en UTF-8 con BOM para Excel. |
| Analyze & Report | [src/analyze.py](src/analyze.py) y [analisis.ipynb](analisis.ipynb) | Lee los CSV persistidos y genera tablas, gráficos y conclusiones. |

`src/pipeline.py` orquesta el flujo completo. Una de las columnas que combina
ambas fuentes es `puntos_por_millon_hab`: divide los puntos de la selección en el
Mundial entre la población del país en millones. El PIB relativo divide el PIB
per cápita de cada selección entre la mediana de participantes de su edición.

## Archivos y resultados

| Carpeta o archivo | Contenido |
|---|---|
| `datos/` y `sql/` | SQLite, CSV de origen, caché de la API y esquema. |
| `src/` | Código del pipeline. |
| `tests/` | Pruebas de extracción API y transformación. |
| `salidas/` | CSV `selecciones_mundial.csv` y `resumen_torneos.csv`, tres gráficos PNG e `informe.md`. |
| `datos/mundiales.db` | Tras la carga contiene `resultado_selecciones_mundial` y `resultado_resumen_torneos`, además de las tablas de origen. |

La copia de la API incluida produce 400 participaciones en 16 Mundiales.
Volver a correr el pipeline reemplaza los resultados. Los archivos generados en
`salidas/` y los cambios locales a la base causados por ejecutar el pipeline
se pueden volver a generar desde el código.

[Declaración de uso de IA](docs/declaracion_ia.md) · [Guion de la defensa](docs/demo.md)

## Solución de problemas frecuentes

| Problema | Solución |
|---|---|
| Error de dependencias | Ejecutar `python -m pip install -r requirements.txt`. |

| Error en la base de datos | Reconstruir la base con `python -m src.crear_bd`. |

| Error de conexión con la API | Verificar la conexión a Internet o utilizar los datos almacenados en caché. |

| No aparecen los gráficos | Ejecutar `python -m src.pipeline` y revisar la carpeta `salidas/`. |

| Errores en las pruebas | Ejecutar `python -m unittest discover -s tests -v` para identificar los problemas. |

Esta sección facilita la instalación, ejecución y mantenimiento del proyecto.