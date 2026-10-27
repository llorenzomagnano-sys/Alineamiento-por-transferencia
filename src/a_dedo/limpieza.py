"""De los CSV crudos de Presupuesto Abierto a un panel provincia-año."""

import re
import unicodedata

import pandas as pd
import yaml

from .config import PARTIDAS_PROVINCIALES, RAW, REFERENCE


def normalizar(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return " ".join(sin_tildes.lower().replace("-", " ").split())


# Variantes con las que aparecen las provincias en la ubicación geográfica.
ALIAS = {
    "caba": "Ciudad Autónoma de Buenos Aires",
    "c.a.b.a.": "Ciudad Autónoma de Buenos Aires",
    "ciudad de buenos aires": "Ciudad Autónoma de Buenos Aires",
    "ciudad autonoma de buenos aires": "Ciudad Autónoma de Buenos Aires",
    "capital federal": "Ciudad Autónoma de Buenos Aires",
    "tierra del fuego, antartida e islas del atlantico sur": "Tierra del Fuego",
    "tierra del fuego antartida e islas del atlantico sur": "Tierra del Fuego",
}


def provincias() -> pd.DataFrame:
    return pd.read_csv(REFERENCE / "provincias.csv")


def mapear_provincia(desc: str, codigo, tabla: pd.DataFrame) -> str | None:
    """Devuelve el nombre canónico o None si no es una provincia
    (Nacional, Interprovincial, No clasificado, etc.)."""
    por_nombre = {normalizar(p): p for p in tabla["provincia"]}
    clave = normalizar(desc)
    if clave in ALIAS:
        return ALIAS[clave]
    if clave in por_nombre:
        return por_nombre[clave]
    por_codigo = dict(zip(tabla["codigo_indec"], tabla["provincia"]))
    try:
        return por_codigo.get(int(codigo))
    except (TypeError, ValueError):
        return None


def cargar_no_discrecionales(ruta=REFERENCE / "programas_no_discrecionales.yaml") -> list[dict]:
    with open(ruta, encoding="utf-8") as f:
        return yaml.safe_load(f)


def marcar_obligatorias(df: pd.DataFrame, reglas: list[dict]) -> pd.Series:
    """True en las filas de programas que el gobierno está obligado a pagar."""
    marca = pd.Series(False, index=df.index)
    for r in reglas:
        cond = df["programa_desc"].str.contains(r["programa"], flags=re.IGNORECASE, regex=True, na=False)
        if "jurisdiccion" in r:
            cond &= df["jurisdiccion_desc"].str.contains(r["jurisdiccion"], flags=re.IGNORECASE, regex=True, na=False)
        marca |= cond
    return marca


def leer_crudos(carpeta=RAW) -> pd.DataFrame:
    archivos = sorted(carpeta.glob("credito_inciso5_*.csv"))
    if not archivos:
        raise SystemExit(f"No hay datos crudos en {carpeta}. Corré primero: a-dedo descargar")
    return pd.concat([pd.read_csv(a) for a in archivos], ignore_index=True)


def armar_panel(crudo: pd.DataFrame) -> pd.DataFrame:
    """Suma el devengado de las partidas 5.7 y 5.8 por provincia y año.

    Devuelve una fila por provincia-año, con ceros donde no hubo transferencias.
    """
    tabla = provincias()
    df = crudo[crudo["principal_id"].astype(int).isin(PARTIDAS_PROVINCIALES)].copy()
    df["provincia"] = [
        mapear_provincia(d, c, tabla)
        for d, c in zip(df["ubicacion_geografica_desc"], df["ubicacion_geografica_id"])
    ]
    no_asignado = df.loc[df["provincia"].isna(), "credito_devengado"].sum()
    total = df["credito_devengado"].sum()
    if total:
        print(f"Devengado sin provincia asignable (nacional/interprovincial): {no_asignado / total:.1%}")
    df = df.dropna(subset=["provincia"])
    df["tipo"] = df["principal_id"].astype(int).map(PARTIDAS_PROVINCIALES)
    df["obligatoria"] = marcar_obligatorias(df, cargar_no_discrecionales())
    if total:
        print(f"Transferencias obligatorias (ley, fallo o fórmula) excluidas: "
              f"{df.loc[df['obligatoria'], 'credito_devengado'].sum() / total:.1%}")
    totales = df.groupby(["ejercicio_presupuestario", "provincia"])["credito_devengado"].sum()
    df = df[~df["obligatoria"]]

    panel = (
        df.pivot_table(
            index=["ejercicio_presupuestario", "provincia"],
            columns="tipo",
            values="credito_devengado",
            aggfunc="sum",
            fill_value=0.0,
        )
        .reset_index()
        .rename(columns={"ejercicio_presupuestario": "anio"})
    )
    panel.columns.name = None
    for tipo in PARTIDAS_PROVINCIALES.values():
        if tipo not in panel:
            panel[tipo] = 0.0

    # Completar provincias sin ninguna transferencia en un año con cero.
    completo = pd.MultiIndex.from_product(
        [sorted(panel["anio"].unique()), tabla["provincia"]], names=["anio", "provincia"]
    )
    panel = panel.set_index(["anio", "provincia"]).reindex(completo, fill_value=0.0).reset_index()

    # `transferencias` = solo las discrecionales; `transferencias_total` incluye las obligatorias.
    panel["transferencias"] = panel["corrientes"] + panel["capital"]
    panel["transferencias_total"] = (
        totales.rename_axis(["anio", "provincia"]).reindex(pd.MultiIndex.from_frame(panel[["anio", "provincia"]]))
        .fillna(0.0).to_numpy()
    )
    panel = panel.merge(tabla[["provincia", "poblacion_censo_2022"]], on="provincia")
    panel["participacion"] = panel["transferencias"] / panel.groupby("anio")["transferencias"].transform("sum")
    panel["participacion_poblacion"] = panel["poblacion_censo_2022"] / tabla["poblacion_censo_2022"].sum()
    # >1: la provincia recibe más de lo que le "tocaría" por población.
    panel["indice_sobrerrepresentacion"] = panel["participacion"] / panel["participacion_poblacion"]
    return panel
