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

### Qué queda afuera

- **Coparticipación federal y leyes especiales:** son automáticas y no pasan por el inciso 5.
- **Obra pública ejecutada directamente por Nación** (inciso 4, Vialidad, etc.): tiene un componente discrecional, pero no es una transferencia al gobierno provincial. Es una posible extensión.
- **ATN (Aportes del Tesoro Nacional):** se ejecutan como transferencias desde el Ministerio del Interior, así que deberían quedar dentro de 5.7. Conviene verificarlo con los informes de la DNAP.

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
| Por presidencia (sin efecto fijo de provincia) | Comparación descriptiva entre provincias dentro de cada gobierno |

## 6. Votaciones en el Congreso

Para cada ley clave (`votaciones_clave.yaml`) se calcula qué porcentaje de los legisladores de cada provincia votó como quería el Poder Ejecutivo.

- Se toman en cuenta los votos afirmativos y negativos. Las abstenciones y ausencias **no cuentan**, salvo en votaciones que necesitan mayoría especial (como insistir sobre un veto), donde ausentarse ayuda al gobierno y se cuenta como "en sintonía".
- Los legisladores representan a su provincia, pero **no responden necesariamente al gobernador**. Una provincia puede tener un gobernador opositor y legisladores que votan con el gobierno, y al revés.
- Solo se incluyen leyes en las que el gobierno tuvo una postura explícita.
- **Cobertura:** el Senado se cubre en todo el período (2016-2025); Diputados, solo en 2016-2018. Los datos abiertos de la Cámara de Diputados llegan hasta 2018 y el sitio de votaciones nominales no admite descargas automatizadas. Por eso, para Fernández y Milei la capa de votaciones refleja solo a los senadores. Sumar Diputados 2019-2025 queda como mejora pendiente (hay que bajar las actas a mano).

## 7. Qué NO prueba este análisis

- No prueba intención. Una asociación entre alineamiento y transferencias es consistente con favoritismo, pero también con que los gobernadores alineados gestionen mejor los convenios o pidan más.
- No evalúa si las transferencias fueron necesarias o eficientes.

## 8. Checklist antes de publicar

- [x] Verificar cada fila de `gobernadores.csv` (54 de 54 confirmadas con prensa de cada elección; se agregó la alianza de San Luis con LLA en 2025).
- [x] Revisar los casos de `aliados_extra` en `presidencias.yaml`.
- [x] Verificar la población del Censo 2022 en `provincias.csv`: 7 provincias corregidas a cifras definitivas.
- [x] Revisar el porcentaje del gasto "sin provincia": es menor al 1% en todos los años.
- [x] Confirmar los nombres de columnas de la API contra la especificación oficial de `/api/v1/credito`.
- [x] Completar los `id` de `votaciones_clave.yaml` (14 votaciones: Senado 2016-2025, Diputados 2016-2018).
- [x] Verificar la postura del gobierno en cada votación clave: en las 14, la mayoría del bloque del presidente votó como indica el archivo.
- [x] Verificar la exclusión de "Transferencias Varias" de Salud: confirmado por actividad (Garrahan, El Cruce, El Calafate y otros hospitales SAMIC).
- [x] Contrastar los totales con la información de la DNAP (ver abajo): coinciden en 2016-2023.
- [ ] Explicar la diferencia de 2024-2025 con lo que registran las provincias (ver abajo).
- [ ] Verificar que los ATN quedan dentro de la partida 5.7.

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

Entre provincias, la correlación entre las dos mediciones es mayor a 0,96 en todos los años controlados. Hasta 2023 el contraste valida la fuente. En 2024-2025, en cambio, algunas provincias registran bastante más de lo que se mide acá: Córdoba (en 2024, unos $169.000 millones registrados contra $30.000 millones medidos), Santa Fe, Jujuy y Misiones. Todavía no está identificado qué explica la diferencia (pueden ser transferencias de organismos que no están en la partida 5.7-5.8, diferencias de imputación entre devengado y caja, o transferencias que no vienen de Nación). Como el resultado del período de Milei sale de esos dos años, conviene resolverlo antes de publicar.
