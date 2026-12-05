# Transferencias discrecionales y alineamiento político

**¿Los presidentes le dan más plata a las provincias de gobernadores amigos? ¿Y las provincias no aliadas que reciben plata votan con el gobierno en el Congreso?**

Análisis abierto y reproducible de las transferencias discrecionales del gobierno nacional a las provincias durante los gobiernos de **Macri, Alberto Fernández y Milei** (2016-2025).

**🗺️ [Ver el mapa interactivo](https://llorenzomagnano-sys.github.io/Alineamiento-por-transferencia/)**

## En pocas palabras

- **En promedio, sí hay premio por ser aliado.** Comparando a cada provincia consigo misma, cuando su gobernador es aliado del presidente recibe un **39% más** de plata discrecional por habitante que cuando no lo es.
- **Macri** fue la excepción: las provincias aliadas recibieron un 16% menos por habitante que las demás.
- **Alberto Fernández** le dio a las provincias aliadas el doble de plata por habitante que al resto.
- **Milei** le dio a sus 5 aliadas (todas por acuerdos de 2025) un 60% más por habitante que al resto.
- **Plata y votos:** con Macri y con Milei, las provincias no aliadas que recibieron más plata que el promedio no votaron más con el gobierno en las leyes clave que las que recibieron menos. Con Alberto Fernández casi ninguna provincia no aliada recibió más que el promedio, así que no se puede comparar.

Esto muestra asociaciones, no prueba intenciones: una provincia puede recibir más por una emergencia, por pobreza o por una obra grande.

## Qué mide

La **coparticipación** es automática: la reparte una ley, el presidente no decide. Pero hay otra caja, las **transferencias del presupuesto nacional a provincias y municipios** (obras, convenios, programas, ATN), donde el gobierno sí decide a quién y cuánto.

El proyecto toma lo que efectivamente se gastó en esas transferencias por provincia y año, saca lo que Nación está obligada a pagar (por ley, fallo judicial o fórmula fija), lo divide por la población y lo cruza con dos cosas:

1. Si el gobernador era **aliado del presidente** (mismo espacio o alianza formal).
2. Cómo **votaron los diputados y senadores** de esa provincia en las leyes clave de cada gobierno.

## Resultados en detalle

| Comparando a cada provincia consigo misma | Premio por ser aliado |
|---|---|
| **Modelo principal** | **+39%** de transferencias por habitante (IC 95%: +18% a +64%) |
| Solo gobernadores del partido del presidente | +42% |
| Sin Buenos Aires ni CABA | +31% |
| Sin las provincias donde Nación y la provincia registran montos muy distintos | +47% |
| Solo 2016-2023 | +37% |
| Incluyendo transferencias obligatorias | +20% |
| Premio extra en años electorales | +5% (no significativo) |

Detalle en [`data/processed/`](data/processed/), gráficos en [`output/graficos/`](output/graficos/) y metodología completa en [METODOLOGIA.md](METODOLOGIA.md).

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

`a-dedo votos` baja las actas del Senado y las de Diputados 2016-2018 a `data/raw/votaciones/`. Las de Diputados 2024-2025
ya están versionadas como conteos por provincia en [`votaciones_diputados_hcdn.csv`](data/reference/votaciones_diputados_hcdn.csv)
(el sitio oficial bloquea las descargas automatizadas). Qué leyes cuentan y qué quería el gobierno en cada una está en
[`votaciones_clave.yaml`](data/reference/votaciones_clave.yaml).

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
