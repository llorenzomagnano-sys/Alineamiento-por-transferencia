import json

import pandas as pd
import pytest
from test_pipeline import crudo_sintetico

from a_dedo import alineamiento, analisis, limpieza, mapa, votaciones


def test_en_sintonia():
    assert votaciones.en_sintonia("AFIRMATIVO", "afirmativo", False) is True
    assert votaciones.en_sintonia("NEGATIVO", "afirmativo", False) is False
    assert votaciones.en_sintonia("AUSENTE", "afirmativo", False) is None
    # Insistencia sobre un veto: no ir a votar ayuda al gobierno.
    assert votaciones.en_sintonia("AUSENTE", "negativo", True) is True


def test_por_provincia(tmp_path):
    (tmp_path / "v.csv").write_text(
        "votacion_id,legislador,bloque,provincia,voto\n"
        "1,A,X,Córdoba,AFIRMATIVO\n"
        "1,B,Y,Córdoba,Negativo\n"
        "1,C,Y,Córdoba,AUSENTE\n"
        "1,D,X,C.A.B.A.,abstención\n",
        encoding="utf-8",
    )
    votos = votaciones.leer_votos(tmp_path)
    clave = [{"id": 1, "presidencia": "milei", "titulo": "T", "fecha": "2024-06",
              "camara": "Senado", "posicion_gobierno": "afirmativo"}]
    res = votaciones.por_provincia(votos, clave).set_index("provincia")
    assert res.loc["Córdoba", "pct_sintonia"] == 0.5
    assert res.loc["Córdoba", "ausente"] == 1
    assert pd.isna(res.loc["Ciudad Autónoma de Buenos Aires", "pct_sintonia"])


def test_provincia_desconocida_frena(tmp_path):
    (tmp_path / "v.csv").write_text("votacion_id,legislador,bloque,provincia,voto\n1,A,X,Atlantida,AFIRMATIVO\n",
                                    encoding="utf-8")
    with pytest.raises(ValueError, match="Atlantida"):
        votaciones.leer_votos(tmp_path)


def test_votaciones_clave_bien_formadas():
    import yaml

    from a_dedo.config import REFERENCE
    todas = yaml.safe_load((REFERENCE / "votaciones_clave.yaml").read_text(encoding="utf-8"))
    pres = alineamiento.cargar_presidencias()
    for v in todas:
        assert v["presidencia"] in pres
        assert v["posicion_gobierno"] in ("afirmativo", "negativo")


def test_exportar_mapa(tmp_path):
    alin = alineamiento.construir(alineamiento.cargar_gobernadores(), alineamiento.cargar_presidencias())
    df = analisis.unir(limpieza.armar_panel(crudo_sintetico(alin, 0.3)), alin)
    salida = mapa.exportar(df, pd.DataFrame(), analisis.modelos(df), destino=tmp_path / "mapa.json")
    assert [p["clave"] for p in salida["presidencias"]] == ["macri", "fernandez", "milei"]
    cba = salida["presidencias"][0]["provincias"]["Córdoba"]
    assert cba["gobernadores"][0]["nombre"] == "Juan Schiaretti"
    assert cba["votos"]["pct_sintonia"] is None
    geo = json.loads((mapa.DESTINO.parent / "provincias.json").read_text(encoding="utf-8"))
    assert set(geo["provincias"]) == set(df["provincia"])
