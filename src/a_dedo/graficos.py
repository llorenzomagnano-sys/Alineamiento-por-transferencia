"""Gráficos listos para X (1600x900, legibles en el celular)."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from .config import GRAFICOS, REPO_URL

COLOR_ALINEADO = "#2a6fdb"
COLOR_NO_ALINEADO = "#b0b7c3"

plt.rcParams.update(
    {
        "figure.figsize": (16, 9),
        "figure.dpi": 100,
        "font.size": 18,
        "axes.titlesize": 26,
        "axes.titleweight": "bold",
        "axes.spines.top": False,
        "axes.spines.right": False,
    }
)


def _firmar(fig, fuente="Fuente: Presupuesto Abierto (devengado, inciso 5.7 y 5.8, sin transferencias obligatorias)"):
    fig.text(0.01, 0.01, f"{fuente} · Código y datos: {REPO_URL}", fontsize=12, color="#666")


def _guardar(fig, nombre: str, destino=GRAFICOS):
    destino.mkdir(parents=True, exist_ok=True)
    ruta = destino / f"{nombre}.png"
    fig.savefig(ruta, bbox_inches="tight")
    plt.close(fig)
    return ruta


def torta_vs_poblacion(resumen: pd.DataFrame, destino=GRAFICOS):
    """Por presidencia: % de transferencias que fue a provincias alineadas vs.
    % de la población que vive en ellas."""
    fig, ax = plt.subplots()
    x = range(len(resumen))
    ancho = 0.38
    ax.bar([i - ancho / 2 for i in x], resumen["participacion_poblacion_alineados"] * 100,
           ancho, color=COLOR_NO_ALINEADO, label="% de la población en provincias alineadas")
    ax.bar([i + ancho / 2 for i in x], resumen["participacion_transferencias_alineados"] * 100,
           ancho, color=COLOR_ALINEADO, label="% de las transferencias que recibieron")
    for i, fila in resumen.reset_index(drop=True).iterrows():
        ax.annotate(f"{fila['participacion_transferencias_alineados']:.0%}",
                    (i + ancho / 2, fila["participacion_transferencias_alineados"] * 100),
                    ha="center", va="bottom", fontsize=18, fontweight="bold")
    ax.set_xticks(list(x), [f"{p}\n{a}" for p, a in zip(resumen["presidente"], resumen["anios"])])
    ax.set_ylabel("%")
    ax.set_title("¿Cuánto se llevan las provincias amigas del presidente?")
    ax.legend(frameon=False, loc="upper left")
    _firmar(fig)
    return _guardar(fig, "torta_vs_poblacion", destino)


def ranking_presidencia(df: pd.DataFrame, presidencia: str, destino=GRAFICOS):
    """Pesos per cápita recibidos en una presidencia, coloreado por alineamiento."""
    g = df[df["presidencia"] == presidencia]
    agg = (
        g.groupby("provincia")
        .agg(transferencias=("transferencias", "sum"), poblacion=("poblacion_censo_2022", "first"),
             alineado=("alineado", "mean"))
        .assign(indice=lambda d: (d["transferencias"] / d["poblacion"])
                / (d["transferencias"].sum() / d["poblacion"].sum()))
        .sort_values("indice")
    )
    fig, ax = plt.subplots(figsize=(16, 12))
    colores = [COLOR_ALINEADO if a >= 0.5 else COLOR_NO_ALINEADO for a in agg["alineado"]]
    ax.barh(agg.index, agg["indice"], color=colores)
    ax.axvline(1, color="#333", lw=1.5, ls="--")
    ax.text(1.02, -0.9, "promedio nacional", fontsize=14, color="#333")
    presidente = g["presidente"].iloc[0]
    ax.set_title(f"Transferencias discrecionales por habitante — {presidente}\n"
                 f"(1 = promedio del país; azul = gobernador alineado)")
    ax.set_xlabel("Veces el promedio nacional por habitante")
    _firmar(fig)
    return _guardar(fig, f"ranking_{presidencia}", destino)


def evolucion_cordoba(df: pd.DataFrame, destino=GRAFICOS):
    g = df[df["provincia"] == "Córdoba"].sort_values("anio")
    fig, ax = plt.subplots()
    ax.plot(g["anio"], g["indice_sobrerrepresentacion"], marker="o", lw=3, color=COLOR_ALINEADO)
    ax.axhline(1, color="#333", lw=1.5, ls="--")
    for corte in (2019.5, 2023.5):
        ax.axvline(corte, color="#ccc", lw=1)
    ax.set_title("Córdoba: lo que recibe vs. lo que le tocaría por población")
    ax.set_ylabel("Índice (1 = proporcional a su población)")
    _firmar(fig)
    return _guardar(fig, "evolucion_cordoba", destino)


def todos(df: pd.DataFrame, resumen: pd.DataFrame, destino=GRAFICOS) -> list:
    rutas = [torta_vs_poblacion(resumen, destino), evolucion_cordoba(df, destino)]
    rutas += [ranking_presidencia(df, p, destino) for p in df["presidencia"].unique()]
    return rutas
