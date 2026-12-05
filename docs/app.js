"use strict";

const CABA = "Ciudad Autónoma de Buenos Aires";
const CORTO = { [CABA]: "CABA", "Santiago del Estero": "Sgo. del Estero", "Tierra del Fuego": "T. del Fuego" };
const NS = "http://www.w3.org/2000/svg";

// Plata: cuánto más o menos recibió por habitante que el promedio del país.
// Los colores son los del oficialismo de cada período (estilos.css, [data-gob]): más color = más plata.
const PLATA = {
  cortes: [0.5, 0.75, 0.9, 1.1, 1.5, 2],
  colores: ["--div-0", "--div-1", "--div-2", "--div-3", "--div-4", "--div-5", "--div-6"],
  marcas: ["−50%", "−25%", "−10%", "+10%", "+50%", "el doble"],
  extremos: ["Recibió menos", "Recibió más"],
};
const VOTOS = {
  cortes: [0.2, 0.4, 0.6, 0.8],
  colores: ["--seq-0", "--seq-1", "--seq-2", "--seq-3", "--seq-4"],
  marcas: ["20%", "40%", "60%", "80%"],
  extremos: ["Votó en contra del gobierno", "Votó con el gobierno"],
};

// Aclaraciones propias de cada período para el resumen.
const NOTAS = {
  milei: "Milei no tiene gobernadores propios: las 5 provincias aliadas lo son por acuerdos electorales de 2025. En este período casi todas las votaciones clave son insistencias contra vetos del presidente, donde apoyar al gobierno era votar en contra o ausentarse. Por eso el apoyo es bajo en casi todas las provincias.",
  fernandez: "Para estos años solo hay datos de votaciones del Senado.",
};

const estado = { datos: null, geo: null, pres: null, capa: "plata", prov: null, orden: { col: "indice", desc: true } };

const fmt = {
  veces: (x) => x == null ? "s/d" : x.toLocaleString("es-AR", { maximumFractionDigits: 1, minimumFractionDigits: 1 }) + " veces",
  // Diferencia con el promedio: 1,62 -> "+62%"; 0,7 -> "−30%"; 2,5 -> "+150%".
  dif: (x) => x == null ? "s/d" : Math.abs(x - 1) < 0.005 ? "igual" : (x > 1 ? "+" : "−") + Math.round(Math.abs(x - 1) * 100).toLocaleString("es-AR") + "%",
  difTexto: (x) => x == null ? "sin datos" : Math.abs(x - 1) < 0.05 ? "lo mismo por habitante que el promedio del país"
    : `${Math.round(Math.abs(x - 1) * 100).toLocaleString("es-AR")}% ${x > 1 ? "más" : "menos"} por habitante que el promedio del país`,
  pct: (x) => x == null ? "s/d" : Math.round(x * 100).toLocaleString("es-AR") + "%",
  pct1: (x) => x == null ? "s/d" : (x * 100).toLocaleString("es-AR", { maximumFractionDigits: 1 }) + "%",
};

const $ = (s) => document.querySelector(s);
const el = (tag, attrs = {}, ...hijos) => {
  const n = tag.startsWith("svg:") ? document.createElementNS(NS, tag.slice(4)) : document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "on") Object.entries(v).forEach(([ev, fn]) => n.addEventListener(ev, fn));
    else if (v !== null && v !== undefined && v !== false) n.setAttribute(k, v);
  }
  for (const h of hijos.flat()) if (h != null) n.append(h.nodeType ? h : document.createTextNode(h));
  return n;
};

function color(escala, valor) {
  if (valor == null) return "var(--sin-dato)";
  let i = escala.cortes.findIndex((c) => valor < c);
  if (i === -1) i = escala.cortes.length;
  return `var(${escala.colores[i]})`;
}

const presActual = () => estado.datos.presidencias.find((p) => p.clave === estado.pres);
const valorDe = (info) => info == null ? null : estado.capa === "plata" ? info.indice : info.votos.pct_sintonia;
const alineado = (info) => info && info.anios_alineado > 0;

