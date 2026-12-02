# Bitácora — 2026-12-01: README final, verificación en clon limpio y cierre del repositorio

**Integrantes en la sesión:** Santiago Muñoz (inferido del usuario de git).

## Resumen

El objetivo era dejar el repositorio cerrado antes de escribir el documento final, con un
README que (a) le permita a un tercero reproducir datos y resultados desde un clon limpio y
(b) siga el orden de la hoja "Entregable final" de `../Rubrica_Proyecto_Final.xlsx`, para
que sirva de esqueleto del documento. Por decisión del usuario, el README no incluye cifras
de resultados ni al cliente: eso se agrega en el documento.

Se revisó la rúbrica final y se tomaron tres decisiones con el usuario: el paso 12
(extracción con LLM) se declara no implementado; los archivos internos (`CLAUDE.md`,
`HANDOFF.md`, `.claude/skills`, borradores de `04_Presentaciones/`, rama `santiago`) se
conservan y el README explica para qué sirve cada uno; y la reproducibilidad se verifica con
una corrida completa en un clon limpio antes de etiquetar `v1.0`.

El "Siguiente objetivo" que traía `HANDOFF.md` (borrador de la presentación de texto) ya
estaba resuelto en el repositorio (`04_Presentaciones/borrador_aprendizaje_profundo.md`,
commit `63005c1`); esta sesión no lo trabajó.

## Archivos

- Creados: esta bitácora.
- Modificados: `README.md` (reescrito), `HANDOFF.md`, `02_Scripts/13_comparacion_final.py`
  (solo el docstring).
- Eliminados: ninguno.
- Fuera del repo: `../README_proyecto_vivienda_Bogota.pdf`, una versión en PDF del README
  para compartir con el equipo.

## Detalle por archivo

### `README.md`

Se reescribió con estas secciones: problema (con la motivación económica: información
asimétrica y precios hedónicos), datos (origen, cómo obtener la base desde Kaggle, cuidados
de formato, datos externos y derivados), metodología (limpieza con la tabla de pérdida de
observaciones, partición y prevención de fuga, modelos clásicos, aprendizaje profundo con
el texto, métricas y costo de los errores, desagregación por grupos, diseño de la
evaluación de impacto), cambios frente a la propuesta, limitaciones, IA responsable, uso de
herramientas de IA (resumen de las bitácoras), cómo reproducir (requisitos, pasos para
macOS/Linux y Windows, tabla de scripts con tiempos, nota de reproducibilidad numérica),
estructura del repositorio con un mapa de qué tabla sustenta cada sección del documento,
documentación del proceso y referencias.

Decisiones:

- Se quitaron las cifras de resultados que tenía el README anterior (Cramér's V). Se
  conservan conteos que describen los datos: registros, pérdida por filtro y tamaños de la
  partición.
- Se anota que ningún script lee `01_Datos/01_Crudos/external/`, verificado con una
  búsqueda en `02_Scripts/`: la base ya trae las distancias.
- Los tiempos por script se dan como rangos (04: 15 a 27 min; 11: 33 a 67 min), porque
  varían entre corridas y máquinas.

### `02_Scripts/13_comparacion_final.py`

En el docstring, "el número 12 queda para…" pasa a "no se implementó". El código no
cambia: las tablas `12_*` ya eran opcionales.

### `HANDOFF.md`

Nuevo siguiente objetivo (documento final), estado actualizado (verificación de
`00_main.py`, README final, tiempos) y entrada en el registro.

## Resultados nuevos (tablas, figuras, métricas)

No hay resultados nuevos. **Verificación de reproducibilidad:** se clonó el remoto
(`63005c1`) en una carpeta temporal, se creó un entorno nuevo con `requirements.txt` y se
corrió `00_main.py` completo: 83.1 min, sin errores. El 11 tardó 66.6 min frente a unos
33 de la corrida anterior, y el 10 no recalculó los vectores. 21 tablas cambiaron en git,
pero fuera de las columnas de tiempo (`segundos`, `segundos_estimacion`) la mayor
diferencia relativa es de 1.2e-11, por redondeo de punto flotante. Ninguna figura cambió.
Las tablas regeneradas no se versionaron: se conservan las del repositorio.

## Uso de IA

- **Herramienta:** Claude Code (Claude Opus 5.5) en VS Code.
- **Para qué:** leer la rúbrica final y la documentación del repositorio, proponer el plan
  de cierre, redactar el README, el docstring, el HANDOFF y esta bitácora, correr la
  verificación en el clon limpio, comparar las tablas y generar el PDF del README.
- **Cómo se verificó:**
  - Un script comprobó que cada enlace relativo y cada nombre de script o tabla citado en
    el README existe en el repositorio.
  - Las afirmaciones sobre el uso de IA se tomaron de las secciones "Uso de IA" de las
    bitácoras previas.
  - La reproducibilidad se midió con la comparación de tablas descrita arriba, no se
    supuso.
  - El PDF se revisó página por página.
  - El usuario tomó las tres decisiones de cierre.

## Pendientes

- Escribir el documento final a partir del README, agregando el cliente, los resultados y
  la recomendación (siguiente objetivo de `HANDOFF.md`).
- Siguen sin confirmar con el equipo las decisiones marcadas como pendientes en `CLAUDE.md`
  (librerías de texto, barrios sin enmascarar, `cross_validate`/`GridSearchCV`, repetidos,
  umbral de 30).
- La rama `santiago` sigue en el remoto, desactualizada frente a `main`; no se tocó.
