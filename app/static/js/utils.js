// Utilidades compartidas (sin dependencias).

export const reducedMotion = () =>
  window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

const PLACEHOLDER_RE = /\{\{\s*[A-Z0-9_]+\s*\}\}/;

/** true si el valor es un marcador del tipo {{DIRECCION}} */
export const isPlaceholder = (v) => typeof v === 'string' && PLACEHOLDER_RE.test(v);

/** Devuelve el valor si es "real" (no vacío ni marcador); si no, null. */
export const clean = (v) => {
  if (v === null || v === undefined) return null;
  if (typeof v === 'string' && (v.trim() === '' || isPlaceholder(v))) return null;
  return v;
};

/** Lee una ruta "a.b.c" de un objeto. */
export const pick = (obj, path) =>
  path.split('.').reduce((acc, k) => (acc == null ? undefined : acc[k]), obj);

/**
 * Crea un elemento DOM de forma segura (texto vía textContent, nunca innerHTML).
 * el('p', {class: 'x', 'aria-hidden': 'true'}, 'texto', otroNodo)
 */
export function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === false || v === null || v === undefined) continue;
    if (k === 'class') node.className = v;
    else if (k === 'dataset') Object.assign(node.dataset, v);
    else if (k.startsWith('on') && typeof v === 'function') node.addEventListener(k.slice(2), v);
    else node.setAttribute(k, v === true ? '' : String(v));
  }
  for (const c of children.flat()) {
    if (c === null || c === undefined || c === false) continue;
    node.append(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return node;
}

/** Icono del sprite SVG de index.html */
export function icon(name, cls = 'icon') {
  const ns = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(ns, 'svg');
  svg.setAttribute('class', cls);
  svg.setAttribute('aria-hidden', 'true');
  svg.setAttribute('focusable', 'false');
  const use = document.createElementNS(ns, 'use');
  use.setAttribute('href', `#i-${name}`);
  svg.append(use);
  return svg;
}

/** Texto o, si es un marcador, un span "Por confirmar". */
export function textOrPending(v, pendingText = 'Por confirmar') {
  const c = clean(v);
  return c !== null ? document.createTextNode(String(c)) : el('span', { class: 'pending' }, pendingText);
}

/**
 * Offset (ms) de una zona horaria IANA en un instante dado.
 * Positivo al este de UTC (Europe/Madrid en diciembre: +3 600 000).
 */
export function tzOffsetMs(date, timeZone) {
  const dtf = new Intl.DateTimeFormat('en-US', {
    timeZone, hourCycle: 'h23',
    year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', second: '2-digit',
  });
  const p = Object.fromEntries(dtf.formatToParts(date).map((x) => [x.type, x.value]));
  const asUTC = Date.UTC(+p.year, +p.month - 1, +p.day, +p.hour % 24, +p.minute, +p.second);
  return asUTC - Math.floor(date.getTime() / 1000) * 1000;
}

/**
 * Convierte fecha "YYYY-MM-DD" + hora "HH:MM" en una zona horaria IANA a Date (instante UTC).
 * Ej.: ('2026-12-05', '10:00', 'Europe/Madrid') -> 2026-12-05T09:00:00Z (CET, +01:00).
 */
export function zonedToDate(dateStr, timeStr = '00:00', timeZone = 'Europe/Madrid') {
  const [y, m, d] = String(dateStr).split('-').map(Number);
  const [hh, mm] = String(timeStr).split(':').map(Number);
  const naive = Date.UTC(y, m - 1, d, hh || 0, mm || 0, 0);
  if (!Number.isFinite(naive)) return null;
  let guess = naive;
  try {
    // Dos iteraciones para caer bien aunque el instante cruce un cambio de horario.
    for (let i = 0; i < 2; i++) guess = naive - tzOffsetMs(new Date(guess), timeZone);
  } catch {
    guess = naive - 3600 * 1000; // fallback: CET (+01:00)
  }
  return new Date(guess);
}

/** Formato YYYYMMDDTHHMMSSZ (UTC) para Google Calendar / iCal */
export const toICSUtc = (date) =>
  date.toISOString().replace(/[-:]/g, '').replace(/\.\d{3}/, '');

export async function fetchJSON(url, options = {}) {
  const res = await fetch(url, { headers: { Accept: 'application/json' }, ...options });
  let data = null;
  try { data = await res.json(); } catch { /* cuerpo vacío o no-JSON */ }
  return { ok: res.ok, status: res.status, data };
}

export const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
