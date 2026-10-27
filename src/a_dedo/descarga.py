"""Descarga del crédito presupuestario desde la API de Presupuesto Abierto.

La API requiere un token gratuito: https://www.presupuestoabierto.gob.ar/api/
Se lee de la variable de entorno PRESUPUESTO_ABIERTO_TOKEN.
"""

import io
import os

import pandas as pd
import requests

from .config import ANIO_FIN, ANIO_INICIO, INCISO_TRANSFERENCIAS, RAW

API_URL = "https://www.presupuestoabierto.gob.ar/api/v1/credito"

COLUMNAS = [
    "ejercicio_presupuestario",
    "jurisdiccion_desc",
    "programa_desc",
    "inciso_id",
    "principal_id",
    "principal_desc",
    "ubicacion_geografica_id",
    "ubicacion_geografica_desc",
    "credito_vigente",
    "credito_devengado",
]
# Los montos de la API están expresados en millones de pesos corrientes.


def _token() -> str:
    token = os.environ.get("PRESUPUESTO_ABIERTO_TOKEN")
    if not token:
        raise SystemExit(
            "Falta PRESUPUESTO_ABIERTO_TOKEN. Pedilo gratis en "
            "https://www.presupuestoabierto.gob.ar/api/ y exportalo como variable de entorno."
        )
    return token


def descargar_anio(anio: int, token: str, timeout: int = 300) -> pd.DataFrame:
    cuerpo = {
        "title": f"Transferencias inciso 5 - {anio}",
        "ejercicios": [anio],
        "columns": COLUMNAS,
        "filters": [
            {"column": "inciso_id", "operator": "equal", "value": str(INCISO_TRANSFERENCIAS)}
        ],
    }
    resp = requests.post(
        API_URL,
        json=cuerpo,
        headers={"Authorization": token, "Content-Type": "application/json"},
        timeout=timeout,
    )
    resp.raise_for_status()
    # La API puede responder JSON o CSV según la versión: soportamos ambos.
    if "json" in resp.headers.get("Content-Type", ""):
        return pd.DataFrame(resp.json())
    # El CSV viene con BOM; utf-8-sig lo descarta.
    return pd.read_csv(io.StringIO(resp.content.decode("utf-8-sig")))


def descargar(anios: range = range(ANIO_INICIO, ANIO_FIN + 1)) -> None:
    token = _token()
    RAW.mkdir(parents=True, exist_ok=True)
    for anio in anios:
        df = descargar_anio(anio, token)
        destino = RAW / f"credito_inciso5_{anio}.csv"
        df.to_csv(destino, index=False)
        print(f"{anio}: {len(df):>6} filas -> {destino.name}")