// ---------- URL compartible ----------
function leerHash() {
  const h = new URLSearchParams(location.hash.slice(1));
  if (h.get("gob")) estado.pres = h.get("gob");
  if (h.get("ver")) estado.capa = h.get("ver") === "votos" ? "votos" : "plata";
  if (h.get("prov")) estado.prov = h.get("prov");
}
function escribirHash() {
  const h = new URLSearchParams({ gob: estado.pres, ver: estado.capa });
  if (estado.prov) h.set("prov", estado.prov);
  history.replaceState(null, "", "#" + h.toString());
}

// ---------- Mapa ----------
function dibujarMapa() {
  const svg = $("#mapa");
  svg.setAttribute("viewBox", estado.geo.viewBox);
  svg.replaceChildren();
  const pres = presActual();
  for (const [nombre, g] of Object.entries(estado.geo.provincias)) {
    const info = pres.provincias[nombre];
    const v = valorDe(info);
    const desc = estado.capa === "plata" ? `recibió ${fmt.difTexto(v)}` : `${fmt.pct(v)} de sus legisladores votó con el gobierno`;
    const accion = { click: () => seleccionar(nombre), keydown: (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); seleccionar(nombre); } } };
    const etiqueta = `${nombre}: ${desc}${alineado(info) ? ". Gobernador aliado del presidente" : ""}`;
    if (nombre === CABA) {
      // CABA es diminuta: se dibuja como un círculo destacado sobre el Río de la Plata.
      const [x, y] = g.centro;
      const cx = x + 38, cy = y - 18;
      svg.append(
        el("svg:line", { x1: x, y1: y, x2: cx, y2: cy, class: "caba-linea" }),
        el("svg:circle", { cx, cy, r: 11, class: "prov" + (estado.prov === nombre ? " sel" : ""), fill: color(estado.capa === "plata" ? PLATA : VOTOS, v),
          tabindex: 0, role: "button", "aria-label": etiqueta, on: accion }, el("svg:title", {}, etiqueta)),
        el("svg:text", { x: cx + 15, y: cy + 4, class: "caba-etq" }, "CABA"),
      );
      if (alineado(info)) svg.append(el("svg:circle", { cx, cy, r: 3.5, class: "marca" }));
      continue;
    }
    svg.append(el("svg:path", { d: g.d, class: "prov" + (estado.prov === nombre ? " sel" : ""),
      fill: color(estado.capa === "plata" ? PLATA : VOTOS, v), tabindex: 0, role: "button", "aria-label": etiqueta, on: accion },
      el("svg:title", {}, etiqueta)));
  }
  // La provincia seleccionada va al frente para que se vea su borde completo.
  const sel = svg.querySelector("path.sel");
  if (sel) svg.append(sel);
  // Marcas de gobernador alineado, encima de todo.
  for (const [nombre, g] of Object.entries(estado.geo.provincias)) {
    if (nombre !== CABA && alineado(pres.provincias[nombre])) svg.append(el("svg:circle", { cx: g.centro[0], cy: g.centro[1], r: 5, class: "marca" }));
  }
  dibujarLeyenda();
}

function dibujarLeyenda() {
  const e = estado.capa === "plata" ? PLATA : VOTOS;
  const titulo = estado.capa === "plata"
    ? "Plata discrecional por habitante, comparada con el promedio del país (más color, más plata)"
    : "Qué parte de sus diputados y senadores votó como quería el gobierno";
  $("#leyenda").replaceChildren(
    el("div", { class: "ley-tit" }, titulo),
    el("div", { class: "escala", "aria-hidden": "true" }, e.colores.map((c) => el("span", { style: `background:var(${c})` }))),
    el("div", { class: "escala-marcas", "aria-hidden": "true" }, e.marcas.map((t, k) =>
      el("span", { style: `left:${((k + 1) / e.colores.length) * 100}%` }, t))),
    el("div", { class: "escala-etq", "aria-hidden": "true" }, e.extremos.map((t) => el("span", {}, t))),
    el("div", { class: "ley-pie" }, el("span", { class: "punto" }), " gobernador aliado del presidente · gris: sin datos"),
  );
}

