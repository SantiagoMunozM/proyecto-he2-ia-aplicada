"""
14_figuras_informe.py

Figuras del informe final, con fondo blanco y una paleta sobria (azul, ocre y
verde-azulado, la misma familia de las figuras de Ciencia de Datos). No estima
nada: solo lee las tablas que ya produjeron 05_analisis_errores_impacto.py y
13_comparacion_final.py. Las figuras no llevan título porque el título y la
numeración van en el documento; cada una trae una nota corta con el alcance.

Insumos:
    03_Resultados/Tablas/13_comparacion_modelos.csv
    03_Resultados/Tablas/13_errores_por_estrato.csv
    03_Resultados/Tablas/13_resumen_sesgos.csv
    03_Resultados/Tablas/05_costo_esperado_por_estrato.csv
    03_Resultados/Tablas/05_sensibilidad_gemelos.csv
    03_Resultados/Tablas/11_sensibilidad_duplicados.csv
    03_Resultados/Tablas/05_comparacion_por_localidad.csv

Salidas (03_Resultados/Figuras/):
    14_rmse_prueba_modelos.png         RMSE de prueba de todos los modelos
    14_costo_comprador_vendedor.png    sobrecosto del comprador y pérdida del vendedor
    14_error_por_estrato.png           RMSE (y MAPE) por estrato, línea base vs. RF
    14_ablacion_estrato_localidad.png  MAPE por estrato con y sin estrato y localidad
    14_sensibilidad_gemelos.png        resultados con y sin gemelos en la prueba
    14_sesgo_estrato.png               sobre/subvaloración media por estrato
    14_sesgo_localidad.png             sobre/subvaloración media por localidad

Se corre desde la raíz del repo: python 02_Scripts/14_figuras_informe.py
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Rutas (ancladas a la raíz del proyecto, que es la carpeta padre de 02_Scripts)
# ---------------------------------------------------------------------------
RAIZ = Path(__file__).resolve().parent.parent
TABLAS = RAIZ / "03_Resultados" / "Tablas"
FIGURAS = RAIZ / "03_Resultados" / "Figuras"
FIGURAS.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Paleta y formato
# ---------------------------------------------------------------------------
# Tres colores desaturados que se distinguen entre sí (también con daltonismo).
# El significado es fijo en todas las figuras: azul = Random Forest (o el
# objetivo en niveles), gris = línea base, verde-azulado = versión sin estrato
# ni localidad, ocre = objetivo en log(precio).
AZUL = "#2B5FA3"
OCRE = "#B8863B"
VERDE = "#0E8A6C"
GRIS_BASE = "#A9A79F"

# grises de estructura: texto, texto secundario, notas y grilla
GRIS_TEXTO = "#0b0b0b"
GRIS_SECUNDARIO = "#52514e"
GRIS_NOTA = "#898781"
GRIS_GRILLA = "#e1e0d9"

ANCHO, ALTO, DPI = 9, 6, 300
UMBRAL_GRUPO = 30  # viviendas mínimas en prueba para interpretar un grupo (script 05)
ESCALA_INFORME = "niveles"  # escala del modelo elegido, la que reporta el informe

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
    "font.size": 12,
    "text.color": GRIS_TEXTO,
    "axes.labelcolor": GRIS_SECUNDARIO,
    "axes.edgecolor": GRIS_SECUNDARIO,
    "xtick.color": GRIS_SECUNDARIO,
    "ytick.color": GRIS_TEXTO,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "legend.frameon": False,
    "axes.unicode_minus": True,
})


def estilo_ejes(ax, eje_grilla="y"):
    """Quita bordes y marcas y deja solo una grilla tenue en el eje indicado."""
    for lado in ["top", "right", "left", "bottom"]:
        ax.spines[lado].set_visible(False)
    ax.tick_params(length=0)
    ax.grid(axis=eje_grilla, color=GRIS_GRILLA, linewidth=0.8)
    ax.set_axisbelow(True)


def nota(fig, texto):
    """Nota al pie corta, alineada a la izquierda."""
    fig.text(0.02, 0.015, texto, ha="left", va="bottom", fontsize=9, color=GRIS_NOTA)


def guardar(fig, nombre):
    """Guarda la figura en el tamaño común, con fondo blanco explícito, y la cierra."""
    fig.savefig(FIGURAS / nombre, dpi=DPI, facecolor="white")
    plt.close(fig)
    print(f"Guardada: 03_Resultados/Figuras/{nombre}")


def millones(x):
    return x / 1e6


# ---------------------------------------------------------------------------
# Lectura de tablas
# ---------------------------------------------------------------------------
comparacion = pd.read_csv(TABLAS / "13_comparacion_modelos.csv")
errores_estrato = pd.read_csv(TABLAS / "13_errores_por_estrato.csv")
sesgos = pd.read_csv(TABLAS / "13_resumen_sesgos.csv")
costo = pd.read_csv(TABLAS / "05_costo_esperado_por_estrato.csv")
gemelos = pd.read_csv(TABLAS / "05_sensibilidad_gemelos.csv")
duplicados = pd.read_csv(TABLAS / "11_sensibilidad_duplicados.csv")
localidades = pd.read_csv(TABLAS / "05_comparacion_por_localidad.csv")

# estratos que se interpretan (al menos UMBRAL_GRUPO viviendas en prueba)
errores_estrato = errores_estrato[errores_estrato["estrato"].astype(str).str.isdigit()].copy()
errores_estrato["estrato"] = errores_estrato["estrato"].astype(int)
ESTRATOS = sorted(errores_estrato.loc[errores_estrato["n_prueba"] >= UMBRAL_GRUPO, "estrato"].unique())
ESTRATOS_OMITIDOS = errores_estrato.loc[errores_estrato["n_prueba"] < UMBRAL_GRUPO] \
    .drop_duplicates("estrato").set_index("estrato")["n_prueba"]
N_PRUEBA = int(costo.loc[(costo["estrato"] == "TODAS") & (costo["escala"] == ESCALA_INFORME), "n_prueba"].iloc[0])
texto_omitidos = ", ".join(f"estrato {e} ({n} viviendas)" for e, n in ESTRATOS_OMITIDOS.items())


def fila_estrato(modelo, escala=ESCALA_INFORME):
    sub = errores_estrato[(errores_estrato["modelo"] == modelo) & (errores_estrato["escala"] == escala)]
    return sub.set_index("estrato").loc[ESTRATOS]


# ---------------------------------------------------------------------------
# 1. RMSE de prueba de todos los modelos evaluados
# ---------------------------------------------------------------------------
# Puntos por modelo (niveles y log) agrupados por familia. El modelo elegido es
# el de menor RMSE de validación cruzada (solo entrenamiento), no el de prueba.
GRUPOS = [
    ("Métodos clásicos", ["lineal_base", "lineal_completo", "lasso", "ridge_tabular",
                          "xgboost", "random_forest"]),
    ("Red neuronal y texto", ["mlp_tabular", "mlp_e5", "mlp_e5_pca", "ridge_tfidf",
                              "rf_palabras_clave", "rf_tfidf_pca", "rf_e5_pca"]),
    ("Sin estrato ni localidad", ["rf_sin_ubicacion", "rf_e5_pca_sin_ubicacion"]),
]
elegido = comparacion.loc[comparacion["rmse_cv"].idxmin()]
rmse = comparacion.pivot_table(index="modelo", columns="escala", values="rmse_prueba").apply(millones)
nombres = comparacion.drop_duplicates("modelo").set_index("modelo")["nombre"]

fig, ax = plt.subplots(figsize=(ANCHO, ALTO))
fig.subplots_adjust(left=0.30, right=0.84, top=0.90, bottom=0.14)
y, posiciones, etiquetas, encabezados = 0, [], [], []
for titulo, modelos in GRUPOS:
    encabezados.append((y, titulo))
    y += 1
    # dentro de cada grupo, de menor a mayor RMSE en niveles
    for modelo in sorted(modelos, key=lambda m: rmse.loc[m, "niveles"]):
        posiciones.append((y, modelo))
        y += 1
    y += 0.5

for pos, modelo in posiciones:
    niv, log = rmse.loc[modelo, "niveles"], rmse.loc[modelo, "log"]
    ax.plot([niv, log], [pos, pos], color=GRIS_GRILLA, linewidth=2.5, zorder=1)
    ax.scatter(log, pos, s=55, color=OCRE, zorder=2)
    ax.scatter(niv, pos, s=55, color=AZUL, zorder=3)
    es_elegido = modelo == elegido["modelo"]
    peso = "bold" if es_elegido else "normal"
    ax.text(-0.01, pos, nombres[modelo], transform=ax.get_yaxis_transform(), ha="right",
            va="center", fontsize=11, fontweight=peso)
    # columna de valores a la derecha del panel
    ax.text(1.04, pos, f"{niv:.0f}", transform=ax.get_yaxis_transform(), ha="center",
            va="center", fontsize=10.5, color=AZUL, fontweight=peso)
    ax.text(1.13, pos, f"{log:.0f}", transform=ax.get_yaxis_transform(), ha="center",
            va="center", fontsize=10.5, color=OCRE)
for pos, titulo in encabezados:
    ax.text(-0.43, pos, titulo, transform=ax.get_yaxis_transform(), ha="left", va="center",
            fontsize=11.5, fontweight="bold")
ax.text(1.04, -1.2, "Niveles", transform=ax.get_yaxis_transform(), ha="center", va="center",
        fontsize=10, color=AZUL, fontweight="bold")
ax.text(1.13, -1.2, "Log", transform=ax.get_yaxis_transform(), ha="center", va="center",
        fontsize=10, color=OCRE, fontweight="bold")

ax.set_ylim(y - 0.5, -1.8)
ax.set_yticks([])
ax.set_xlim(280, 500)
ax.set_xlabel("RMSE de prueba (millones de COP)")
estilo_ejes(ax, "x")
nota(fig, f"Muestra de prueba ({N_PRUEBA:,} viviendas). En negrita, el modelo con menor RMSE de "
          "validación cruzada.")
guardar(fig, "14_rmse_prueba_modelos.png")

# ---------------------------------------------------------------------------
# 2. Costo esperado por tipo de cliente: comprador (sobrevaloración) y vendedor
#    (subvaloración), línea base vs. Random Forest
# ---------------------------------------------------------------------------
c = costo[costo["escala"] == ESCALA_INFORME].copy()
c = c[c["estrato"].isin([str(e) for e in ESTRATOS] + ["TODAS"])]
c["etiqueta"] = c["estrato"].replace({"TODAS": "Todos"})
x = np.arange(len(c), dtype=float)
x[-1] += 0.6  # separa el total de los estratos
ancho = 0.38
PANELES = [
    ("Comprador: sobrecosto esperado", "sobrecosto_comprador_cop"),
    ("Vendedor: pérdida esperada", "perdida_vendedor_cop"),
]

fig, ejes = plt.subplots(1, 2, figsize=(ANCHO, ALTO), sharey=True)
fig.subplots_adjust(left=0.08, right=0.98, top=0.82, bottom=0.17, wspace=0.08)
for ax, (titulo, columna) in zip(ejes, PANELES):
    base = millones(c[f"{columna}_base"].to_numpy())
    rf = millones(c[f"{columna}_rf"].to_numpy())
    ax.bar(x - ancho / 2, base, ancho, color=GRIS_BASE, label="Línea base")
    ax.bar(x + ancho / 2, rf, ancho, color=AZUL, label="Random Forest")
    for xi, b, r in zip(x, base, rf):
        ax.text(xi - ancho / 2, b + 3, f"{b:.0f}", ha="center", va="bottom", fontsize=8.5,
                color=GRIS_SECUNDARIO)
        ax.text(xi + ancho / 2, r + 3, f"{r:.0f}", ha="center", va="bottom", fontsize=8.5,
                color=AZUL, fontweight="bold")
    ax.set_xticks(x, c["etiqueta"])
    ax.set_title(titulo, loc="left", fontsize=12.5, fontweight="bold", pad=10)
    ax.set_xlabel("Estrato")
    estilo_ejes(ax, "y")
ejes[0].set_ylabel("Millones de COP por vivienda")
ejes[0].legend(loc="upper left", bbox_to_anchor=(0, 1.2), ncol=2, fontsize=11)
nota(fig, f"Objetivo en {ESCALA_INFORME}, muestra de prueba. Comprador: sobrevaloración; vendedor: "
          f"subvaloración. Se omite el {texto_omitidos}.")
guardar(fig, "14_costo_comprador_vendedor.png")

# ---------------------------------------------------------------------------
# 3. Error por estrato: RMSE con el MAPE entre paréntesis
# ---------------------------------------------------------------------------
base = fila_estrato("lineal_base")
rf = fila_estrato("random_forest")
x = np.arange(len(ESTRATOS))

fig, ax = plt.subplots(figsize=(ANCHO, ALTO))
fig.subplots_adjust(left=0.09, right=0.98, top=0.88, bottom=0.14)
for desplazamiento, datos, color, nombre, peso in [
    (-ancho / 2, base, GRIS_BASE, "Línea base", "normal"),
    (ancho / 2, rf, AZUL, "Random Forest", "bold"),
]:
    alturas = millones(datos["rmse"].to_numpy())
    ax.bar(x + desplazamiento, alturas, ancho, color=color, label=nombre)
    for xi, h, m in zip(x, alturas, datos["mape"]):
        ax.text(xi + desplazamiento, h + 6, f"{h:.0f}\n({m:.1f}%)", ha="center", va="bottom",
                fontsize=9, linespacing=1.15, fontweight=peso,
                color=AZUL if color == AZUL else GRIS_SECUNDARIO)
ax.set_xticks(x, [f"{e}\nn={int(n):,}" for e, n in zip(ESTRATOS, rf["n_prueba"])])
ax.set_xlabel("Estrato (viviendas en prueba)")
ax.set_ylabel("RMSE de prueba (millones de COP)")
ax.set_ylim(0, millones(max(base["rmse"].max(), rf["rmse"].max())) * 1.18)
estilo_ejes(ax, "y")
ax.legend(loc="upper left", bbox_to_anchor=(0, 1.1), ncol=2, fontsize=11)
nota(fig, f"Objetivo en {ESCALA_INFORME}. Sobre cada barra, el RMSE y entre paréntesis el MAPE. "
          f"Se omite el {texto_omitidos}.")
guardar(fig, "14_error_por_estrato.png")

# ---------------------------------------------------------------------------
# 4. IA responsable: MAPE por estrato con y sin estrato y localidad
# ---------------------------------------------------------------------------
resumen = sesgos[sesgos["escala"] == ESCALA_INFORME].set_index("modelo")
# la altura de la etiqueta de cada serie es fija porque ambas líneas casi se
# tocan en el estrato 6
SERIES = [
    ("random_forest", "Random Forest", AZUL, 12.6),
    ("rf_sin_ubicacion", "Sin estrato ni localidad", VERDE, 16.2),
]

fig, ax = plt.subplots(figsize=(ANCHO, ALTO))
fig.subplots_adjust(left=0.09, right=0.80, top=0.86, bottom=0.14)
for modelo, nombre, color, y_etiqueta in SERIES:
    mape = fila_estrato(modelo)["mape"].to_numpy()
    ax.plot(ESTRATOS, mape, color=color, linewidth=2.5, marker="o", markersize=8)
    for e, m in zip(ESTRATOS, mape):
        desplazamiento = 10 if modelo == "rf_sin_ubicacion" else -16
        ax.annotate(f"{m:.1f}", (e, m), textcoords="offset points", xytext=(0, desplazamiento),
                    ha="center", fontsize=9.5, color=color)
    # etiqueta directa al final de la línea, con la brecha y el MAPE total
    r = resumen.loc[modelo]
    ax.text(ESTRATOS[-1] + 0.25, y_etiqueta,
            f"{nombre}\nBrecha: {r['brecha_mape_estrato_pp']:.1f} pp\nMAPE total: {r['mape_prueba']:.1f}%",
            ha="left", va="center", fontsize=10.5, color=color, fontweight="bold", linespacing=1.3)
ax.set_xticks(ESTRATOS)
ax.set_xlim(ESTRATOS[0] - 0.3, ESTRATOS[-1] + 0.2)
ax.set_xlabel("Estrato")
ax.set_ylabel("MAPE de prueba (%)")
ax.set_ylim(6, 17)
ax.set_clip_on(False)
estilo_ejes(ax, "y")
nota(fig, f"Objetivo en {ESCALA_INFORME}. Brecha: MAPE máximo menos mínimo entre estratos. La versión sin "
          "estrato ni localidad conserva latitud, longitud y distancias.")
guardar(fig, "14_ablacion_estrato_localidad.png")

# ---------------------------------------------------------------------------
# 5. Sensibilidad a los gemelos: viviendas de prueba con un anuncio casi idéntico
#    en entrenamiento (misma área, precio, coordenadas y habitaciones)
# ---------------------------------------------------------------------------
# Izquierda: MAPE de los modelos clásicos en las viviendas con y sin gemelo.
# Derecha: RMSE de prueba de todas las variantes con la muestra completa y sin
# las viviendas que tienen un gemelo o una descripción repetida.
CLASICOS = ["lineal_base", "lineal_completo", "lasso", "xgboost", "random_forest"]
g = gemelos[gemelos["escala"] == ESCALA_INFORME].pivot_table(
    index="modelo", columns="subconjunto", values="mape").loc[CLASICOS]
n_gemelo = gemelos.groupby("subconjunto")["n_prueba"].first()
d = duplicados[duplicados["escala"] == ESCALA_INFORME].pivot_table(
    index="modelo", columns="subconjunto", values="rmse").apply(millones)
d = d.sort_values("sin_duplicada_ni_gemelo", ascending=False)
n_dup = duplicados.groupby("subconjunto")["n_prueba"].first()
n_excluidas = int(n_dup["todas"] - n_dup["sin_duplicada_ni_gemelo"])

fig = plt.figure(figsize=(ANCHO, ALTO))
ax_izq = fig.add_axes([0.17, 0.17, 0.26, 0.62])
ax_der = fig.add_axes([0.71, 0.17, 0.19, 0.62])

# panel izquierdo: barras horizontales agrupadas por modelo, con el valor al
# final de cada barra para que las etiquetas no choquen entre sí
y_mod = np.arange(len(CLASICOS))
for desplazamiento, columna, color, etiqueta in [
    (-ancho / 2, "sin_gemelo", AZUL, f"Sin gemelo (n={n_gemelo['sin_gemelo']:,})"),
    (ancho / 2, "con_gemelo", OCRE, f"Con gemelo (n={n_gemelo['con_gemelo']:,})"),
]:
    ax_izq.barh(y_mod + desplazamiento, g[columna], ancho, color=color, label=etiqueta)
    for yi, v in zip(y_mod, g[columna]):
        ax_izq.text(v + 0.8, yi + desplazamiento, f"{v:.1f}", ha="left", va="center",
                    fontsize=9, color=color)
ax_izq.set_yticks(y_mod, [nombres[m] for m in CLASICOS], fontsize=10.5)
for etiqueta in ax_izq.get_yticklabels():
    if etiqueta.get_text() == nombres["random_forest"]:
        etiqueta.set_fontweight("bold")
ax_izq.set_ylim(len(CLASICOS) - 0.5, -0.6)
ax_izq.set_xlim(0, 48)
ax_izq.set_xlabel("MAPE de prueba (%)")
ax_izq.set_title("MAPE según tenga gemelo en entrenamiento", loc="right", fontsize=12,
                 fontweight="bold", pad=34)
ax_izq.legend(loc="upper left", bbox_to_anchor=(-0.45, 1.13), ncol=1, fontsize=9.5)
estilo_ejes(ax_izq, "x")

# panel derecho: puntos con la muestra completa y sin gemelos ni duplicadas
for pos, (modelo, filas) in enumerate(d.iterrows()):
    antes, despues = filas["todas"], filas["sin_duplicada_ni_gemelo"]
    ax_der.plot([antes, despues], [pos, pos], color=GRIS_GRILLA, linewidth=2.5, zorder=1)
    ax_der.scatter(antes, pos, s=40, color=GRIS_BASE, zorder=2)
    ax_der.scatter(despues, pos, s=40, color=AZUL, zorder=3)
    peso = "bold" if modelo == "random_forest" else "normal"
    ax_der.text(-0.04, pos, nombres[modelo], transform=ax_der.get_yaxis_transform(), ha="right",
                va="center", fontsize=9.5, fontweight=peso)
    ax_der.text(1.03, pos, f"+{despues - antes:.1f}", transform=ax_der.get_yaxis_transform(),
                ha="left", va="center", fontsize=9, color=AZUL, fontweight=peso)
ax_der.scatter([], [], s=40, color=GRIS_BASE, label=f"Todas (n={n_dup['todas']:,})")
ax_der.scatter([], [], s=40, color=AZUL, label=f"Sin gemelos ni repetidas (n={n_dup['sin_duplicada_ni_gemelo']:,})")
ax_der.set_yticks([])
ax_der.set_ylim(len(d) - 0.5, -0.7)
ax_der.set_xlim(300, 470)
ax_der.set_xticks([300, 350, 400, 450])
ax_der.set_xlabel("RMSE de prueba (millones de COP)")
ax_der.set_title("RMSE sin gemelos ni descripciones repetidas", loc="right", fontsize=12,
                 fontweight="bold", pad=34)
ax_der.legend(loc="upper right", bbox_to_anchor=(1.12, 1.13), ncol=1, fontsize=9.5,
              handletextpad=0.2)
estilo_ejes(ax_der, "x")
nota(fig, f"Objetivo en {ESCALA_INFORME}. Gemelo: vivienda de entrenamiento con igual área, precio, "
          f"coordenadas y habitaciones. A la derecha se excluyen {n_excluidas} viviendas.")
guardar(fig, "14_sensibilidad_gemelos.png")


def con_signo(v):
    """Porcentaje con signo explícito y el signo menos tipográfico."""
    return f"{v:+.1f}".replace("-", "−")


def rotular_signo(ax, x_texto):
    """Indica en el margen qué lado del cero es sobrevaloración y cuál subvaloración."""
    ax.text(x_texto, 0.97, "Sobrevalora (+)", transform=ax.transAxes, ha="left", va="top",
            fontsize=10, color=GRIS_SECUNDARIO, style="italic")
    ax.text(x_texto, 0.03, "Subvalora (−)", transform=ax.transAxes, ha="left", va="bottom",
            fontsize=10, color=GRIS_SECUNDARIO, style="italic")


# ---------------------------------------------------------------------------
# 6. Error relativo medio con signo por estrato: positivo = sobrevalora
# ---------------------------------------------------------------------------
SERIES_SESGO = [
    ("lineal_base", "Línea base", GRIS_BASE),
    ("random_forest", "Random Forest", AZUL),
    ("mlp_e5_pca", "MLP + e5 PCA (texto)", OCRE),
]
x = np.arange(len(ESTRATOS))
ancho_s = 0.27

fig, ax = plt.subplots(figsize=(ANCHO, ALTO))
fig.subplots_adjust(left=0.09, right=0.98, top=0.88, bottom=0.14)
for i, (modelo, nombre, color) in enumerate(SERIES_SESGO):
    valores = fila_estrato(modelo)["error_relativo_medio_pct"].to_numpy()
    desplazamiento = (i - 1) * ancho_s
    ax.bar(x + desplazamiento, valores, ancho_s, color=color, label=nombre)
    for xi, v in zip(x, valores):
        ax.text(xi + desplazamiento, v + (0.4 if v >= 0 else -0.4), con_signo(v), ha="center",
                va="bottom" if v >= 0 else "top", fontsize=8.5,
                color=GRIS_SECUNDARIO if color == GRIS_BASE else color,
                fontweight="bold" if modelo == "random_forest" else "normal")
ax.axhline(0, color=GRIS_SECUNDARIO, linewidth=1)
ax.set_xticks(x, [f"{e}\nn={int(n):,}" for e, n in zip(ESTRATOS, fila_estrato("random_forest")["n_prueba"])])
ax.set_xlabel("Estrato (viviendas en prueba)")
ax.set_ylabel("Error relativo medio con signo (%)")
ax.set_ylim(-15, 12)
estilo_ejes(ax, "y")
rotular_signo(ax, 0.88)
ax.legend(loc="upper left", bbox_to_anchor=(0, 1.1), ncol=3, fontsize=11)
nota(fig, f"Objetivo en {ESCALA_INFORME}, muestra de prueba. Promedio de (predicho − publicado) / publicado. "
          f"Se omite el {texto_omitidos}.")
guardar(fig, "14_sesgo_estrato.png")

# ---------------------------------------------------------------------------
# 7. Error relativo medio con signo por localidad (al menos UMBRAL_GRUPO viviendas)
# ---------------------------------------------------------------------------
# los nombres vienen en mayúsculas y sin tildes en la base; solo se ajustan para
# la etiqueta de la figura
NOMBRE_LOCALIDAD = {"CIUDAD BOLIVAR": "Ciudad Bolívar", "ENGATIVA": "Engativá", "FONTIBON": "Fontibón",
                    "USAQUEN": "Usaquén", "LOS MARTIRES": "Los Mártires"}
loc = localidades[(localidades["escala"] == ESCALA_INFORME) & (localidades["n_prueba"] >= UMBRAL_GRUPO)]
loc = loc.sort_values("sesgo_rel_medio_pct_rf", ascending=False).reset_index(drop=True)
n_omitidas = int(((localidades["escala"] == ESCALA_INFORME) & (localidades["n_prueba"] < UMBRAL_GRUPO)).sum())

fig, ax = plt.subplots(figsize=(ANCHO, ALTO))
fig.subplots_adjust(left=0.24, right=0.86, top=0.88, bottom=0.14)
for pos, f in loc.iterrows():
    base_v, rf_v = f["sesgo_rel_medio_pct_base"], f["sesgo_rel_medio_pct_rf"]
    ax.plot([base_v, rf_v], [pos, pos], color=GRIS_GRILLA, linewidth=2.5, zorder=1)
    ax.scatter(base_v, pos, s=55, color=GRIS_BASE, zorder=2)
    ax.scatter(rf_v, pos, s=55, color=AZUL, zorder=3)
    nombre = NOMBRE_LOCALIDAD.get(f["localidad"], f["localidad"].title())
    ax.text(-0.02, pos, f"{nombre} (n={int(f['n_prueba']):,})", transform=ax.get_yaxis_transform(),
            ha="right", va="center", fontsize=10.5)
    # columna de valores a la derecha del panel
    ax.text(1.04, pos, con_signo(rf_v), transform=ax.get_yaxis_transform(), ha="center",
            va="center", fontsize=10, color=AZUL, fontweight="bold")
    ax.text(1.12, pos, con_signo(base_v), transform=ax.get_yaxis_transform(), ha="center",
            va="center", fontsize=10, color=GRIS_SECUNDARIO)
ax.text(1.04, -1.1, "RF", transform=ax.get_yaxis_transform(), ha="center", va="center",
        fontsize=10, color=AZUL, fontweight="bold")
ax.text(1.12, -1.1, "Base", transform=ax.get_yaxis_transform(), ha="center", va="center",
        fontsize=10, color=GRIS_SECUNDARIO, fontweight="bold")
ax.axvline(0, color=GRIS_SECUNDARIO, linewidth=1, zorder=0)
ax.scatter([], [], s=55, color=GRIS_BASE, label="Línea base")
ax.scatter([], [], s=55, color=AZUL, label="Random Forest")
ax.set_yticks([])
ax.set_ylim(len(loc) - 0.5, -1.6)
ax.set_xlim(-30, 25)
ax.set_xlabel("Error relativo medio con signo (%): negativo subvalora, positivo sobrevalora")
estilo_ejes(ax, "x")
ax.legend(loc="upper left", bbox_to_anchor=(-0.02, 1.1), ncol=2, fontsize=11)
nota(fig, f"Objetivo en {ESCALA_INFORME}, muestra de prueba. Se omiten {n_omitidas} localidades con menos "
          f"de {UMBRAL_GRUPO} viviendas.")
guardar(fig, "14_sesgo_localidad.png")
