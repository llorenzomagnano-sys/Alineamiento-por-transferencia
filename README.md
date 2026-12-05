# Transferencias discrecionales y alineamiento político

**¿Los gobiernos le dan más plata a los gobernadores amigos?**
Este repo es un análisis abierto y reproducible de las transferencias discrecionales a provincias en Argentina durante los gobiernos de **Macri, Alberto Fernández y Milei** (2016-2025).

> Todos los gobiernos acusan al anterior de repartir la plata con criterio político. Este repo no busca defender a nadie solo mide. Si no te gusta el resultado, el código está acá para que lo revises.

**🗺️ [Ver el mapa interactivo](https://llorenzomagnano-sys.github.io/Alineamiento-por-transferencia/)**: qué provincias recibieron más plata y cómo votaron sus legisladores en las leyes clave.

## Qué mide

La **coparticipación federal** es automática: la reparte una ley, el presidente no decide. Pero hay otra caja, las **transferencias del presupuesto nacional a provincias y municipios**, donde sí hay discrecionalidad: obras, convenios, programas, ATN.

Este proyecto toma el **gasto devengado** de esas transferencias (inciso 5, partidas 7 y 8 del clasificador por objeto del gasto) por provincia y por año. Después lo cruza con el **alineamiento político** de cada gobernador con el presidente de turno.

## Preguntas

1. ¿Qué porcentaje de las transferencias se llevan las provincias alineadas, comparado con el porcentaje de la población que vive en ellas?
2. Comparando a **la misma provincia** cuando está alineada y cuando no lo está, ¿recibe más?
3. ¿El premio por lealtad crece en **años electorales**?
4. ¿Cómo le fue a **Córdoba**, que casi nunca estuvo alineada con nadie?

## Resultados

Datos 2016-2025, solo transferencias discrecionales (se excluye el 40% que Nación está obligada a pagar por ley, fallo o fórmula):

| Comparando a cada provincia consigo misma | Premio por estar alineado con el presidente |
|---|---|
| **Modelo principal** | **+39%** de transferencias por habitante (IC 95%: +18% a +64%) |
| Solo gobernadores del partido del presidente | +42% |
| Sin Buenos Aires ni CABA | +31% |
| Incluyendo transferencias obligatorias | +20% |
| Premio extra en años electorales | +5% (no significativo) |

Por gobierno (descriptivo, provincias alineadas vs. no alineadas, por habitante):
**Macri 0,8x**, **Alberto 2,1x**, **Milei 1,6x** (Milei: solo 5 provincias aliadas, todas en 2025).

Detalle en [`data/processed/`](data/processed/) y gráficos en [`output/graficos/`](output/graficos/).

## Cómo correrlo

```bash
git clone https://github.com/llorenzomagnano-sys/Alineamiento-por-transferencia.git
cd alineamiento-por-transferencia
pip install -e ".[dev]"

# Token gratuito: https://www.presupuestoabierto.gob.ar/api/
export PRESUPUESTO_ABIERTO_TOKEN=tu_token

a-dedo todo        # descarga + análisis + gráficos + borrador del hilo
```

Salidas:

| Archivo | Qué es |
|---|---|
| `data/processed/panel_provincia_anio.csv` | Panel provincia-año con transferencias, población y alineamiento |
| `data/processed/resumen_por_presidencia.csv` | La "torta" por presidencia |
| `data/processed/resultados.json` | Coeficientes, intervalos de confianza y p-valores |
| `output/graficos/*.png` | Gráficos en 16:9, listos para X |
| `output/hilo.md` | Borrador del hilo, con los números completados automáticamente |
| `docs/datos/mapa.json` | Datos del mapa interactivo (GitHub Pages sirve la carpeta `docs/`) |

### Votaciones

Para la capa "Cómo votaron", poné en `data/raw/votaciones/` los CSV de las actas oficiales
([Diputados](https://votaciones.hcdn.gob.ar), [Senado](https://www.senado.gob.ar/votaciones/actas)) con las columnas
`votacion_id, legislador, bloque, provincia, voto`, y completá el `id` de cada ley en
[`votaciones_clave.yaml`](data/reference/votaciones_clave.yaml). Ese archivo también define qué quería el gobierno en cada votación.

### Mapa

Para verlo en tu compu: `python -m http.server -d docs` y abrí http://localhost:8000.
Se publica en GitHub Pages desde la rama `gh-pages`, que el workflow `publicar-mapa.yml` mantiene igual a `docs/` en cada cambio.

## ¿No estás de acuerdo con quién cuenta como "alineado"?

Bien. Es la parte más discutible del análisis y por eso está separada:

- [`data/reference/gobernadores.csv`](data/reference/gobernadores.csv): **hechos** (quién gobernó, de qué partido).
- [`data/reference/presidencias.yaml`](data/reference/presidencias.yaml): **definición** (qué cuenta como alineado en cada gobierno).

Cambiá el YAML, corré `a-dedo analizar` y fijate si el resultado se mantiene. Si con una definición razonable distinta cambia, abrí un issue: eso también es un hallazgo.

## Estructura

```
src/a_dedo/
  descarga.py      API de Presupuesto Abierto
  limpieza.py      crudo → panel provincia-año
  alineamiento.py  gobernadores + definición → alineado sí/no
  analisis.py      resumen y modelos de efectos fijos
  graficos.py      gráficos para redes
  hilo.py          borrador del hilo a partir de los resultados
  votaciones.py    votos de los legisladores de cada provincia vs. postura del gobierno
  mapa.py          exporta los datos del mapa
docs/              mapa interactivo (HTML/JS sin dependencias)
scripts/           generación de la geometría (Natural Earth)
data/reference/    datos de referencia cargados a mano (versionados)
tests/             tests con datos sintéticos
```

Metodología completa en [METODOLOGIA.md](METODOLOGIA.md).

## Licencia

Código bajo MIT. Los datos son de fuentes públicas oficiales (Presupuesto Abierto e INDEC).