// ---------- Detalle ----------
function seleccionar(nombre) {
  estado.prov = nombre;
  escribirHash();
  dibujarMapa();
  dibujarDetalle();
  if (window.matchMedia("(max-width: 760px)").matches) $("#detalle").scrollIntoView({ behavior: "smooth", block: "start" });
}

function dibujarDetalle() {
  const caja = $("#detalle");
  const pres = presActual();
  const info = estado.prov && pres.provincias[estado.prov];
  if (!info) { caja.replaceChildren(el("p", { class: "pista" }, "Tocá una provincia para ver el detalle.")); return; }

  const gobs = info.gobernadores.map((g) =>
    el("p", {}, el("strong", {}, g.nombre), ` (${g.partido}) `,
      el("span", { class: "etiqueta " + (g.alineado ? "si" : "no") }, g.alineado ? "Aliado de " + pres.presidente : "No aliado")));

  const plata = el("div", {},
    el("div", { class: "cifra " + (info.indice >= 1 ? "mas" : "menos") }, fmt.dif(info.indice)),
    el("p", {}, info.indice == null ? "Sin datos de transferencias."
      : `Recibió ${fmt.difTexto(info.indice)} en transferencias discrecionales.`));

  const votos = info.votos.detalle.length
    ? el("div", {},
        el("h3", {}, `Votaciones clave: el ${fmt.pct(info.votos.pct_sintonia)} de sus legisladores votó con el gobierno`),
        el("ul", { class: "barras" }, info.votos.detalle.map((v) =>
          el("li", {},
            el("div", { class: "tit" }, v.titulo),
            el("div", { class: "sub" }, `${v.camara} · ${v.fecha} · el gobierno quería: ${v.posicion_gobierno}`),
            el("div", { class: "sub" }, `${v.afirmativo} a favor · ${v.negativo} en contra · ${v.abstencion} abstenciones · ${v.ausente} ausentes`),
            el("div", { class: "barra", role: "img", "aria-label": `${fmt.pct(v.pct_sintonia)} votó con el gobierno` }, el("i", { style: `width:${(v.pct_sintonia ?? 0) * 100}%` }))))))
    : el("p", { class: "pista" }, "Todavía no hay votaciones cargadas para este período.");

  caja.replaceChildren(
    el("h2", {}, estado.prov),
    el("p", { class: "pista" }, `${pres.presidente} · ${pres.anios}`),
    ...gobs, plata, votos,
    el("p", {}, el("button", { type: "button", class: "compartir", on: { click: compartir } }, "Compartir esta provincia")),
  );
}

async function compartir() {
  const texto = `${estado.prov} bajo ${presActual().presidente}: transferencias discrecionales y alineamiento político`;
  try {
    if (navigator.share) await navigator.share({ title: "Transferencias discrecionales y alineamiento político", text: texto, url: location.href });
    else { await navigator.clipboard.writeText(location.href); avisar("Link copiado"); }
  } catch { /* el usuario canceló */ }
}

