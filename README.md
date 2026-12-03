# Precios de vivienda en Bogotá

Proyecto final del curso **HE2 Inteligencia Artificial Aplicada a la Economía**
(ECON-3527, 2026-2, Universidad de los Andes).

**Integrantes:** Maria Paula Rivera, Angelo Di Marco y Santiago Muñoz.

Este repositorio contiene los datos, el código y la documentación necesarios para
reproducir de principio a fin el análisis: desde el JSON crudo hasta las tablas y figuras
que sustentan el documento final. Las cifras de resultados no se escriben en este archivo:
todas salen de `03_Resultados/` después de correr el pipeline.

## Contenido

1. [Problema](#1-problema)
2. [Datos](#2-datos)
3. [Metodología](#3-metodología)
4. [Cambios frente a la propuesta inicial](#4-cambios-frente-a-la-propuesta-inicial)
5. [Limitaciones conocidas](#5-limitaciones-conocidas)
6. [IA responsable](#6-ia-responsable)
7. [Uso de herramientas de IA](#7-uso-de-herramientas-de-ia)
8. [Cómo reproducir](#8-cómo-reproducir)
9. [Estructura del repositorio y mapa de salidas](#9-estructura-del-repositorio-y-mapa-de-salidas)
10. [Documentación del proceso](#10-documentación-del-proceso)
11. [Referencias](#11-referencias)

## 1. Problema

**Pregunta:** ¿cuál debería ser el precio de una vivienda en Bogotá dadas sus
características, como área, antigüedad y ubicación?

Es un problema de **aprendizaje supervisado (regresión)**. La variable objetivo es el
precio de venta publicado (`precio_venta`). El arriendo (`precio_arriendo`) es otro
problema y queda por fuera.

**Por qué importa desde la economía.** La vivienda es el activo más grande de la mayoría
de los hogares, y su mercado tiene información asimétrica: el vendedor y el intermediario
conocen mejor el inmueble y el sector que el comprador, y no hay un precio de referencia
público para cada vivienda. La literatura de precios hedónicos modela el precio como el
valor implícito de cada atributo: tamaño, antigüedad, ubicación, amenidades y acceso a
transporte. Un modelo que estime ese precio a partir de las características reduce el
costo de buscar información y da un punto de comparación para negociar, tasar o detectar
anuncios fuera de mercado. Un error del modelo tiene un costo en pesos para alguien: quien
compra por encima del valor o vende por debajo.

**Qué datos se necesitan:** anuncios con su precio y con las características físicas y de
ubicación de cada vivienda, en una ventana corta para que los precios sean comparables sin
deflactar. La base que se describe abajo cumple esas condiciones.

## 2. Datos

### Base principal

- **Archivo:** `01_Datos/01_Crudos/processed_v2.0.0_august_2_2024.json` (≈ 78 MB).
- **Origen:** proyecto abierto
  [`builker-col/bogota-apartments`](https://github.com/builker-col/bogota-apartments),
  publicado en Kaggle como
  [`erik172/bogota-apartments`](https://www.kaggle.com/datasets/erik172/bogota-apartments).
  Se obtuvo por *web scraping* de portales inmobiliarios entre julio y septiembre de 2024.
- **Está versionado en el repositorio**, así que no hace falta descargarlo. Para obtenerlo
  desde la fuente: descargar la versión `processed_v2.0.0_august_2_2024.json` del dataset
  de Kaggle y copiarla, sin modificarla, en `01_Datos/01_Crudos/`.
- **Tamaño:** 43,013 registros (27,270 `VENTA`, 15,515 `ARRIENDO`, 228
  `VENTA Y ARRIENDO`), casi todos apartamentos.
- **Diccionario de columnas:**
  [01_Datos/01_Crudos/README_columnas.md](01_Datos/01_Crudos/README_columnas.md).

Cuidados al leer la base:

- Viene en formato MongoDB Extended JSON: los faltantes aparecen como
  `{'$numberDouble': 'NaN'}` y los ids como `$oid`. `01_limpieza_datos.py` lo normaliza.
- El diccionario lista 3 columnas de centro comercial que no existen en el JSON.
- habi.co no reporta `estado` ni `compañia`, y `administracion` no existe en los proyectos
  nuevos.
- `antiguedad` es categórica por rangos (p. ej. `ENTRE 10 Y 20 ANOS`), no en años.
- `coords_modified == True` marca coordenadas ajustadas por la fuente.
- `last_view` cambia con cada corrida del *scraper*: no indica la vigencia del anuncio.
- El precio es el **publicado**, no el de la transacción.

### Datos externos

`01_Datos/01_Crudos/external/` trae capas de datos abiertos de Bogotá: barrios,
localidades, estaciones troncales de TransMilenio, paraderos del SITP, centros comerciales
y escenarios deportivos. Las fuentes y licencias están en su
[README.MD](01_Datos/01_Crudos/external/README.MD). **Ningún script del pipeline los lee:**
la base principal ya trae las distancias a TransMilenio, a parques y a centros comerciales
calculadas por la fuente. Se conservan como parte del paquete original de datos.

### Datos derivados (`01_Datos/02_Limpios/`)

| Archivo | Lo produce | Contenido |
| --- | --- | --- |
| `apartamentos_venta_limpio.csv` | `01_limpieza_datos.py` | Base limpia de ventas, sin N/A |
| `particion_train_test.csv` | `03_particion_muestra.py` | Conjunto (entrenamiento o prueba) de cada vivienda |
| `descripcion_limpia.csv` | `09_texto_limpieza.py` | Descripción enmascarada y variables por palabras clave |
| `embeddings_e5_base.npz` | `10_texto_embeddings.py` | Vector de 768 dimensiones de cada descripción |

Todos están versionados y se regeneran al correr el pipeline.

## 3. Metodología

### 3.1 Limpieza (`01_limpieza_datos.py`)

- **Alcance:** solo las ofertas de venta (`VENTA` y `VENTA Y ARRIENDO`), porque son las
  que tienen `precio_venta`.
- **Columnas excluidas:**
  - `compañia`, `administracion` y `estado`: conservarlas eliminaba la vivienda nueva, las
    casas y toda la fuente habi.co, y `estado` es redundante con `antiguedad`;
  - `_id`, `timeline`, `direccion`, `url`, `precio_arriendo`, `piso` y `closets`: no caben
    en un CSV plano o tienen más de 50% de N/A dentro del alcance.
- **Faltantes:** `sector` y `barrio` en N/A pasan a la categoría `SIN_DATO`; las filas con
  N/A en otras columnas se eliminan.
- **Filtros de validez:** área positiva, estrato de 1 a 6, al menos un baño y precio por
  m² entre 1 y 40 millones de COP. Fuera de ese rango hay errores de escala en el precio o
  en el área. El umbral se fijó por plausibilidad, no por el desempeño de un modelo.
- **Anuncios repetidos:** se eliminan las filas idénticas en todo salvo `codigo` y las
  fechas, y se conserva la publicación más reciente. Si no se eliminan, el mismo anuncio
  queda a ambos lados de la partición. Los "gemelos" que difieren en algún atributo pueden
  ser unidades distintas de un mismo edificio: se conservan y se mide la sensibilidad de
  las métricas sin ellos.

Observaciones que se pierden en cada paso (fuente:
[01_perdida_observaciones.csv](03_Resultados/Tablas/01_perdida_observaciones.csv)):

| Paso | N antes | N después |
| --- | --- | --- |
| Alcance: `VENTA` o `VENTA Y ARRIENDO` | 43,013 | 27,498 |
| N/A en `estrato`, `antiguedad` o `website` | 27,498 | 27,485 |
| `area > 0` | 27,485 | 27,466 |
| `1 <= estrato <= 6` | 27,466 | 27,459 |
| `banos >= 1` | 27,459 | 27,445 |
| Precio por m² entre 1 y 40 millones de COP | 27,445 | 27,324 |
| Anuncios repetidos | 27,324 | 26,900 |

### 3.2 Partición y prevención de fuga

- **Partición única 80/20, estratificada por estrato** (`03_particion_muestra.py`,
  `random_state=2026`), con 21,520 viviendas de entrenamiento y 5,380 de prueba. Es
  aleatoria y no temporal porque `datetime` solo cubre tres meses. Se estratifica porque
  el estrato 1 tiene muy pocas viviendas. Todos los modelos, incluidos los de texto, se
  evalúan sobre el mismo conjunto de prueba.
- **El conjunto de prueba no se toca** hasta la evaluación final. Los hiperparámetros y la
  selección de modelos se hacen con validación cruzada de 5 folds (`KFold`,
  `random_state=2026`) solo sobre entrenamiento.
- **Las transformaciones se ajustan en entrenamiento:** las dummies se definen en
  entrenamiento y la prueba se alinea a esas columnas; el escalador se ajusta en
  entrenamiento y solo transforma la prueba. No se usan agregados del precio por barrio o
  localidad, que exigirían calcularse dentro de cada fold.
- **El precio se enmascara en el texto:** antes de cualquier modelo de texto, las cifras
  de dinero, los teléfonos y los correos de la descripción se reemplazan por marcadores
  (ver 3.4).
- **Se eliminan los anuncios repetidos** (ver 3.1).
- **La semilla `random_state=2026` es la misma** en toda partición, validación y modelo
  aleatorio.

### 3.3 Línea base y modelos clásicos (`04_estimacion_modelos.py`)

| Modelo | Variables | Papel |
| --- | --- | --- |
| Regresión lineal | área, habitaciones, estrato, antigüedad y localidad | **Línea base**: todo modelo se reporta contra ella |
| Regresión lineal completa | base + baños, parqueaderos, tipo de inmueble, latitud y longitud, distancias, amenidades | Mismo modelo con todas las variables |
| Lasso | conjunto completo | Regularización y selección de variables |
| Random Forest | conjunto completo | Modelo principal de la propuesta: captura no linealidades e interacciones sin especificarlas, necesita poco ajuste y permite ver la importancia de las variables |
| XGBoost | conjunto completo | Comparación, como en clase |

- Cada modelo se estima con el **objetivo en log(precio) y en niveles**. En los lineales
  en log, el área entra en log (especificación log-log). Las métricas se calculan siempre
  en pesos.
- `barrio` (1,387 categorías) no entra como variable: la ubicación fina se toma de la
  latitud, la longitud, la localidad y las distancias. `barrio` sí se usa para desagregar
  errores.
- Las grillas de hiperparámetros y su justificación están en `CLAUDE.md` ("Decisiones
  tomadas") y sus resultados en `04_cv_grilla_*.csv`.

### 3.4 Aprendizaje profundo con el texto del anuncio (`09`, `10`, `11`)

La columna `descripcion` trae atributos que no están en ninguna columna: vista, balcón,
remodelación, piso, dúplex, iluminación. También trae riesgos: el precio literal, la
administración o el barrio. El diseño es una escalera de complejidad, y cada peldaño se
compara con su pareja sin texto, estimada igual, para que la diferencia se pueda atribuir
al texto:

1. **Limpieza del texto** (`09_texto_limpieza.py`): reglas fijas, que no se aprenden de los
   datos, enmascaran el dinero (`<cifra_dinero>`), los teléfonos y los correos. El control
   en `09_enmascaramiento.csv` cuenta las descripciones que contienen el precio publicado
   antes y después de enmascarar. El mismo script crea 17 variables por palabras clave
   que describen solo la vivienda, sin variables de barrio, estrato ni negociación.
2. **Palabras clave y TF-IDF:** Random Forest con las variables por palabras clave, Ridge
   con TF-IDF y Random Forest con los componentes principales del TF-IDF.
3. **Transformer preentrenado** (`10_texto_embeddings.py`):
   `intfloat/multilingual-e5-base`, congelado y en una revisión fija, convierte cada
   descripción en un vector. No se entrena con estos datos ni ve el precio. Lee hasta 512
   tokens, y ninguna descripción se trunca.
4. **Red neuronal híbrida** (`11_modelos_texto.py`): un MLP en PyTorch (capas de 256 y 64,
   ReLU, Adam) que recibe las variables tabulares y los vectores. La validación cruzada
   elige el dropout y el weight decay. La parada temprana usa un 10% del entrenamiento de
   cada fold, nunca la prueba. Los vectores también entran al Random Forest por medio de
   componentes principales.
5. **Ablación:** cada variante se estima también sin estrato ni localidad, para ver si el
   texto reintroduce la ubicación.

`13_comparacion_final.py` reúne todas las variantes, clásicas y con texto, contra la línea
base.

### 3.5 Métricas y costo de los errores

- **RMSE** (principal), en pesos: penaliza más los errores grandes, que son los que
  generan pérdidas importantes en una compra o una venta.
- **MAPE** (secundaria): el error como porcentaje del valor de la vivienda, comparable
  entre estratos con precios muy distintos.
- Cada modelo se reporta en entrenamiento, validación cruzada y prueba, siempre junto a la
  línea base. El sobreajuste se diagnostica comparando el error de CV con el de prueba; el
  de entrenamiento es solo descriptivo.
- `05_analisis_errores_impacto.py` traduce el error a **costo esperado por vivienda**:
  sobrecosto para quien compra si el modelo sobrevalora, pérdida para quien vende si
  subvalora. `08_objetivos_practicos.py` lo expresa como el error típico, en pesos y en
  porcentaje, de una vivienda de cada estrato.

### 3.6 Desagregación por grupos

Los errores de prueba de todos los modelos se desagregan por **estrato** y por
**localidad**: RMSE, MAE, sesgo en pesos y relativo, y proporción de viviendas sobre y
subvaloradas. Los grupos con menos de 30 viviendas en prueba se marcan y no se interpretan.

### 3.7 Diseño de la evaluación de impacto

`05_analisis_errores_impacto.py` dimensiona una **prueba A/B** que compare el error de
precio entre quienes usan la línea base y quienes usan el modelo propuesto: tamaño de
muestra por brazo y efecto mínimo detectable, a dos colas con α = 0.05 y potencia de 0.80,
por estrato (`05_diseno_ab.csv`). Los demás indicadores (tiempo de venta, ahorro) y las
señales para reentrenar quedan como propuesta, porque no hay datos de uso real.

## 4. Cambios frente a la propuesta inicial

Insumo para la sección de limitaciones y aprendizajes del documento. El detalle de cada
cambio está en `CLAUDE.md` y en las bitácoras.

- **Aprendizaje profundo con el texto de la descripción:** no estaba en la propuesta. Se
  agregó por la estructura de los datos: el texto contiene atributos que no tiene ninguna
  columna.
- **Extracción de atributos con un LLM (IA generativa): no se implementó.** Se diseñó
  como complemento, para convertir la descripción en variables estructuradas, en
  [05_Notas/alternativas_aprendizaje_profundo_descripcion.md](05_Notas/alternativas_aprendizaje_profundo_descripcion.md).
  Por eso no existe el script `12_`: `13_comparacion_final.py` incluiría sus tablas si
  algún día se agregan.
- **Base de 2023 de la misma fuente: descartada.** Más de un tercio de las ventas de 2024
  reaparecen en ella con el mismo código (fuga si se mezclan), le faltan variables y no
  cabe en GitHub sin LFS.
- **Anuncios repetidos:** se eliminaron cuando se descubrió que el mismo anuncio quedaba en
  entrenamiento y en prueba. Esto cambió la partición y todos los resultados posteriores.
- **Validación:** se pasó de un ciclo manual sobre `KFold` a `cross_validate` y
  `GridSearchCV`, y se ampliaron las grillas cuando un hiperparámetro quedaba en el borde.
- **Diagnóstico de sobreajuste:** se dejó de usar la regla del 10% entre entrenamiento y
  prueba, que está pensada para clasificación, y se compara el error de CV con el de
  prueba.

## 5. Limitaciones conocidas

- **Precio publicado, no de transacción:** el modelo aprende lo que piden los vendedores,
  incluido su margen de negociación.
- **Ventana de tres meses (jul–sep 2024):** no permite una validación temporal ni medir
  cómo se degrada el modelo en el tiempo.
- **Cobertura de los portales:** la base solo incluye los anuncios de los portales
  rastreados, con predominio de apartamentos, estratos altos y algunas localidades. Hay
  localidades y estratos con pocas viviendas en prueba.
- **Gemelos:** las unidades parecidas de un mismo edificio pueden quedar en entrenamiento y
  en prueba. Su efecto se mide en `05_sensibilidad_gemelos.csv` y
  `11_sensibilidad_duplicados.csv`.
- **Texto:** la fuente corta la descripción en 1,000 caracteres; los nombres de barrio no se
  enmascaran; las variables por palabras clave son una aproximación, no una clasificación
  verificada a mano.
- **Coordenadas ajustadas** (`coords_modified`) y valores atípicos que se eliminaron porque
  no se podían corregir.
- **Impacto:** no hay datos de uso real, así que la evaluación de impacto es un diseño.

## 6. IA responsable

- **Variables sensibles:** estrato, localidad y barrio. Están muy asociadas entre sí
  (`02_asociacion_variables_sensibles.csv`) y reflejan desigualdades históricas de
  inversión urbana.
- **A quién afectan los errores:** una sobrevaloración encarece la compra; una
  subvaloración reduce lo que recibe quien vende y, si el modelo se usara para tasar,
  también el crédito hipotecario o el acceso a subsidios. El riesgo se concentra en los
  hogares de estratos bajos y de zonas periféricas, que además tienen menos
  representación en la base.
- **Cómo se mide:** errores y sesgo por estrato y localidad para todos los modelos
  (`05_errores_por_*.csv`, `05_costo_esperado_por_estrato.csv`, `13_errores_por_*.csv` y
  `13_resumen_sesgos.csv`), una ablación sin estrato ni localidad y la marca de grupos
  pequeños.
- **Mitigaciones incluidas en el diseño:** el texto no genera variables de barrio,
  estrato ni negociación; el precio se enmascara en la descripción; `barrio` no entra como
  variable. Las mitigaciones de uso se discuten en el documento.

## 7. Uso de herramientas de IA

Por la política del curso, el uso de IA generativa se documenta en la sección "Uso de IA" de
cada bitácora en [06_Bitacoras/](06_Bitacoras/). En resumen:

- **Herramienta:** Claude Code (Anthropic), con los modelos Claude Sonnet 5, Sonnet 5.5 y
  Opus 5.5, en VS Code. El archivo [CLAUDE.md](CLAUDE.md) le fija las reglas metodológicas
  del proyecto.
- **Para qué:** perfilar el JSON crudo, proponer y escribir los scripts del pipeline,
  diagnosticar problemas de datos (anuncios repetidos, precio literal en el texto) y de
  tiempo de cómputo, correr el pipeline y redactar bitácoras, notas y este README.
- **Cómo se verificó:**
  - las cifras salen de corridas, no se escriben a mano;
  - los scripts verifican tipos, ausencia de N/A, partición disjunta y que el Random
    Forest de `11` reproduzca las métricas de `04`;
  - las tablas se compararon contra las de corridas anteriores después de cada cambio;
  - las figuras se revisaron visualmente;
  - el enmascaramiento se revisó a mano con ejemplos de cada regla;
  - cada decisión de exclusión o de diseño la tomó el equipo y quedó registrada en
    `CLAUDE.md`.
- **Modelo de lenguaje dentro del pipeline:** `multilingual-e5-base` solo convierte texto en
  vectores. No genera texto ni se entrenó con estos datos.

## 8. Cómo reproducir

### Requisitos

- Python 3.13 (probado con 3.13.9 en macOS).
- Unos 3 GB de disco para el entorno (PyTorch) y el modelo de texto.
- Internet la primera vez que se corre `10_texto_embeddings.py`, que descarga el modelo
  `intfloat/multilingual-e5-base` de Hugging Face (≈ 1 GB). Si los vectores versionados
  coinciden con la base, el script no descarga nada.
- Entre una hora y una hora y media para el pipeline completo en un portátil. No hace falta GPU; en
  Mac con Apple Silicon el script 10 usa `mps` si está disponible.

### Pasos

```bash
git clone https://github.com/SantiagoMunozM/proyecto-he2-ia-aplicada.git
cd proyecto-he2-ia-aplicada
python3.13 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt    # versiones fijas
python 00_main.py                  # corre 01 a 13 en orden y se detiene si alguno falla
```

Cada script se puede correr por separado desde la raíz del repositorio
(`python 02_Scripts/04_estimacion_modelos.py`), siempre que ya existan sus insumos. Los
scripts usan rutas relativas a la raíz, no dependen de variables en memoria de otro script
y sobrescriben sus salidas en cada corrida.

### Scripts

| # | Script | Qué hace | Salidas principales | Tiempo aprox. |
| --- | --- | --- | --- | --- |
| 01 | `01_limpieza_datos.py` | Lee y normaliza el JSON, aplica alcance, filtros y eliminación de repetidos | base limpia, `01_*.csv` | < 1 min |
| 02 | `02_analisis_descriptivo.py` | Describe la base limpia por estrato y localidad | `02_*.csv`, `02_*.png` | < 1 min |
| 03 | `03_particion_muestra.py` | Partición 80/20 estratificada | `particion_train_test.csv`, `03_*.csv` | < 1 min |
| 04 | `04_estimacion_modelos.py` | Línea base, lineal completo, Lasso, RF y XGBoost, en log y en niveles | `04_*.csv`, `04_*.png` | 15 a 27 min |
| 05 | `05_analisis_errores_impacto.py` | Errores por grupo, costo esperado, diseño A/B, sensibilidad a gemelos | `05_*.csv`, `05_*.png` | < 1 min |
| 06 | `06_figuras_presentacion.py` | Redibuja figuras con la paleta de la presentación de avance | `06_*.png` | < 1 min |
| 07 | `07_perfil_descripcion.py` | Perfil del texto de `descripcion` | `07_*.csv` | < 1 min |
| 08 | `08_objetivos_practicos.py` | Error típico por estrato en pesos y un ejemplo | `08_*.csv` | < 1 min |
| 09 | `09_texto_limpieza.py` | Enmascaramiento y variables por palabras clave | `descripcion_limpia.csv`, `09_*.csv` | < 1 min |
| 10 | `10_texto_embeddings.py` | Vectores e5 de cada descripción (no recalcula si ya coinciden) | `embeddings_e5_base.npz`, `10_*.csv` | ≈ 14 min si recalcula |
| 11 | `11_modelos_texto.py` | Variantes con texto y sus parejas sin texto, con ablación | `11_*.csv` | 33 a 67 min |
| 13 | `13_comparacion_final.py` | Todas las variantes contra la línea base y resumen de sesgos | `13_*.csv`, `13_*.png` | < 1 min |
| 14 | `14_figuras_informe.py` | Figuras del informe final (fondo blanco, paleta sobria) a partir de las tablas de 05 y 13 | `14_*.png` | < 1 min |

Las salidas de tablas van a `03_Resultados/Tablas/` y las de figuras a
`03_Resultados/Figuras/`, con el prefijo del script que las produce.

### Reproducibilidad numérica

Todas las fuentes de aleatoriedad usan `random_state=2026`, y PyTorch fija su semilla.
Verificación del 1 de diciembre de 2026: se clonó el repositorio en una carpeta nueva, se
instaló el entorno desde `requirements.txt` y se corrió `python 00_main.py` completo (83 min,
sin errores, en macOS con Apple Silicon). Todas las tablas regeneradas coinciden con las
versionadas: la mayor diferencia relativa es de 1e-11, por redondeo de punto flotante. Las
únicas columnas que cambian son las de tiempo de cómputo (`segundos`,
`segundos_estimacion`), y las figuras quedaron idénticas. En otro sistema operativo o
procesador pueden aparecer diferencias en los últimos decimales.

## 9. Estructura del repositorio y mapa de salidas

```text
00_main.py          corre el pipeline completo en orden
requirements.txt    versiones fijas del entorno
01_Datos/
  01_Crudos/        datos originales (nunca se modifican)
  02_Limpios/       datos limpios y transformados, listos para los modelos
02_Scripts/         scripts numerados en orden de ejecución
03_Resultados/
  Tablas/           tablas generadas (prefijo = script que las produce)
  Figuras/          figuras generadas (prefijo = script que las produce)
04_Presentaciones/  presentaciones del curso y borradores
05_Notas/           notas de diseño
06_Bitacoras/       bitácora de cada sesión de trabajo
07_Recursos/        material de referencia
CLAUDE.md           reglas, decisiones y restricciones de muestra
HANDOFF.md          estado del proyecto y siguiente paso
```

El flujo de datos va en un solo sentido: `01_Crudos` → `02_Limpios` → `03_Resultados`.

Dónde está cada insumo del documento final:

| Sección del documento | Tablas y figuras |
| --- | --- |
| Datos y limpieza | `01_perdida_observaciones.csv`, `01_perdida_por_localidad_estrato.csv`, `01_duplicados_eliminados.csv`, `02_*` |
| Partición | `03_composicion_particion.csv` |
| Modelos clásicos | `04_metricas_modelos.csv`, `04_hiperparametros.csv`, `04_cv_grilla_*.csv`, `04_importancia_variables.csv` |
| Modelos con texto | `09_enmascaramiento.csv`, `11_metricas_modelos_texto.csv`, `11_cv_grillas.csv`, `11_importancia_variables.csv` |
| Comparación final | `13_comparacion_modelos.csv`, `13_rmse_todas_variantes.png`, `13_cambio_texto_vs_pareja.png` |
| Costo de los errores | `05_costo_esperado_por_estrato.csv`, `08_error_tipico_por_estrato.csv`, `08_ejemplo_vivienda.csv` |
| Evaluación de impacto | `05_diseno_ab.csv` |
| IA responsable | `05_errores_por_*.csv`, `13_errores_por_*.csv`, `13_resumen_sesgos.csv`, `13_ablacion_estrato_localidad.png` |
| Robustez | `05_sensibilidad_gemelos.csv`, `11_sensibilidad_duplicados.csv` |

## 10. Documentación del proceso

Estos archivos no hacen falta para reproducir los resultados, pero documentan cómo se llegó
a ellos:

- [CLAUDE.md](CLAUDE.md): reglas de trabajo y metodológicas, tabla de decisiones con su
  justificación, análisis descartados y restricciones de muestra. También son las
  instrucciones que seguía el asistente de código.
- [HANDOFF.md](HANDOFF.md): estado del proyecto y siguiente paso, con un registro breve de
  cada sesión.
- [06_Bitacoras/](06_Bitacoras/): qué se hizo en cada sesión, por qué, qué se descubrió y
  cómo se usó la IA.
- [05_Notas/](05_Notas/): nota de diseño de las alternativas de aprendizaje profundo e IA
  generativa con la descripción.
- [04_Presentaciones/](04_Presentaciones/): propuesta, presentación de avance y borradores.
  Las cifras de las presentaciones antiguas pueden no coincidir con la corrida actual,
  porque son anteriores a cambios como la eliminación de repetidos.
- [.claude/skills/registrar-sesion/](.claude/skills/registrar-sesion/SKILL.md):
  procedimiento con el que se escribían las bitácoras y se actualizaba el handoff.

## 11. Referencias

- builker-col (erik172 en Kaggle). *Bogotá Apartments* (v2.0.0, agosto de 2024).
  <https://www.kaggle.com/datasets/erik172/bogota-apartments> y
  <https://github.com/builker-col/bogota-apartments>
- Datos Abiertos Bogotá, TransMilenio y Lab Urbano Bogotá: fuentes de las capas de
  `external/` (detalle en su README).
- Wang, L., et al. (2024). *Multilingual E5 Text Embeddings: A Technical Report*. Modelo
  `intfloat/multilingual-e5-base`, <https://huggingface.co/intfloat/multilingual-e5-base>
- Rosen, S. (1974). Hedonic Prices and Implicit Markets: Product Differentiation in Pure
  Competition. *Journal of Political Economy*, 82(1), 34–55.
- Pedregosa, F., et al. (2011). Scikit-learn: Machine Learning in Python. *JMLR*, 12,
  2825–2830.
- Chen, T., y Guestrin, C. (2016). XGBoost: A Scalable Tree Boosting System. *KDD '16*.
- Paszke, A., et al. (2019). PyTorch: An Imperative Style, High-Performance Deep Learning
  Library. *NeurIPS 32*.
