# Metodología

## 1. Fuente de las transferencias

**Presupuesto Abierto** (Secretaría de Hacienda), endpoint `credito`, ejercicios 2016 a 2025.

- **Variable:** crédito **devengado**. Es lo que efectivamente se ejecutó, no lo presupuestado.
- **Filtro:** inciso 5 (Transferencias), partidas principales:
  - **5.7** Transferencias a instituciones provinciales y municipales para financiar gastos corrientes
  - **5.8** Ídem, para gastos de capital
- **Provincia:** se toma de la ubicación geográfica del gasto. El gasto clasificado como *Nacional*, *Interprovincial* o *No clasificado* se descarta, y el pipeline informa qué porcentaje del total representa.

### Transferencias obligatorias (excluidas del indicador principal)

Dentro de 5.7 y 5.8 hay programas que el gobierno **está obligado a pagar**: por fallo judicial (la cautelar de la Corte por la coparticipación de CABA), por ley (FONID, Ley 27.606, Ley 27.260) o por una fórmula automática (Fondo Federal Solidario). Entre 2016 y 2025 representan el **40% del total**. Incluirlas mezclaría decisiones políticas con obligaciones: por ejemplo, CABA aparecería como muy favorecida bajo Milei solo por cumplir con la Corte.

La lista y la justificación de cada exclusión están en [`programas_no_discrecionales.yaml`](data/reference/programas_no_discrecionales.yaml). Como robustez, el modelo también se estima **con todas las transferencias** (`incluyendo_obligatorias`).

### ATN (Aportes del Tesoro Nacional): están incluidos

Se verificó con el detalle por actividad de Presupuesto Abierto (datasets `credito-anual` 2016-2025). Los ATN figuran como la actividad *Aportes del Tesoro Nacional (ATN)* del programa *Relaciones con las Provincias y Desarrollo Regional*, financiada con recursos con afectación específica (el fondo ATN de la Ley 23.548). Ese programa pasó por el Ministerio del Interior (2017-2024) y la Jefatura de Gabinete (2025), pero en todos los años el 100% de lo devengado se imputa a la **partida 5.7** con una provincia como ubicación geográfica, y ninguna regla de exclusión lo alcanza. Por lo tanto, los ATN forman parte del indicador principal.

Los totales coinciden con los que publicó la prensa a partir de datos oficiales: $179.528 millones en 2023, $49.800 millones en 2024 y $209.000 millones en 2025 (en 2024, Misiones recibió $13.000 millones, la mayor asignación). Pesan entre el 2% y el 3% de las transferencias discrecionales en 2017-2019, el 21% en 2020, el 12% en 2023, el 8% en 2024 y el 17% en 2025. El detalle por provincia y año está en [`atn_presupuesto_abierto.csv`](data/reference/atn_presupuesto_abierto.csv).

En 2016 los ATN no aparecen como actividad separada en el dataset, así que no se pudieron identificar para ese año.

### Qué queda afuera

- **Coparticipación federal y leyes especiales:** son automáticas y no pasan por el inciso 5.
- **Obra pública ejecutada directamente por Nación** (inciso 4, Vialidad, etc.): tiene un componente discrecional, pero no es una transferencia al gobierno provincial. Es una posible extensión.

## 2. Alineamiento político

Para cada provincia y año se registra quién era gobernador (`gobernadores.csv`). Los mandatos empiezan el 10 de diciembre, así que el año presupuestario *Y* se asigna al gobernador que asumió en diciembre de *Y−1*.

Un gobernador está **alineado** si:

- su coalición es la del presidente (**oficialista**), o
- tuvo una alianza electoral o política formal con el oficialismo en ese período (**aliado**, listado explícitamente en `presidencias.yaml`).