// ---------- Tabla ----------
function dibujarTabla() {
  const pres = presActual();
  const cols = [
    { id: "provincia", t: "Provincia", v: (n) => n },
    { id: "gobernador", t: "Gobernador", v: (n, i) => i.gobernadores.map((g) => g.nombre).join(" / ") },
    { id: "alineado", t: "Aliado del presidente", v: (n, i) => alineado(i) ? `Sí (${i.anios_alineado} de ${i.anios} años)` : "No", orden: (n, i) => i.anios_alineado },
    { id: "indice", t: "Plata por habitante vs. promedio", num: true, v: (n, i) => fmt.dif(i.indice), orden: (n, i) => i.indice ?? -1 },
    { id: "votos", t: "Votó con el gobierno", num: true, v: (n, i) => fmt.pct(i.votos.pct_sintonia), orden: (n, i) => i.votos.pct_sintonia ?? -1 },
  ];
  const filas = Object.entries(pres.provincias);
  const col = cols.find((c) => c.id === estado.orden.col);
  const clave = col.orden || col.v;
  filas.sort(([a, ia], [b, ib]) => {
    const x = clave(a, ia), y = clave(b, ib);
    const r = typeof x === "string" ? x.localeCompare(y, "es") : x - y;
    return estado.orden.desc ? -r : r;
  });
  $("#tabla-datos").replaceChildren(
    el("caption", { class: "saltar" }, `Provincias durante el gobierno de ${pres.presidente}`),
    el("thead", {}, el("tr", {}, cols.map((c) => el("th", { class: c.num ? "num" : null, scope: "col",
      "aria-sort": c.id === estado.orden.col ? (estado.orden.desc ? "descending" : "ascending") : null },
      el("button", { type: "button", on: { click: () => { estado.orden = { col: c.id, desc: c.id === estado.orden.col ? !estado.orden.desc : c.num ?? false }; dibujarTabla(); } } },
        c.t, c.id === estado.orden.col ? (estado.orden.desc ? " ↓" : " ↑") : ""))))),
    el("tbody", {}, filas.map(([n, i]) => el("tr", { on: { click: () => { seleccionar(n); $("#mapa").scrollIntoView({ behavior: "smooth" }); } } },
      cols.map((c) => el("td", { class: c.num ? "num" : null }, c.v(n, i)))))),
  );
}

// ---------- Resúmenes en palabras ----------
const promedio = (xs) => xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : null;
const lista = (xs) => xs.length <= 1 ? xs.join("") : xs.slice(0, -1).join(", ") + " y " + xs.at(-1);

function comparacion(r) {
  const pct = Math.round(Math.abs(r - 1) * 100).toLocaleString("es-AR");
  if (r >= 1.85 && r <= 2.2) return "el doble de plata por habitante que las demás";
  if (r >= 1.1) return `un ${pct}% más de plata por habitante que las demás`;
  if (r <= 0.9) return `un ${pct}% menos de plata por habitante que las demás`;
  return "más o menos lo mismo por habitante que las demás";
}

// Frases sobre la plata y sobre cómo votaron las provincias opositoras.
function resumenDe(pres) {
  const provs = Object.entries(pres.provincias);
  const r = pres.resumen && pres.resumen.ratio_per_capita;
  const nAliadas = provs.filter(([, i]) => alineado(i)).length;
  const plata = r == null ? null
    : `Las ${nAliadas} provincias con gobernador aliado recibieron ${comparacion(r)}.`;

  const opos = provs.filter(([, i]) => !alineado(i) && i.indice != null);
  const conVoto = (xs) => xs.map(([, i]) => i.votos.pct_sintonia).filter((x) => x != null);
  const arriba = opos.filter(([, i]) => i.indice >= 1);
  const abajo = opos.filter(([, i]) => i.indice < 1);
  const pa = promedio(conVoto(arriba)), pb = promedio(conVoto(abajo)), pt = promedio(conVoto(opos));
  let votos = null;
  if (pt == null) votos = null;
  else if (arriba.length <= 2 || abajo.length <= 2) {
    const pocas = arriba.length <= 2 ? arriba : abajo;
    votos = `De las ${opos.length} provincias no aliadas, solo ${pocas.length === 1 ? "una" : pocas.length} (${lista(pocas.map(([n]) => CORTO[n] || n))}) recibió ${arriba.length <= 2 ? "más" : "menos"} que el promedio, así que no alcanza para comparar. En conjunto, sus legisladores acompañaron al gobierno el ${fmt.pct(pt)} de las veces.`;
  } else {
    const d = pa - pb;
    const cierre = Math.abs(d) < 0.1
      ? "No se ve que recibir más plata haya ido de la mano de más apoyo en el Congreso."
      : d > 0 ? "Las que recibieron más plata acompañaron más al gobierno, aunque eso solo no prueba que una cosa cause la otra."
        : "Las que recibieron más plata acompañaron menos al gobierno.";
    votos = `Entre las ${opos.length} provincias no aliadas, los legisladores de las ${arriba.length} que recibieron más que el promedio acompañaron al gobierno el ${fmt.pct(pa)} de las veces; los de las ${abajo.length} que recibieron menos, el ${fmt.pct(pb)}. ${cierre}`;
  }
  return { plata, votos, nota: NOTAS[pres.clave] || null };
}

