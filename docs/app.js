"use strict";

const CABA = "Ciudad Autónoma de Buenos Aires";
const CORTO = { [CABA]: "CABA", "Santiago del Estero": "Sgo. del Estero", "Tierra del Fuego": "T. del Fuego" };
const NS = "http://www.w3.org/2000/svg";

const PLATA = {
  cortes: [0.5, 0.8, 0.95, 1.05, 1.25, 2],
  colores: ["--div-0", "--div-1", "--div-2", "--div-3", "--div-4", "--div-5", "--div-6"],
  etiquetas: ["Mucho menos", "Promedio", "Mucho más"],
};
const VOTOS = {
  cortes: [0.2, 0.4, 0.6, 0.8],
  colores: ["--seq-0", "--seq-1", "--seq-2", "--seq-3", "--seq-4"],
  etiquetas: ["0% en sintonía", "50%", "100%"],
};

const estado = { datos: null, geo: null, pres: null, capa: "plata", prov: null, orden: { col: "indice", desc: true } };

const fmt = {
  veces: (x) => x == null ? "s/d" : x.toLocaleString("es-AR", { maximumFractionDigits: 2, minimumFractionDigits: 1 }) + "×",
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
    const desc = estado.capa === "plata" ? `recibió ${fmt.veces(v)} el promedio por habitante` : `${fmt.pct(v)} de votos en sintonía con el gobierno`;
    const accion = { click: () => seleccionar(nombre), keydown: (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); seleccionar(nombre); } } };
    const etiqueta = `${nombre}: ${desc}${alineado(info) ? ", gobernador alineado" : ""}`;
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
    ? "Transferencias por habitante comparadas con el promedio del país"
    : "% de sus legisladores que votó como quería el gobierno";
  $("#leyenda").replaceChildren(
    el("div", {}, titulo),
    el("div", { class: "escala", "aria-hidden": "true" }, e.colores.map((c) => el("span", { style: `background:var(${c})` }))),
    el("div", { class: "escala-etq", "aria-hidden": "true" }, e.etiquetas.map((t) => el("span", {}, t))),
    el("div", {}, el("span", { class: "punto" }), " = gobernador alineado con el presidente · gris = sin datos"),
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
      el("span", { class: "etiqueta " + (g.alineado ? "si" : "no") }, g.alineado ? "Alineado con " + pres.presidente : "No alineado")));

  const plata = el("div", {},
    el("div", { class: "cifra" }, fmt.veces(info.indice)),
    el("p", {}, info.indice == null ? "Sin datos de transferencias."
      : `del promedio nacional por habitante. Tiene el ${fmt.pct1(info.participacion_poblacion)} de la población del país y recibió en promedio el ${fmt.pct1(info.participacion)} de las transferencias discrecionales.`));

  const votos = info.votos.detalle.length
    ? el("div", {},
        el("h3", {}, `Votaciones clave: ${fmt.pct(info.votos.pct_sintonia)} en sintonía`),
        el("ul", { class: "barras" }, info.votos.detalle.map((v) =>
          el("li", {},
            el("div", { class: "tit" }, v.titulo),
            el("div", { class: "sub" }, `${v.camara} · ${v.fecha} · el gobierno quería: ${v.posicion_gobierno}`),
            el("div", { class: "sub" }, `${v.afirmativo} a favor · ${v.negativo} en contra · ${v.abstencion} abstenciones · ${v.ausente} ausentes`),
            el("div", { class: "barra", role: "img", "aria-label": `${fmt.pct(v.pct_sintonia)} en sintonía` }, el("i", { style: `width:${(v.pct_sintonia ?? 0) * 100}%` }))))))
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
    { id: "alineado", t: "Alineado", v: (n, i) => alineado(i) ? `Sí (${i.anios_alineado}/${i.anios} años)` : "No", orden: (n, i) => i.anios_alineado },
    { id: "indice", t: "Plata por habitante", num: true, v: (n, i) => fmt.veces(i.indice), orden: (n, i) => i.indice ?? -1 },
    { id: "votos", t: "Votos en sintonía", num: true, v: (n, i) => fmt.pct(i.votos.pct_sintonia), orden: (n, i) => i.votos.pct_sintonia ?? -1 },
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
  escribirHash();
  dibujarControles();
  dibujarMapa();
  dibujarDetalle();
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