| Presidencia | Oficialismo | Criterio para aliados |
|---|---|---|
| Macri 2016-19 | Cambiemos (PRO, UCR, CC) | ninguno |
| Fernández 2020-23 | Frente de Todos | Santiago del Estero (Frente Cívico) y Chubut (Arcioni) |
| Milei 2024-25 | La Libertad Avanza (sin gobernadores propios) | alianzas electorales con LLA en 2025 |

El período de Milei es el más discutible: no hay gobernadores propios y el apoyo legislativo de los gobernadores fue cambiando. Por eso se reporta también una especificación con **solo oficialistas** y se invita a probar otras definiciones.

## 3. Población

Censo 2022 (INDEC), **resultados definitivos** (noviembre de 2023), constante para todo el período. Siete provincias tenían cargada la cifra provisoria y se corrigieron. La suma de las 24 jurisdicciones (45.908.061) difiere en un 0,03% del total definitivo de 45.892.285. La única discrepancia entre fuentes es Entre Ríos (1.425.578 contra 1.415.097); se usa la primera, que coincide en dos fuentes. En los modelos de efectos fijos esto no afecta los resultados: la población constante queda absorbida por el efecto fijo de provincia.

## 4. Indicadores descriptivos

- **Participación:** porcentaje del total nacional de transferencias que recibe cada provincia en un año.
- **Índice de sobrerrepresentación:** participación en las transferencias dividida por la participación en la población. Si es mayor a 1, la provincia recibe más de lo que le tocaría por habitante.
- **Torta por presidencia:** promedio anual del porcentaje de transferencias que fue a provincias alineadas, comparado con el promedio anual del porcentaje de población que vive en ellas.

Esto es **descriptivo**. Una provincia puede recibir más por razones legítimas: pobreza, desastres naturales o una obra grande en curso.

## 5. Modelo principal

```
log(transferencias por habitante)_pt = β · alineado_pt + α_p + γ_t + ε_pt
```

- **α_p (efecto fijo de provincia):** compara a cada provincia consigo misma. Lo que hace distinta a Formosa de Córdoba de forma permanente queda absorbido.
- **γ_t (efecto fijo de año):** descuenta lo que afecta a todas las provincias por igual, como la inflación, el ajuste de 2024 o la pandemia. Por eso **no hace falta deflactar**: en logaritmos, el deflactor queda absorbido por γ_t.
- **Identificación:** sale de las provincias que **cambian de alineamiento**, ya sea por cambio de presidente o de gobernador (por ejemplo, Buenos Aires: Vidal con Macri, Kicillof con Fernández, Kicillof con Milei).
- **Errores estándar:** agrupados por provincia (24 clusters; con pocos clusters los intervalos pueden ser algo optimistas).
- **Lectura:** `exp(β) − 1` es el premio porcentual por estar alineado.

### Robustez

| Especificación | Para qué |
|---|---|
| Solo oficialistas | Sacar la discrecionalidad en la definición de "aliado" |
| Sin AMBA | Ver si el resultado depende de Buenos Aires y CABA |
| alineado × año electoral | Ver si el premio crece antes de votar |
| Sin las 12 provincias con discrepancia DNAP | Ver si el resultado depende de las provincias donde las dos fuentes difieren más en 2024 (ver sección 8) |
| Hasta 2023 | Ver si el resultado depende de 2024-2025 |
| Por presidencia (sin efecto fijo de provincia) | Comparación descriptiva entre provincias dentro de cada gobierno |

## 6. Votaciones en el Congreso

Para cada ley clave (`votaciones_clave.yaml`) se calcula qué porcentaje de los legisladores de cada provincia votó como quería el Poder Ejecutivo.