function dibujarResumenes() {
  const m = estado.datos.modelo_principal;
  $("#principal").textContent = m
    ? `Comparando a cada provincia consigo misma a lo largo de 2016-2025, cuando su gobernador era aliado del presidente recibió en promedio un ${Math.round(m.premio_pct * 100)}% más de plata discrecional por habitante que cuando no lo era.`
    : "";
  $("#por-gobierno").replaceChildren(...estado.datos.presidencias.map((p) => {
    const r = resumenDe(p);
    return el("article", { class: "tarjeta" + (p.clave === estado.pres ? " activa" : ""), "data-gob": p.clave },
      el("h3", {}, p.presidente, el("small", {}, p.anios)),
      r.plata && el("p", {}, r.plata),
      r.votos && el("p", {}, r.votos),
      el("button", { type: "button", class: "ver", on: { click: () => { estado.pres = p.clave; todo(); $("#explorar").scrollIntoView({ behavior: "smooth" }); } } }, "Ver en el mapa"));
  }));
  const pres = presActual();
  const r = resumenDe(pres);
  $("#resumen-gobierno").replaceChildren(...[
    el("h2", {}, `En resumen: ${pres.presidente} (${pres.anios})`),
    r.plata && el("p", {}, r.plata),
    r.votos && el("p", {}, r.votos),
    r.nota && el("p", { class: "pista" }, r.nota),
  ].filter(Boolean));
}

// ---------- Controles ----------
function dibujarControles() {
  $("#presidencias").replaceChildren(...estado.datos.presidencias.map((p) =>
    el("button", { type: "button", "aria-pressed": String(p.clave === estado.pres),
      on: { click: () => { estado.pres = p.clave; todo(); } } }, p.presidente, el("small", {}, p.anios))));
  document.querySelectorAll("[data-capa]").forEach((b) => {
    b.setAttribute("aria-pressed", String(b.dataset.capa === estado.capa));
    b.onclick = () => { estado.capa = b.dataset.capa; todo(); };
  });
}

function todo() {
  document.body.dataset.gob = estado.pres;
  escribirHash();
  dibujarControles();
  dibujarMapa();
  dibujarDetalle();
  dibujarResumenes();
  dibujarTabla();
}

function avisar(texto, clase = "") {
  const a = $("#aviso");
  a.className = "aviso " + clase;
  a.textContent = texto;
  a.hidden = false;
}

async function iniciar() {
  try {
    estado.geo = await (await fetch("datos/provincias.json")).json();
  } catch {
    avisar("No se pudo cargar el mapa. Probá recargar la página.");
    return;
  }
  const r = await fetch("datos/mapa.json").catch(() => null);
  if (!r || !r.ok) {
    avisar("⏳ Los datos todavía se están procesando. Volvé pronto.");
    document.querySelector(".controles").hidden = true;
    document.querySelector("#tabla").hidden = true;
    const svg = $("#mapa");
    svg.setAttribute("viewBox", estado.geo.viewBox);
    for (const g of Object.values(estado.geo.provincias)) svg.append(el("svg:path", { d: g.d, fill: "var(--sin-dato)", stroke: "var(--contorno)" }));
    return;
  }
  estado.datos = await r.json();
  if (estado.datos.demo) avisar("⚠️ DATOS DE PRUEBA, INVENTADOS PARA PROBAR EL DISEÑO. NO REPRESENTAN LA REALIDAD.", "demo");
  $("#generado").textContent = "Datos actualizados al " + new Date(estado.datos.generado + "T12:00").toLocaleDateString("es-AR");
  leerHash();
  if (!estado.datos.presidencias.some((p) => p.clave === estado.pres)) estado.pres = estado.datos.presidencias.at(-1).clave;
  todo();
}

iniciar();
