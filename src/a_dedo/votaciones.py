"""¿Los legisladores de cada provincia votaron en sintonía con el gobierno?

Entrada: CSV en data/raw/votaciones/ con una fila por legislador y votación,
exportados de las actas oficiales (votaciones.hcdn.gob.ar y senado.gob.ar),
con estas columnas:

    votacion_id, legislador, bloque, provincia, voto

donde voto es AFIRMATIVO, NEGATIVO, ABSTENCION o AUSENTE.
"""

import pandas as pd
import yaml

from .config import RAW, REFERENCE
from .limpieza import mapear_provincia, provincias

VOTOS_VALIDOS = {"AFIRMATIVO", "NEGATIVO", "ABSTENCION", "AUSENTE"}
CARPETA = RAW / "votaciones"
# Conteos por provincia de las actas "H" de Diputados (2024-2025), versionados
# porque votaciones.hcdn.gob.ar bloquea las descargas automatizadas.
DIPUTADOS_HCDN = REFERENCE / "votaciones_diputados_hcdn.csv"


def _diputados_hcdn(ruta=DIPUTADOS_HCDN) -> pd.DataFrame:
    """Expande los conteos a una fila por legislador (sin nombre)."""
    if not ruta.exists():
        return pd.DataFrame(columns=["votacion_id", "legislador", "bloque", "provincia", "voto"])
    c = pd.read_csv(ruta, dtype={"votacion_id": str})
    filas = c.loc[c.index.repeat(c["legisladores"]), ["votacion_id", "provincia", "voto"]]
    return filas.assign(legislador=None, bloque=None).reset_index(drop=True)


def cargar_clave(ruta=REFERENCE / "votaciones_clave.yaml") -> list[dict]:
    with open(ruta, encoding="utf-8") as f:
        return [v for v in yaml.safe_load(f) if v.get("id") is not None]


def leer_votos(carpeta=CARPETA) -> pd.DataFrame:
    archivos = sorted(carpeta.glob("*.csv"))
    partes = [pd.read_csv(a, dtype={"votacion_id": str}) for a in archivos]
    hcdn = _diputados_hcdn()
    if partes:
        hcdn = hcdn[~hcdn["votacion_id"].isin(set(pd.concat(partes)["votacion_id"]))]
    partes.append(hcdn)
    df = pd.concat(partes, ignore_index=True)
    if df.empty:
        return pd.DataFrame(columns=["votacion_id", "legislador", "bloque", "provincia", "voto"])
    df["voto"] = (
        df["voto"].str.upper().str.strip().str.normalize("NFKD").str.encode("ascii", "ignore").str.decode("ascii")
    )
    invalidos = set(df["voto"]) - VOTOS_VALIDOS
    if invalidos:
        raise ValueError(f"Votos no reconocidos: {invalidos}")
    tabla = provincias()
    original = df["provincia"]
    df["provincia"] = [mapear_provincia(p, None, tabla) for p in original]
    sin_mapear = set(original[df["provincia"].isna()])
    if sin_mapear:
        raise ValueError(f"Provincias no reconocidas en las votaciones: {sin_mapear}")
    return df


def en_sintonia(voto: str, posicion: str, ausencia_favorece: bool) -> bool | None:
    """True/False si el voto acompañó o no al gobierno; None si no cuenta."""
    if voto in ("ABSTENCION", "AUSENTE"):
        return True if ausencia_favorece else None
    return voto == posicion.upper()


def por_provincia(votos: pd.DataFrame, clave: list[dict]) -> pd.DataFrame:
    """Una fila por provincia y votación clave, con el desglose de votos y el %
    de legisladores de esa provincia que acompañaron al gobierno."""
    filas = []
    for v in clave:
        sub = votos[votos["votacion_id"] == str(v["id"])]
        if sub.empty:
            continue
        favorece = bool(v.get("ausencia_favorece_gobierno", False))
        for prov, g in sub.groupby("provincia"):
            sintonia = [en_sintonia(x, v["posicion_gobierno"], favorece) for x in g["voto"]]
            contados = [s for s in sintonia if s is not None]
            conteo = g["voto"].value_counts()
            filas.append(
                {
                    "presidencia": v["presidencia"],
                    "votacion_id": str(v["id"]),
                    "titulo": v["titulo"],
                    "fecha": str(v["fecha"]),
                    "camara": v["camara"],
                    "posicion_gobierno": v["posicion_gobierno"],
                    "provincia": prov,
                    **{k.lower(): int(conteo.get(k, 0)) for k in sorted(VOTOS_VALIDOS)},
                    "legisladores": len(g),
                    "en_sintonia": sum(contados),
                    "pct_sintonia": sum(contados) / len(contados) if contados else None,
                }
            )
    return pd.DataFrame(filas)