- Se toman en cuenta los votos afirmativos y negativos. Las abstenciones y ausencias **no cuentan**, salvo en votaciones que necesitan mayoría especial (como insistir sobre un veto), donde ausentarse ayuda al gobierno y se cuenta como "en sintonía".
- Los legisladores representan a su provincia, pero **no responden necesariamente al gobernador**. Una provincia puede tener un gobernador opositor y legisladores que votan con el gobierno, y al revés.
- Solo se incluyen leyes en las que el gobierno tuvo una postura explícita.
- **Cobertura:** el Senado se cubre en todo el período (2016-2025). Diputados se cubre en 2016-2018 (datos abiertos de la Cámara) y en 2024-2025 (Ley Bases y las insistencias sobre los vetos a discapacidad, Garrahan y universidades). El sitio oficial de votaciones nominales bloquea las descargas automatizadas, así que las actas 2024-2025 se tomaron del espejo [diputados.argentinadatos.com](https://diputados.argentinadatos.com), que replica las actas oficiales con el voto de cada diputado, y se guardaron como conteos por provincia en [`votaciones_diputados_hcdn.csv`](data/reference/votaciones_diputados_hcdn.csv). Los totales coinciden con los resultados oficiales de cada acta; en dos votaciones queda afuera un diputado sin provincia en el espejo. Para Fernández (2020-2023) la capa de votaciones refleja solo a los senadores, porque el espejo no tiene esas actas. La insistencia sobre el veto a los ATN no aparece entre las actas de Diputados del espejo, así que esa votación sigue solo con el Senado.

## 7. Qué NO prueba este análisis

- No prueba intención. Una asociación entre alineamiento y transferencias es consistente con favoritismo, pero también con que los gobernadores alineados gestionen mejor los convenios o pidan más.
- No evalúa si las transferencias fueron necesarias o eficientes.

## 8. Checklist antes de publicar

- [x] Verificar cada fila de `gobernadores.csv` (54 de 54 confirmadas con prensa de cada elección; se agregó la alianza de San Luis con LLA en 2025).
- [x] Revisar los casos de `aliados_extra` en `presidencias.yaml`.
- [x] Verificar la población del Censo 2022 en `provincias.csv`: 7 provincias corregidas a cifras definitivas.
- [x] Revisar el porcentaje del gasto "sin provincia": es menor al 1% en todos los años.
- [x] Confirmar los nombres de columnas de la API contra la especificación oficial de `/api/v1/credito`.
- [x] Completar los `id` de `votaciones_clave.yaml` (18 votaciones: Senado 2016-2025, Diputados 2016-2018 y 2024-2025).
- [x] Verificar la postura del gobierno en cada votación clave: en las 14, la mayoría del bloque del presidente votó como indica el archivo.
- [x] Verificar la exclusión de "Transferencias Varias" de Salud: confirmado por actividad (Garrahan, El Cruce, El Calafate y otros hospitales SAMIC).
- [x] Contrastar los totales con la información de la DNAP (ver abajo): coinciden en 2016-2023.
- [x] Analizar la diferencia de 2024-2025 con lo que registran las provincias (ver abajo): no se explica por ANSES ni por los ATN, y el resultado principal se sostiene sin esas provincias.
- [x] Verificar que los ATN quedan dentro de la partida 5.7 (ver sección 1).

### Contraste con lo que registran las provincias

Se comparó el total de transferencias de este proyecto (partidas 5.7 y 5.8, obligatorias incluidas) con las transferencias corrientes y de capital recibidas que registra cada provincia en su ejecución presupuestaria (esquema ahorro-inversión-financiamiento de la Administración Pública No Financiera, base caja, publicado por la Dirección Nacional de Coordinación Fiscal con las Provincias: `serie_aif-apnf-2025.xlsx`). Son dos mediciones independientes del mismo flujo, una del lado de quien paga (devengado nacional) y otra del lado de quien cobra (caja provincial), así que no tienen por qué coincidir al peso.

| Año | Medido acá / registrado por las provincias (suma de las 24) |
|---|---|
| 2016 | 1,00 |
| 2017 | 0,95 |
| 2018 | 0,87 |
| 2019 | 1,04 |
| 2020 | 1,07 |
| 2021 | 1,13 |
| 2022 | 0,98 |
| 2023 | 0,94 |
| 2024 | 0,89 |
| 2025 | 0,76 |

Hasta 2023 el contraste valida la fuente: el total coincide y, entre las 22 provincias sin el AMBA, la correlación de las transferencias **por habitante** entre las dos mediciones está entre 0,71 y 0,94.

**En 2024-2025 el contraste se rompe.** El agregado todavía parece razonable (0,89 y 0,76) solo porque lo sostiene CABA, que recibe la cautelar de la Corte. Sin CABA, el cociente cae a 0,75 en 2024 y a 0,62 en 2025, y la correlación por habitante entre provincias baja a 0,15 y 0,35. Las diferencias más grandes en 2024:

| Medido acá / registrado por la provincia, 2024 | Provincias |
|---|---|
| Menos de 0,5 (la provincia registra mucho más) | Córdoba (0,18), Jujuy (0,24), Santa Fe (0,28), Tierra del Fuego (0,29), Catamarca (0,34), San Luis (0,37), Mendoza (0,38), San Juan (0,42), Misiones (0,43) |
| Más de 2 (acá se mide mucho más) | Neuquén (4,36), Santa Cruz (3,20), Santiago del Estero (2,12) |

**Qué se descartó** (con el detalle completo de Presupuesto Abierto, todos los incisos y partidas, 2023-2025):

- **Compensación de ANSES a las cajas no transferidas.** No explica la brecha, sino que va en sentido contrario. Esas transferencias ya están dentro del indicador (actividad *Transferencias a Cajas Previsionales Provinciales*, partida 5.7.1) y en 2024 se cortaron: Córdoba recibió $12.863 millones en 2023 y nada en 2024; Santa Fe, $11.396 millones y nada. En 2024 solo cobró Entre Ríos ($26.000 millones) y en 2025 Córdoba y Chaco ($40.000 millones cada una), Entre Ríos y La Pampa. Lo que ANSES registra con ubicación en cada provincia en la partida 5.5.4 son aportes al PAMI, que no van al gobierno provincial.
- **ATN mal clasificados.** Están todos en 5.7 (ver sección 1).
- **Transferencias imputadas como *Nacional* o *No clasificado*.** En 5.7-5.8 suman menos de $2.000 millones en 2024.
- **Transferencias a esas provincias en otras partidas.** Fuera de 5.7-5.8 solo aparecen universidades nacionales (5.6), PAMI (5.5.4), empresas públicas nacionales (5.5.2) y transferencias al sector privado (5.1-5.2), que no son recursos del gobierno provincial.

**Qué queda como explicación.** Lo que las provincias registran de más no sale del presupuesto de la Administración Nacional: puede venir de fondos fiduciarios (que no están en Presupuesto Abierto), de organismos internacionales, de municipios o del sector privado, o de diferencias de registro (caja contra devengado, en particular pagos de 2023 cobrados en 2024). La serie AIF no abre las transferencias recibidas por origen, así que con esta fuente no se puede separar. Para cerrarlo habría que ir a la cuenta de inversión de cada provincia (por ejemplo, Córdoba y Santa Fe).

**Por qué no invalida el indicador.** El proyecto mide decisiones del gobierno nacional, y Presupuesto Abierto es el registro de esas decisiones con una definición constante en todo el período. La caída general de 2024 la absorbe el efecto fijo de año. Lo que podría sesgar el resultado es que la brecha se concentre en ciertas provincias, y eso se controló:

| Especificación | Premio por estar alineado | IC 95% | n |
|---|---|---|---|
| Principal | +39% | +18% a +64% | 240 |
| Sin las 12 provincias con discrepancia | +47% | +12% a +92% | 120 |
| Solo 2016-2023 | +37% | +11% a +68% | 192 |

El resultado principal no depende de esas provincias ni de los años 2024-2025. Sí conviene leer con cautela la comparación descriptiva del período de Milei (`descriptivo_milei`), que sale solo de esos dos años.
