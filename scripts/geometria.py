"""Genera docs/datos/provincias.json: los contornos de las provincias como
paths SVG ya proyectados, para que el mapa no dependa de librerías externas.

Fuente: Natural Earth, admin 1 (1:10m), dominio público.
    curl -LO https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_admin_1_states_provinces.geojson
    python scripts/geometria.py ne_10m_admin_1_states_provinces.geojson
"""

import json
import math
import sys
from pathlib import Path

from shapely.geometry import shape

DESTINO = Path(__file__).resolve().parents[1] / "docs" / "datos" / "provincias.json"
NOMBRES = {"Ciudad de Buenos Aires": "Ciudad Autónoma de Buenos Aires"}
LAT0 = -38.0
ANCHO = 600
TOLERANCIA = 0.02  # grados


def proyectar(lon, lat):
    return lon * math.cos(math.radians(LAT0)), -lat


def main(origen: str) -> None:
    datos = json.loads(Path(origen).read_text(encoding="utf-8"))
    feats = [f for f in datos["features"] if f["properties"].get("adm0_a3") == "ARG"]
    geoms = {NOMBRES.get(f["properties"]["name"], f["properties"]["name"]): shape(f["geometry"]) for f in feats}

    xs, ys = [], []
    for g in geoms.values():
        minx, miny, maxx, maxy = g.bounds
        for lon, lat in ((minx, miny), (maxx, maxy)):
            x, y = proyectar(lon, lat)
            xs.append(x)
            ys.append(y)
    escala = ANCHO / (max(xs) - min(xs))
    alto = (max(ys) - min(ys)) * escala

    def a_svg(lon, lat):
        x, y = proyectar(lon, lat)
        return round((x - min(xs)) * escala, 1), round((y - min(ys)) * escala, 1)

    salida = {"viewBox": f"0 0 {ANCHO} {round(alto)}", "provincias": {}}
    for nombre, g in sorted(geoms.items()):
        simple = g.simplify(TOLERANCIA, preserve_topology=True)
        poligonos = getattr(simple, "geoms", [simple])
        partes = []
        for p in poligonos:
            if p.area < 0.005 and nombre != "Ciudad Autónoma de Buenos Aires":
                continue  # islotes que no se ven
            pts = [a_svg(*c) for c in p.exterior.coords]
            partes.append("M" + "L".join(f"{x},{y}" for x, y in pts) + "Z")
        c = g.representative_point()
        salida["provincias"][nombre] = {"d": "".join(partes), "centro": a_svg(c.x, c.y)}

    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    DESTINO.write_text(json.dumps(salida, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(salida['provincias'])} provincias -> {DESTINO} ({DESTINO.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main(sys.argv[1])
