"""Genera el borrador del hilo para X a partir de resultados.json.

Todos los números salen de los resultados: el texto no afirma nada que el
análisis no muestre. Si el efecto no es significativo, el hilo lo dice.
"""

from .config import OUTPUT, REPO_URL


def _pct(x: float) -> str:
    return f"{x:+.0%}"


def _veces(x: float) -> str:
    return f"{x:.1f}".replace(".", ",") + "x"


def _veredicto(m: dict) -> str:
    if m["p_valor"] < 0.05:
        return "estadísticamente significativo"
    if m["p_valor"] < 0.10:
        return "débilmente significativo (p<0,10)"
    return "NO es estadísticamente distinguible de cero"


def generar(res: dict, destino=OUTPUT) -> str:
    principal = res["modelos"]["principal"]
    electoral = res["modelos"]["efecto_anio_electoral"]
    a0, a1 = res["anios"]
    tweets = [
        (f"¿El gobierno nacional les da más transferencias discrecionales a los gobernadores aliados?\n\n"
        f"Analicé todas las transferencias discrecionales a provincias {a0}-{a1}: "
        f"Macri, Alberto y Milei.\n\nLos datos no perdonan a nadie 🧵"),

        ("Qué medí: las transferencias del presupuesto nacional a provincias y municipios "
        "(inciso 5.7 y 5.8).\n\n"
        "Saqué la coparticipación y todo lo que Nación está obligada a pagar por ley, fallo o "
        "fórmula (FONID, la cautelar de CABA, hospitales SAMIC).\n\n"
        "Queda la plata que el gobierno decide a quién darle."),
    ]
    for r in res["resumen"]:
        texto = (
            f"{r['presidente']} ({r['anios']}):\n\n"
            f"Las provincias con gobernador alineado tenían el "
            f"{r['participacion_poblacion_alineados']:.0%} de la población y se llevaron el "
            f"{r['participacion_transferencias_alineados']:.0%} de las transferencias.\n\n"
            f"Por habitante: {_veces(r['ratio_per_capita'])} lo que recibieron las no alineadas."
        )
        if r["provincias_alineadas_promedio"] < 4:
            texto += (f"\n\n⚠️ Ojo: muy pocas provincias alineadas "
                      f"({r['provincias_alineadas_alguna_vez']} en total). Es una muestra chica.")
        tweets.append(texto)
    tweets.append(
        f"Pero ojo: las provincias no son iguales (tamaño, pobreza, obras en curso).\n\n"
        f"Comparando a cada provincia consigo misma cuando está alineada vs. cuando no, "
        f"y descontando lo que pasa cada año, estar alineado se asocia a "
        f"{_pct(principal['premio_pct'])} de transferencias por habitante "
        f"(IC 95%: {_pct(principal['ic95_pct'][0])} a {_pct(principal['ic95_pct'][1])}).\n\n"
        f"Resultado {_veredicto(principal)}."
    )
    tweets.append(
        f"¿Y en años electorales? El premio extra por alineamiento en años de elecciones es "
        f"{_pct(electoral['premio_pct'])} ({_veredicto(electoral)})."
    )
    tweets.append(
        "Limitaciones (porque esto no es un panfleto):\n"
        "• \"Alineado\" es una definición, y bajo Milei es discutible\n"
        "• Qué es \"obligatorio\" también es una decisión: con todo incluido, el premio baja a "
        f"{_pct(res['modelos']['incluyendo_obligatorias']['premio_pct'])}\n"
        "• Correlación ≠ prueba de favoritismo\n\n"
        "¿No estás de acuerdo con la definición? Cambiala y corré el código."
    )
    tweets.append(f"Todo el código, los datos y la metodología, abiertos:\n{REPO_URL}\n\nRT si te sirvió 🔁")

    texto = "\n\n---\n\n".join(f"**{i}/{len(tweets)}**\n\n{t}" for i, t in enumerate(tweets, 1))
    destino.mkdir(parents=True, exist_ok=True)
    (destino / "hilo.md").write_text(texto + "\n", encoding="utf-8")
    largos = [i for i, t in enumerate(tweets, 1) if len(t) > 280]
    if largos:
        print(f"Atención: los tweets {largos} pasan los 280 caracteres (ok con X Premium).")
    return texto
