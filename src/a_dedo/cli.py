"""Línea de comandos: a-dedo {descargar,votos,analizar,todo}."""

import argparse

from . import alineamiento, analisis, descarga, descarga_votos, graficos, hilo, limpieza, mapa, votaciones


def analizar() -> None:
    panel = limpieza.armar_panel(limpieza.leer_crudos())
    alin = alineamiento.construir(alineamiento.cargar_gobernadores(), alineamiento.cargar_presidencias())
    df = analisis.unir(panel, alin)
    res = analisis.correr(df)
    resumen = analisis.resumen_por_presidencia(df)
    for ruta in graficos.todos(df, resumen):
        print(f"Gráfico: {ruta}")
    hilo.generar(res)
    votos = votaciones.por_provincia(votaciones.leer_votos(), votaciones.cargar_clave())
    if votos.empty:
        print("Sin votaciones cargadas en data/raw/votaciones/: el mapa sale sin la capa de votos.")
    mapa.exportar(df, votos, res["modelos"], resumen=resumen)
    print(f"Mapa: {mapa.DESTINO}")
    m = res["modelos"]["principal"]
    print(f"\nPremio por alineamiento: {m['premio_pct']:+.1%} (p={m['p_valor']:.3f}, n={m['n']})")
    print("Hilo en output/hilo.md")


def main() -> None:
    parser = argparse.ArgumentParser(prog="a-dedo", description=__doc__)
    sub = parser.add_subparsers(dest="comando", required=True)
    sub.add_parser("descargar", help="Baja los datos de Presupuesto Abierto")
    sub.add_parser("votos", help="Baja las votaciones clave del Senado y Diputados")
    sub.add_parser("analizar", help="Arma el panel, estima modelos, gráficos e hilo")
    sub.add_parser("todo", help="descargar + votos + analizar")
    args = parser.parse_args()

    if args.comando in ("descargar", "todo"):
        descarga.descargar()
    if args.comando in ("votos", "todo"):
        descarga_votos.descargar()
    if args.comando in ("analizar", "todo"):
        analizar()


if __name__ == "__main__":
    main()
