"""Construye, para cada provincia y año, si el gobernador estaba alineado con
el presidente, a partir de gobernadores.csv (hechos) y presidencias.yaml
(definición)."""

import pandas as pd
import yaml

from .config import REFERENCE


def cargar_gobernadores(ruta=REFERENCE / "gobernadores.csv") -> pd.DataFrame:
    return pd.read_csv(ruta)


def cargar_presidencias(ruta=REFERENCE / "presidencias.yaml") -> dict:
    with open(ruta, encoding="utf-8") as f:
        return yaml.safe_load(f)


def gobernadores_por_anio(gob: pd.DataFrame) -> pd.DataFrame:
    filas = [
        {**fila, "anio": anio}
        for fila in gob.to_dict("records")
        for anio in range(fila["anio_desde"], fila["anio_hasta"] + 1)
    ]
    df = pd.DataFrame(filas).drop(columns=["anio_desde", "anio_hasta"])
    duplicados = df[df.duplicated(["provincia", "anio"], keep=False)]
    if not duplicados.empty:
        raise ValueError(f"Gobernadores superpuestos:\n{duplicados}")
    return df


def presidencia_de(anio: int, pres: dict) -> tuple[str, dict]:
    for clave, p in pres.items():
        if isinstance(p, dict) and p["anio_desde"] <= anio <= p["anio_hasta"]:
            return clave, p
    raise ValueError(f"Ningún presidente definido para {anio}")


def construir(gob: pd.DataFrame, pres: dict) -> pd.DataFrame:
    df = gobernadores_por_anio(gob)
    electorales = set(pres.get("anios_electorales", []))

    def clasificar(fila):
        clave, p = presidencia_de(fila["anio"], pres)
        oficialista = fila["coalicion"] in p.get("oficialista", [])
        aliado = any(
            a["provincia"] == fila["provincia"] and a["anio_desde"] <= fila["anio"] <= a["anio_hasta"]
            for a in p.get("aliados_extra", [])
        )
        return pd.Series(
            {
                "presidencia": clave,
                "presidente": p["presidente"],
                "oficialista": oficialista,
                "aliado": aliado and not oficialista,
                "alineado": oficialista or aliado,
            }
        )

    df = pd.concat([df, df.apply(clasificar, axis=1)], axis=1)
    df["anio_electoral"] = df["anio"].isin(electorales)
    return df
