"""Rutas y constantes del proyecto."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
DATA = RAIZ / "data"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"
REFERENCE = DATA / "reference"
OUTPUT = RAIZ / "output"
GRAFICOS = OUTPUT / "graficos"

ANIO_INICIO = 2016
ANIO_FIN = 2025

# Clasificador presupuestario por objeto del gasto (Manual de Clasificaciones
# Presupuestarias, Secretaría de Hacienda):
#   inciso 5 = Transferencias
#   partida principal 7 = a instituciones provinciales y municipales, gastos corrientes
#   partida principal 8 = a instituciones provinciales y municipales, gastos de capital
# La coparticipación federal NO pasa por acá: se distribuye automáticamente por
# ley. Lo que queda en 5.7 y 5.8 es, en su gran mayoría, plata que el gobierno
# nacional decide a quién darle.
INCISO_TRANSFERENCIAS = 5
PARTIDAS_PROVINCIALES = {7: "corrientes", 8: "capital"}

REPO_URL = "github.com/llorenzomagnano-sys/alineamiento-por-transferencia"
