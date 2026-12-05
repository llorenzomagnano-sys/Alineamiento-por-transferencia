"""Descarga de votaciones nominales del Congreso.

- Senado: actas en senado.gob.ar (todos los años). id = "S<número de acta>".
- Diputados: portal de datos abiertos datos.hcdn.gob.ar, que solo cubre hasta
  2018 (período 136). id = "D<acta_id>".
- Diputados desde 2019: actas de votaciones.hcdn.gob.ar, que bloquea las
  descargas automatizadas. Se toman del espejo diputados.argentinadatos.com y se
  guardan como conteos por provincia en data/reference/votaciones_diputados_hcdn.csv
  (ver actualizar_diputados_hcdn). id = "H<id del acta>".

Deja un CSV por votación en data/raw/votaciones/, con el formato que espera
votaciones.leer_votos().
"""

import html
import io
import re

import pandas as pd
import requests

from .votaciones import CARPETA, DIPUTADOS_HCDN, cargar_clave

SENADO = "https://www.senado.gob.ar/votaciones"
HCDN_DETALLE = (
    "https://datos.hcdn.gob.ar/dataset/2e08ab84-09f4-4aac-86b3-9573ca9810db/resource/"
    "262cc543-3186-401b-b35e-dcdb2635976d/download/detalle-actas-datos-generales-2.4.csv"
)


def _texto(fragmento: str) -> str:
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", fragmento))).strip()


def senado_actas(anio: int) -> pd.DataFrame:
    """Listado de actas de un año, para buscar el id de una votación."""
    pagina = requests.post(f"{SENADO}/actas", data={"busqueda_actas[anio]": str(anio)}, timeout=120).text
    filas = []
    for fila in re.findall(r"<tr[^>]*>(.*?)</tr>", pagina, flags=re.DOTALL):
        ids = re.findall(r"detalleActa/(\d+)", fila)
        celdas = [_texto(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", fila, flags=re.DOTALL)]
        if ids and len(celdas) >= 7:
            filas.append({
                "id": f"S{ids[0]}",
                "fecha": celdas[0].split()[-1],
                "titulo": re.sub(r" Ver Expedientes.*", "", celdas[2]),
                "tipo": celdas[3],
                "resultado": celdas[4].split()[-1],
                "mayoria": celdas[6],
            })
    return pd.DataFrame(filas)


def senado_acta(numero: str) -> pd.DataFrame:
    pagina = requests.get(f"{SENADO}/detalleActa/{numero}", timeout=120).text
    filas = []
    for fila in re.findall(r"<tr[^>]*>(.*?)</tr>", pagina, flags=re.DOTALL):
        celdas = [_texto(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", fila, flags=re.DOTALL)]
        if len(celdas) >= 5 and celdas[1]:
            filas.append(dict(zip(["legislador", "bloque", "provincia", "voto"], celdas[1:5])))
    if not filas:
        raise ValueError(f"El acta {numero} del Senado no tiene detalle nominal")
    return pd.DataFrame(filas)


def diputados_actas(ids: list[str]) -> dict[str, pd.DataFrame]:
    if not ids:
        return {}
    resp = requests.get(HCDN_DETALLE, timeout=600)
    resp.raise_for_status()
    det = pd.read_csv(io.StringIO(resp.content.decode("utf-8-sig")))
    salida = {}
    for vid in ids:
        sub = det[det["acta_id"] == int(vid[1:])]
        if sub.empty:
            raise ValueError(f"El acta {vid} no está en el portal de datos de Diputados")
        salida[vid] = sub.rename(columns={"diputado_nombre": "legislador", "distrito_nombre": "provincia"})[
            ["legislador", "bloque", "provincia", "voto"]
        ]
    return salida


ESPEJO_HCDN = "https://diputados.argentinadatos.com/actas/{}/_payload.json"


def _desaplanar(datos: list):
    """Reconstruye el payload de Nuxt (formato devalue: referencias por índice)."""
    envoltorios = {"ShallowReactive", "Reactive", "Ref", "ShallowRef"}

    def valor(i):
        if not isinstance(i, int) or i < 0:
            return None
        v = datos[i]
        if isinstance(v, list):
            if v and isinstance(v[0], str) and v[0] in envoltorios | {"Date"}:
                return v[1] if v[0] == "Date" else valor(v[1])
            return [valor(x) for x in v]
        if isinstance(v, dict):
            return {k: valor(x) for k, x in v.items()}
        return v

    return valor(0)


def diputados_hcdn_espejo(acta: str) -> pd.DataFrame:
    """Votos nominales de un acta de votaciones.hcdn.gob.ar, desde el espejo."""
    datos = _desaplanar(requests.get(ESPEJO_HCDN.format(acta), timeout=120).json())
    votos = datos["data"][f"acta-{acta}"]["votos"]
    return pd.DataFrame([
        {"legislador": v["diputado"], "bloque": (v.get("diputadoObj") or {}).get("bloque"),
         "provincia": (v.get("diputadoObj") or {}).get("provincia"), "voto": v["tipoVoto"].upper()}
        for v in votos
    ])


def actualizar_diputados_hcdn(destino=DIPUTADOS_HCDN) -> None:
    """Rehace los conteos por provincia de las actas "H" de votaciones_clave.yaml."""
    partes = []
    for v in cargar_clave():
        vid = str(v["id"])
        if vid.startswith("H"):
            df = diputados_hcdn_espejo(vid[1:]).dropna(subset=["provincia"])
            partes.append(df.groupby(["provincia", "voto"]).size().rename("legisladores")
                          .reset_index().assign(votacion_id=vid))
    pd.concat(partes)[["votacion_id", "provincia", "voto", "legisladores"]].to_csv(destino, index=False)


def descargar(carpeta=CARPETA) -> None:
    carpeta.mkdir(parents=True, exist_ok=True)
    ids = [str(v["id"]) for v in cargar_clave()]
    actas = {i: senado_acta(i[1:]) for i in ids if i.startswith("S")}
    actas |= diputados_actas([i for i in ids if i.startswith("D")])
    for vid, df in actas.items():
        df.insert(0, "votacion_id", vid)
        df.to_csv(carpeta / f"{vid}.csv", index=False)
        print(f"{vid}: {len(df)} legisladores")
