"""Cruza transferencias con alineamiento y estima el "premio por lealtad"."""

import json

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from .config import PROCESSED


def unir(panel: pd.DataFrame, alineamiento: pd.DataFrame) -> pd.DataFrame:
    df = panel.merge(alineamiento, on=["provincia", "anio"], how="left", validate="one_to_one")
    faltantes = df[df["presidencia"].isna()][["provincia", "anio"]]
    if not faltantes.empty:
        raise ValueError(f"Provincia-año sin gobernador cargado:\n{faltantes}")
    df["per_capita"] = df["transferencias"] / df["poblacion_censo_2022"]
    return df


def resumen_por_presidencia(df: pd.DataFrame) -> pd.DataFrame:
    """Qué parte de la torta se llevaron los alineados vs. qué parte de la
    población representan."""
    filas = []
    for (clave, presidente), g in df.groupby(["presidencia", "presidente"], sort=False):
        alin = g[g["alineado"]]
        # Promedios de las participaciones anuales, contando con 0 los años
        # sin ninguna provincia alineada, para que ambas sean comparables.
        anual = g.assign(
            t_alin=g["participacion"] * g["alineado"],
            p_alin=g["participacion_poblacion"] * g["alineado"],
        ).groupby("anio")[["t_alin", "p_alin", "alineado"]].sum()
        filas.append(
            {
                "presidencia": clave,
                "presidente": presidente,
                "anios": f"{g['anio'].min()}-{g['anio'].max()}",
                "provincias_alineadas_promedio": round(anual["alineado"].mean(), 1),
                "provincias_alineadas_alguna_vez": alin["provincia"].nunique(),
                "participacion_transferencias_alineados": anual["t_alin"].mean(),
                "participacion_poblacion_alineados": anual["p_alin"].mean(),
                "per_capita_alineados": alin["transferencias"].sum() / alin["poblacion_censo_2022"].sum()
                if not alin.empty
                else np.nan,
                "per_capita_no_alineados": g.loc[~g["alineado"], "transferencias"].sum()
                / g.loc[~g["alineado"], "poblacion_censo_2022"].sum(),
            }
        )
    out = pd.DataFrame(filas)
    out["ratio_per_capita"] = out["per_capita_alineados"] / out["per_capita_no_alineados"]
    return out


def _estimar(df: pd.DataFrame, formula: str, variable: str, monto: str = "transferencias") -> dict:
    datos = df.assign(per_capita=df[monto] / df["poblacion_censo_2022"])
    datos = datos[datos["per_capita"] > 0].copy()
    datos["log_pc"] = np.log(datos["per_capita"])
    datos["alineado"] = datos["alineado"].astype(int)
    datos["oficialista"] = datos["oficialista"].astype(int)
    datos["anio_electoral"] = datos["anio_electoral"].astype(int)
    modelo = smf.ols(formula, data=datos).fit(
        cov_type="cluster", cov_kwds={"groups": datos["provincia"].astype("category").cat.codes}
    )
    coef = modelo.params[variable]
    lo, hi = modelo.conf_int().loc[variable]
    return {
        "formula": formula,
        "variable": variable,
        "coef": coef,
        "premio_pct": float(np.exp(coef) - 1),
        "ic95_pct": [float(np.exp(lo) - 1), float(np.exp(hi) - 1)],
        "p_valor": float(modelo.pvalues[variable]),
        "n": int(modelo.nobs),
        "provincias": int(datos["provincia"].nunique()),
    }


PROVINCIAS_DISCREPANCIA_DNAP = [
    "Catamarca",
    "Córdoba",
    "Jujuy",
    "Mendoza",
    "Misiones",
    "Neuquén",
    "San Juan",
    "San Luis",
    "Santa Cruz",
    "Santa Fe",
    "Santiago del Estero",
    "Tierra del Fuego",
]


def modelos(df: pd.DataFrame) -> dict:
    """Efectos fijos de provincia y año: compara a cada provincia consigo misma
    cuando está alineada vs. cuando no lo está, descontando lo que le pasa a
    todas en un año dado (inflación, ajuste, pandemia)."""
    base = "log_pc ~ {x} + C(provincia) + C(anio)"
    res = {
        "principal": _estimar(df, base.format(x="alineado"), "alineado"),
        "solo_oficialistas": _estimar(df, base.format(x="oficialista"), "oficialista"),
        "sin_amba": _estimar(
            df[~df["provincia"].isin(["Buenos Aires", "Ciudad Autónoma de Buenos Aires"])],
            base.format(x="alineado"),
            "alineado",
        ),
        # Provincias donde, en 2024, lo medido acá y lo que registra la propia
        # provincia (serie AIF de la DNAP) difieren en más del doble (ver
        # METODOLOGIA.md, "Contraste con lo que registran las provincias").
        "sin_discrepancia_dnap": _estimar(
            df[~df["provincia"].isin(PROVINCIAS_DISCREPANCIA_DNAP)], base.format(x="alineado"), "alineado"
        ),
        "hasta_2023": _estimar(df[df["anio"] <= 2023], base.format(x="alineado"), "alineado"),
        "incluyendo_obligatorias": _estimar(df, base.format(x="alineado"), "alineado", "transferencias_total"),
        "efecto_anio_electoral": _estimar(
            df, base.format(x="alineado + alineado:anio_electoral"), "alineado:anio_electoral"
        ),
    }
    # Por presidencia: sin efecto fijo de provincia (casi nadie cambia de
    # alineamiento dentro de un mandato), así que es una comparación
    # descriptiva entre provincias, no causal.
    for clave, g in df.groupby("presidencia", sort=False):
        if g["alineado"].nunique() < 2:
            continue
        res[f"descriptivo_{clave}"] = _estimar(g, "log_pc ~ alineado + C(anio)", "alineado")
    return res


def correr(df: pd.DataFrame, destino=PROCESSED) -> dict:
    destino.mkdir(parents=True, exist_ok=True)
    df.to_csv(destino / "panel_provincia_anio.csv", index=False)
    resumen = resumen_por_presidencia(df)
    resumen.to_csv(destino / "resumen_por_presidencia.csv", index=False)
    resultados = {
        "anios": [int(df["anio"].min()), int(df["anio"].max())],
        "resumen": resumen.to_dict("records"),
        "modelos": modelos(df),
    }
    with open(destino / "resultados.json", "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2, default=float)
    return resultados
