# Lo que falta: Piezas 4 y 5, README y entrega

Las Piezas 1, 2 y 3 (Extract SQL, Extract API y Transform) ya están terminadas y probadas.
Este documento lista lo que falta para completar el Proyecto 2, según el enunciado.
Antes de empezar, lee `docs/entrega_piezas_1_2_3.md`: explica qué datos recibes y qué significa cada columna.

## 0. Preparar el entorno

```bash
git clone https://github.com/stevv4/proyecto2-mundiales-banco-mundial.git
cd proyecto2-mundiales-banco-mundial
pip install -r requirements.txt
python -m src.transform                    # debe mostrar la tabla de Costa Rica
python -m unittest discover -s tests -v    # deben pasar las 22 pruebas
```

No hace falta internet: la base `datos/mundiales.db` y la copia de la API (`datos/cache_api/`) ya están en el repositorio.

---

## Pieza 4: LOAD (`src/load.py`)

**Qué pide el enunciado:** guardar el conjunto de datos limpio y combinado en un destino persistente,
algo que otra persona pueda abrir sin volver a correr el código. Se puede escribir una tabla nueva en una
base de datos con `to_sql`, exportar un CSV o un Excel, o ambas cosas.

Lo que hay que hacer:

- [ ] Crear `src/load.py` con una función `cargar(datos: dict[str, pd.DataFrame])`.
- [ ] Guardar `datos["selecciones_mundial"]` y `datos["resumen_torneos"]`:
  - como **tablas nuevas** en `datos/mundiales.db` con `to_sql`, y
  - como **CSV** en una carpeta `salidas/`, que se puede abrir en Excel.
- [ ] Usar `if_exists="replace"` en `to_sql`. Así, correr el pipeline dos veces **no duplica filas**
      (es el problema de "reprocesar datos" de la clase de ETL; la rúbrica lo revisa).
- [ ] **No tocar** las tablas originales (`partidos`, `torneos`, `selecciones`, `participaciones`,
      `confederaciones`). Las tablas nuevas deben tener otros nombres, por ejemplo
      `resultado_selecciones_mundial` y `resultado_resumen_torneos`.
- [ ] Guardar los CSV con `index=False` y `encoding="utf-8-sig"` (así Excel muestra bien las tildes).

Ejemplo de punto de partida:

```python
import sqlite3
from src.config import RAIZ, RUTA_BD

def cargar(datos):
    carpeta_salidas = RAIZ / "salidas"
    carpeta_salidas.mkdir(exist_ok=True)
    with sqlite3.connect(RUTA_BD) as conexion:
        for nombre, df in datos.items():
            df.to_sql(f"resultado_{nombre}", conexion, if_exists="replace", index=False)
            df.to_csv(carpeta_salidas / f"{nombre}.csv", index=False, encoding="utf-8-sig")
```

### Pipeline completo: `src/pipeline.py`

La rúbrica pide que el pipeline **corra de principio a fin sin errores** con un solo comando.

- [ ] Crear `src/pipeline.py`, que ejecute las 4 piezas en orden:

```python
import logging
from src import extract_api, extract_sql, load, transform

def main():
    datos_sql = extract_sql.extraer()          # Pieza 1
    datos_api = extract_api.extraer()          # Pieza 2
    datos = transform.transformar(datos_sql, datos_api)   # Pieza 3
    load.cargar(datos)                         # Pieza 4

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    main()
```

- [ ] Probar: `python -m src.pipeline` debe terminar sin errores, y correrlo **dos veces** debe dejar
      el mismo número de filas en las tablas `resultado_*`.

---

## Pieza 5: ANALYZE & REPORT (`analisis.ipynb`)

**Qué pide el enunciado:**
- responder **al menos 3 preguntas propias** con evidencia (tablas o gráficos);
- mostrar **al menos 3 gráficos distintos**, bien etiquetados (título y ejes);
- escribir **conclusiones basadas en lo que de verdad muestran los datos**.

Lo que hay que hacer:

- [ ] Crear el notebook `analisis.ipynb` en la raíz. Puede leer los CSV de `salidas/` o llamar a
      `transform.transformar(...)`.
- [ ] Agregar `matplotlib` (y `jupyter`, si lo usan) a `requirements.txt`.
- [ ] Usar **tipos de gráfico distintos** (por ejemplo: barras, dispersión, líneas, cajas).
- [ ] Cada gráfico debe tener **título, nombre en el eje X y nombre en el eje Y**.
- [ ] Debajo de cada pregunta, una celda de texto con **la respuesta y la evidencia**.
- [ ] Al final, una sección de **conclusiones** y de **limitaciones de los datos**.

### Ojo con los filtros (si no, las conclusiones pueden quedar mal)

