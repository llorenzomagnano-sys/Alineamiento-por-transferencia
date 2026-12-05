"""Exporta docs/datos/mapa.json, que alimenta el mapa interactivo (GitHub Pages)."""

import json
from datetime import UTC, datetime

import pandas as pd

from .config import RAIZ

DESTINO = RAIZ / "docs" / "datos" / "mapa.json"


def _redondear(x, n=3):
    return None if x is None or pd.isna(x) else round(float(x), n)


def _resumen(resumen: pd.DataFrame | None, clave: str) -> dict | None:
    """Plata por habitante de las provincias aliadas dividida por la de las demás."""
    if resumen is None or resumen.empty:
        return None
    fila = resumen[resumen["presidencia"] == clave]
    if fila.empty:
        return None
    r = fila.iloc[0]
    return {"ratio_per_capita": _redondear(r["ratio_per_capita"]),
            "provincias_alineadas": int(r["provincias_alineadas_alguna_vez"])}


def exportar(df: pd.DataFrame, votos_prov: pd.DataFrame, modelos: dict | None = None,
             destino=DESTINO, resumen: pd.DataFrame | None = None) -> dict:
    presidencias = []
    for clave, g in df.groupby("presidencia", sort=False):
        pc_nacional = g["transferencias"].sum() / g.groupby("anio")["poblacion_censo_2022"].sum().sum()
        v = votos_prov[votos_prov["presidencia"] == clave] if not votos_prov.empty else None
        provs = {}
        for prov, gp in g.groupby("provincia"):
            gobernadores = gp.drop_duplicates("gobernador")
            pc = gp["transferencias"].sum() / gp["poblacion_censo_2022"].sum()
            vp = v[v["provincia"] == prov] if v is not None else pd.DataFrame()
            provs[prov] = {
                "gobernadores": [
                    {"nombre": r.gobernador, "partido": r.partido,
                     "alineado": bool(gp.loc[gp["gobernador"] == r.gobernador, "alineado"].any())}
                    for r in gobernadores.itertuples()
                ],
                "anios_alineado": int(gp["alineado"].sum()),
                "anios": len(gp),
                "indice": _redondear(pc / pc_nacional),
                "participacion": _redondear(gp["participacion"].mean(), 4),
                "participacion_poblacion": _redondear(gp["participacion_poblacion"].iloc[0], 4),
                "votos": {
                    "pct_sintonia": _redondear(vp["pct_sintonia"].mean()) if not vp.empty else None,
                    "detalle": [
                        {k: (_redondear(r[k]) if k == "pct_sintonia" else r[k])
                         for k in ["titulo", "fecha", "camara", "posicion_gobierno", "afirmativo",
                                   "negativo", "abstencion", "ausente", "pct_sintonia"]}
                        for _, r in vp.sort_values("fecha").iterrows()
                    ] if not vp.empty else [],
                },
            }
        presidencias.append({
            "clave": clave,
            "presidente": g["presidente"].iloc[0],
            "anios": f"{g['anio'].min()}-{g['anio'].max()}",
            "provincias": provs,
            "modelo": (modelos or {}).get(f"descriptivo_{clave}"),
            "resumen": _resumen(resumen, clave),
        })
    salida = {
        "generado": datetime.now(UTC).date().isoformat(),
        "modelo_principal": (modelos or {}).get("principal"),
        "presidencias": presidencias,
    }
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(salida, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    return salida
