"""Tests del pipeline con datos SINTÉTICOS (no son datos reales: sirven para
verificar que la lógica funciona, por ejemplo que un premio conocido se
recupera)."""

import numpy as np
import pandas as pd
import pytest

from a_dedo import alineamiento, analisis, graficos, hilo, limpieza


@pytest.fixture(scope="module")
def alin():
    return alineamiento.construir(alineamiento.cargar_gobernadores(), alineamiento.cargar_presidencias())


def crudo_sintetico(alin: pd.DataFrame, premio: float, seed: int = 0) -> pd.DataFrame:
    """Transferencias por habitante = base provincial * shock anual * (1+premio si alineado) * ruido."""
    rng = np.random.default_rng(seed)
    prov = limpieza.provincias()
    base = dict(zip(prov["provincia"], rng.lognormal(0, 0.4, len(prov))))
    shock = {a: rng.lognormal(0, 0.3) for a in range(2016, 2026)}
    filas = []
    for r in alin[alin["anio"].between(2016, 2025)].itertuples():
        codigo, pob = prov.loc[prov["provincia"] == r.provincia, ["codigo_indec", "poblacion_censo_2022"]].iloc[0]
        monto = pob * 1000 * base[r.provincia] * shock[r.anio] * (1 + premio * r.alineado) * rng.lognormal(0, 0.1)
        for principal, share in ((7, 0.6), (8, 0.4)):
            filas.append({"ejercicio_presupuestario": r.anio, "principal_id": principal,
                          "programa_desc": "Programa X", "jurisdiccion_desc": "Ministerio Y",
                          "ubicacion_geografica_id": codigo,
                          "ubicacion_geografica_desc": r.provincia.upper(),
                          "credito_devengado": monto * share})
    # Programa obligatorio (fallo judicial): fuera del indicador principal.
    filas.append({"ejercicio_presupuestario": 2016, "principal_id": 7, "ubicacion_geografica_id": 2,
                  "programa_desc": "Cumplimiento de Medida Cautelar CSJN 1864/2022",
                  "jurisdiccion_desc": "Obligaciones a Cargo del Tesoro",
                  "ubicacion_geografica_desc": "Ciudad Autónoma de Buenos Aires", "credito_devengado": 5e11})
    # Gasto sin provincia: debe descartarse.
    filas.append({"ejercicio_presupuestario": 2016, "principal_id": 7, "ubicacion_geografica_id": 97,
                  "ubicacion_geografica_desc": "Nacional", "credito_devengado": 1e9})
    # Otra partida del inciso 5: debe descartarse.
    filas.append({"ejercicio_presupuestario": 2016, "principal_id": 1, "ubicacion_geografica_id": 14,
                  "ubicacion_geografica_desc": "Córdoba", "credito_devengado": 1e12})
    return pd.DataFrame(filas)


def test_gobernadores_cubren_todo_el_panel(alin):
    panel = alin[alin["anio"].between(2016, 2025)]
    assert len(panel) == 24 * 10
    assert not panel.duplicated(["provincia", "anio"]).any()


def test_clasificacion_alineamiento(alin):
    fila = lambda p, a: alin[(alin["provincia"] == p) & (alin["anio"] == a)].iloc[0]
    assert fila("Buenos Aires", 2018)["alineado"]          # Vidal con Macri
    assert fila("Buenos Aires", 2021)["alineado"]          # Kicillof con Alberto
    assert not fila("Córdoba", 2021)["alineado"]           # Schiaretti fuera del FdT
    assert fila("Santiago del Estero", 2021)["aliado"]     # Zamora, aliado extra
    assert not fila("Mendoza", 2024)["alineado"]
    assert fila("Mendoza", 2025)["alineado"]               # alianza LLA 2025


def test_mapeo_provincias():
    tabla = limpieza.provincias()
    assert limpieza.mapear_provincia("CABA", None, tabla) == "Ciudad Autónoma de Buenos Aires"
    assert limpieza.mapear_provincia("Cordoba", None, tabla) == "Córdoba"
    assert limpieza.mapear_provincia("TIERRA DEL FUEGO, ANTÁRTIDA E ISLAS DEL ATLÁNTICO SUR", 94, tabla) == "Tierra del Fuego"
    assert limpieza.mapear_provincia("Nacional", 97, tabla) is None
    assert limpieza.mapear_provincia("algo raro", 14, tabla) == "Córdoba"


def test_panel_descarta_lo_que_no_es_provincial(alin):
    panel = limpieza.armar_panel(crudo_sintetico(alin, premio=0.0))
    assert len(panel) == 240
    assert panel.groupby("anio")["participacion"].sum().round(9).eq(1).all()
    cba_2016 = panel[(panel["provincia"] == "Córdoba") & (panel["anio"] == 2016)]["transferencias"].iloc[0]
    assert cba_2016 < 1e12  # la partida 5.1 no se coló
    caba = panel[(panel["provincia"] == "Ciudad Autónoma de Buenos Aires") & (panel["anio"] == 2016)].iloc[0]
    assert caba["transferencias_total"] - caba["transferencias"] == pytest.approx(5e11)


def test_marcar_obligatorias():
    df = pd.DataFrame({
        "programa_desc": ["Fondo Nacional de Incentivo Docente", "Transferencias Varias",
                          "Transferencias Varias", "Asistencia Financiera a Provincias y Municipios"],
        "jurisdiccion_desc": ["Ministerio de Educación", "Ministerio de Salud",
                              "Ministerio de Defensa", "Obligaciones a Cargo del Tesoro"],
    })
    marca = limpieza.marcar_obligatorias(df, limpieza.cargar_no_discrecionales())
    assert marca.tolist() == [True, True, False, False]


@pytest.mark.parametrize("premio", [0.0, 0.5])
def test_modelo_recupera_premio_conocido(alin, premio):
    df = analisis.unir(limpieza.armar_panel(crudo_sintetico(alin, premio)), alin)
    m = analisis.modelos(df)["principal"]
    assert m["ic95_pct"][0] < premio < m["ic95_pct"][1]


def test_salidas_completas(alin, tmp_path):
    df = analisis.unir(limpieza.armar_panel(crudo_sintetico(alin, 0.3)), alin)
    res = analisis.correr(df, destino=tmp_path)
    assert (tmp_path / "resultados.json").exists()
    rutas = graficos.todos(df, analisis.resumen_por_presidencia(df), destino=tmp_path)
    assert all(r.exists() for r in rutas)
    texto = hilo.generar(res, destino=tmp_path)
    assert "Macri" in texto and "Milei" in texto