| Tipo de pregunta | Filtro | Filas |
|---|---|---|
| Económica (PIB) | `pib_per_capita_usd.notna()` | 371 |
| Por población (`puntos_por_millon_hab`) | `poblacion_millones.notna()` | 353 |
| Solo deportiva | ninguno | 400 |

- Para **comparar economías entre décadas**, usar `pib_relativo_mundial` o `nivel_economico_mundial`,
  **no** `pib_per_capita_usd`: un dólar de 1962 no vale lo mismo que uno de 2022.
- `orden_fase` sirve para "qué tan lejos llegó": 1 = fase de grupos … 5 = final, 6 = campeón.

### Preguntas sugeridas (pueden cambiarlas)

1. **¿Los campeones suelen ser países ricos dentro de su Mundial?**
   Tabla `resumen_torneos`, columnas `campeon_nivel_economico_mundial` y `campeon_pib_relativo_mundial`.
   Gráfico sugerido: barras por año.
2. **¿Las selecciones de países más ricos llegan más lejos?**
   `nivel_economico_mundial` contra `orden_fase` promedio. Gráfico sugerido: barras o cajas por cuartil.
3. **¿Qué países rinden más para su tamaño?**
   Las 10 primeras filas por `puntos_por_millon_hab`. Uruguay y Croacia encabezan; ¿dónde queda Costa Rica?
   Gráfico sugerido: barras horizontales.
4. **¿Ser sede ayuda?** `es_sede` contra `puntos_por_partido`.
5. **¿Cambió el promedio de goles con los años?** `resumen_torneos`: `anio` contra `promedio_goles_partido`.
   Gráfico sugerido: líneas.

Una correlación **no prueba** causa. En las conclusiones conviene decir "se asocia con", no "causa".

---

## README.md (raíz del repositorio)

**Qué pide el enunciado:** explicar qué hace el proyecto, qué fuentes usa y cómo correrlo
(qué instalar y qué comando ejecutar).

- [ ] Título del proyecto, integrantes y la pregunta que responden.
- [ ] Las **dos fuentes**, con enlace:
  - base SQL propia `datos/mundiales.db`, construida con la Fjelstul World Cup Database
    (© 2023 Joshua C. Fjelstul, Ph.D., licencia CC-BY-SA 4.0, https://github.com/jfjelstul/worldcup).
    **La licencia obliga a dar esta atribución**;
  - API del Banco Mundial (https://api.worldbank.org/v2), sin cuenta.
- [ ] Diagrama o lista del flujo: Extract SQL + Extract API → Transform → Load → Analyze.
- [ ] Qué archivo corresponde a cada pieza (`src/extract_sql.py`, `src/extract_api.py`,
      `src/transform.py`, `src/load.py`, `analisis.ipynb`).
- [ ] Cómo correrlo:
  ```bash
  pip install -r requirements.txt
  python -m src.crear_bd      # opcional: reconstruye la base desde los CSV
  python -m src.pipeline      # Extract -> Transform -> Load
  python -m unittest discover -s tests -v
  ```
  y cómo abrir `analisis.ipynb`.
- [ ] Mencionar `python -m src.extract_api --refrescar` para volver a descargar de la API.
- [ ] Estructura de carpetas.

Se puede copiar contenido de `docs/entrega_piezas_1_2_3.md`, sobre todo las fuentes y las decisiones de limpieza.

---

## Declaración de uso de IA (la escriben los dos)

La rúbrica pide que sea **honesta y específica**, no un genérico "usamos IA para todo". Cada uno escribe la
de sus piezas, con este formato:
- qué partes se hicieron con ayuda de IA;
- **cómo se comprobaron** antes de aceptarlas (pruebas, comparación con datos reales, revisión del código).

Puede ir en el README o en `docs/declaracion_ia.md`.

---

## Bonus opcional: mini-dashboard con Streamlit

- [ ] `app.py` con Streamlit que lea `salidas/selecciones_mundial.csv` y permita filtrar por Mundial,
      confederación o nivel económico.
- [ ] Agregar `streamlit` a `requirements.txt` y explicar en el README cómo correrlo (`streamlit run app.py`).

---

## Antes de entregar

- [ ] `python -m src.pipeline` corre sin errores en una copia recién clonada del repositorio.
- [ ] Pasan las pruebas: `python -m unittest discover -s tests -v`.
- [ ] El notebook se ejecuta completo de arriba a abajo (Kernel → Restart & Run All).
- [ ] README, informe y Declaración de uso de IA están en el repositorio.
- [ ] Demo de 3 a 5 minutos: correr el pipeline, señalar las 5 piezas en el código, explicar las decisiones
      de diseño y lo que se hizo con IA.
