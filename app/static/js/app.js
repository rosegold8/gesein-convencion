// GESEIN Fest 2026 · punto de entrada. Todo el contenido sale de GET /api/event.
import { el, icon, clean, isPlaceholder, pick, textOrPending, zonedToDate, toICSUtc, fetchJSON } from './utils.js';
import { observeReveals, initNav, initTimelineProgress, initRipples, typeConsole } from './effects.js';
import { startCountdown } from './countdown.js';
import { renderCalendar } from './calendar.js';
import { initForm } from './form.js';
import { initEasterEgg } from './easter-egg.js';
import { questRoadmap } from './quest-roadmap.js';

document.documentElement.classList.add('js');

// Fallback mínimo (solo para cuenta atrás y calendario si /api/event no responde).
const FALLBACK_EVENT = {
  date: '2026-12-05', end_date: '2026-12-06',
  timezone: 'Europe/Madrid', alias: 'deploy --final 2026',
};

const AGENDA_ICONS = new Set(['coffee', 'megaphone', 'target', 'flame', 'puzzle', 'trophy', 'door']);

let departments = [];

init();

async function init() {
  initNav();
  initRipples();

  let data = null;
  try {
    const res = await fetchJSON('/api/event');
    if (!res.ok || !res.data || typeof res.data !== 'object') throw new Error(`HTTP ${res.status}`);
    data = res.data;
  } catch (err) {
    showLoadAlert();
    console.error('No se pudo cargar /api/event:', err);
  }

  const ev = { ...FALLBACK_EVENT, ...(data?.event || {}) };
  const tz = ev.timezone || 'Europe/Madrid';
  // Sin start_time el evento es de día(s) completo(s): de date 00:00 a end_date + 1 00:00.
  const allDay = !clean(ev.start_time);
  const lastDay = clean(ev.end_date) || ev.date;
  const start = zonedToDate(ev.date, allDay ? '00:00' : ev.start_time, tz);
  const end = allDay
    ? zonedToDate(addDays(lastDay, 1), '00:00', tz)
    : zonedToDate(lastDay, ev.end_time || '19:00', tz);
  const deadline = clean(ev.rsvp_deadline) ? zonedToDate(ev.rsvp_deadline, '23:59', tz) : null;

  renderHero(ev, start, end, tz, data);
  if (start) startCountdown(document.getElementById('countdown'), start, end);
  renderCalendarSection(ev, start, end, tz, deadline, data);

  if (data) {
    bindText(data);
    departments = Array.isArray(data.departments) ? data.departments : [];
    renderTimeline(data.agenda || []);
    renderLocation(data.venue || {}, data.transport || {});
    renderKit(data.first_aid_kit || {});
    renderFaq(data.faq || []);
    renderContact(data.contact || {});
    initEasterEgg(data.secret_level, { onRoadmap: questRoadmap(data.secret_level) });
    if (deadline) {
      const d = formatDate(deadline, tz, { day: '2-digit', month: 'long' });
      document.getElementById('rsvp-lead').textContent =
        `Un formulario. Sin tickets, sin aprobaciones en cadena. Tienes hasta el ${d}.`;
    }
  }

  initForm({ departments, deadline, onRegistered: () => loadStats() });
  loadStats();

  observeReveals();
  initTimelineProgress();
}

/* ---------------- Utilidades de presentación ---------------- */

function showLoadAlert() {
  const a = document.getElementById('load-alert');
  a.textContent = 'No hemos podido cargar los datos del evento (GET /api/event). Parte del contenido no está disponible; recarga la página en unos segundos. Si persiste, en mi máquina funcionaba.';
  a.hidden = false;
}

function formatDate(date, timeZone, opts) {
  return new Intl.DateTimeFormat('es-ES', { timeZone, ...opts }).format(date);
}

const capitalize = (s) => s.charAt(0).toUpperCase() + s.slice(1);

/** '2026-12-06' + 1 -> '2026-12-07' */
const addDays = (iso, n) => {
  const [y, m, d] = String(iso).split('-').map(Number);
  return new Date(Date.UTC(y, m - 1, d + n)).toISOString().slice(0, 10);
};

/** Días del mes (1-31) entre date y end_date, ambos incluidos. */
function eventDays(ev) {
  const days = [];
  for (let iso = ev.date, i = 0; iso <= (clean(ev.end_date) || ev.date) && i < 31; iso = addDays(iso, 1), i++) {
    days.push(Number(iso.slice(8, 10)));
  }
  return days;
}

function bindText(data) {
  document.querySelectorAll('[data-bind]').forEach((node) => {
    const v = clean(pick(data, node.dataset.bind));
    if (v !== null && typeof v !== 'object') node.textContent = String(v);
  });
  const name = clean(data.event?.name);
  if (name) document.title = name;
}

/* ---------------- Hero ---------------- */

function renderHero(ev, start, end, tz, data) {
  const dateEl = document.getElementById('hero-date');
  if (start) {
    const label = clean(ev.date_label);
    const day = label || capitalize(formatDate(start, tz, { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }));
    const hours = clean(ev.start_time) ? `${ev.start_time}–${ev.end_time || ''}`.replace(/–$/, '') : null;
    const place = clean(data?.venue?.city);
    const parts = [day, hours && `${hours} h`, place].filter(Boolean);
    dateEl.replaceChildren(...parts.flatMap((p, i) =>
      i ? [el('span', { class: 'sep', 'aria-hidden': 'true' }), el('span', {}, p)] : [el('span', {}, p)]));
  }

  const alias = clean(ev.alias) || 'deploy --final 2026';
  typeConsole(document.getElementById('hero-console'), [
    { type: 'cmd', text: `${alias} --env=chalet` },
    { type: 'dim', text: '› resolviendo DNS del chalet… era DNS. Arreglado.', delay: 420 },
    { type: 'dim', text: '› cargando módulos: paintball, bbq, trivial-it', delay: 360 },
    { type: 'dim', text: '› tickets abiertos: 0', delay: 300 },
    { type: 'ok', text: '✓ listo para producción el 05/12', delay: 380 },
  ]);
}

/* ---------------- Roadmap ---------------- */

function renderTimeline(agenda) {
  const list = document.getElementById('timeline');
  list.replaceChildren(...agenda.map((item, i) => {
    const iconName = AGENDA_ICONS.has(item.icon) ? item.icon : 'dot';
    const time = clean(item.time);
    return el('li', { class: 'tl-item reveal', dataset: { id: item.id || '' }, style: `--delay:${Math.min(i, 3) * 0.05}s` },
      el('div', { class: 'tl-node' }, icon(iconName)),
      el('div', { class: 'tl-content' },
        el('p', { class: 'tl-time' }, time ? el('time', {}, time) : el('span', { class: 'pending' }, 'Hora por confirmar')),
        el('h3', { class: 'tl-title' }, item.title || ''),
        clean(item.description) ? el('p', { class: 'tl-desc' }, item.description) : null,
        clean(item.department_joke) ? el('p', { class: 'tl-joke' }, item.department_joke) : null,
      ),
    );
  }));
}

/* ---------------- Ubicación ---------------- */

function renderLocation(venue, transport) {
  // Mapa
  const query = clean(venue.maps_embed_query) || clean(venue.address);
  const hasCoords = Number.isFinite(Number(venue.lat)) && Number.isFinite(Number(venue.lng)) && venue.lat !== null && venue.lng !== null;
  const q = query ? encodeURIComponent(query) : hasCoords ? `${venue.lat},${venue.lng}` : null;
  const wrap = document.getElementById('map-wrap');
  if (q) {
    wrap.replaceChildren(el('iframe', {
      src: `https://www.google.com/maps?q=${q}&z=13&output=embed`,
      title: 'Mapa con la ubicación del evento (Google Maps)',
      loading: 'lazy',
      referrerpolicy: 'no-referrer-when-downgrade',
      allowfullscreen: true,
    }));
  } else {
    wrap.replaceChildren(el('p', { class: 'pending', style: 'padding:24px' }, 'Mapa pendiente de confirmar.'));
  }

  // Lugar
  const pending = venue.placeholder === true || isPlaceholder(venue.address) || isPlaceholder(venue.name);
  document.getElementById('venue-name').replaceChildren(textOrPending(venue.name, 'Chalet por confirmar'));
  const addr = [clean(venue.address), clean(venue.city)].filter(Boolean).join(' ');
  document.getElementById('venue-address').textContent = addr || 'Afueras de Madrid';
  document.getElementById('venue-pending').hidden = !pending;

  // Transporte
  const items = [];
  const bus = transport.company_bus;
  if (bus && bus.available !== false) {
    items.push(transportItem('bus', 'Bus de empresa', [
      ['Salida', bus.departure_point], ['Hora de salida', bus.departure_time], ['Regreso', bus.return_time],
    ], bus.note));
  }
  if (transport.car) {
    items.push(transportItem('car', 'En coche', [['Parking', transport.car.parking]], transport.car.note));
  }
  if (transport.public_transport !== undefined) {
    items.push(transportItem('train', 'Transporte público', [['Cómo', transport.public_transport]]));
  }
  if (transport.contact_on_the_day !== undefined) {
    const phone = clean(transport.contact_on_the_day);
    items.push(transportItem('phone', 'Contacto el día del evento', [
      ['Teléfono', phone ? el('a', { href: `tel:${String(phone).replace(/\s+/g, '')}` }, phone) : null],
    ]));
  }
  document.getElementById('transport-list').replaceChildren(...items);

  // Galería (solo si hay fotos)
  const photos = Array.isArray(venue.photos) ? venue.photos.filter(Boolean) : [];
  const gallery = document.getElementById('gallery');
  if (photos.length) {
    gallery.replaceChildren(...photos.map((p, i) => {
      const src = typeof p === 'string' ? p : p.src;
      const alt = (typeof p === 'object' && p.alt) || `Foto ${i + 1} del lugar del evento`;
      return el('figure', { class: 'reveal', style: `--delay:${(i % 3) * 0.06}s` },
        el('img', { src, alt, loading: 'lazy', decoding: 'async' }));
    }));
    gallery.hidden = false;
  }
}

function transportItem(iconName, title, rows, note) {
  const dl = el('dl', {}, rows.flatMap(([k, v]) => [
    el('dt', {}, k),
    el('dd', {}, v instanceof Node ? v : textOrPending(v)),
  ]));
  return el('li', {}, icon(iconName), el('div', {},
    el('h3', {}, title), dl, clean(note) ? el('p', {}, note) : null));
}

/* ---------------- Calendario ---------------- */

function renderCalendarSection(ev, start, end, tz, deadline, data) {
  const [y, m, d] = String(ev.date).split('-').map(Number);
  renderCalendar(document.getElementById('calendar'), {
    year: y, month: m, eventDays: eventDays(ev),
    eventLabel: `${clean(ev.alias) || 'GESEIN Fest'}${clean(ev.start_time) ? ` · ${ev.start_time} h` : ''}`,
  });

  const facts = [];
  if (start) {
    const lastDay = clean(ev.end_date);
    const fecha = lastDay && lastDay !== ev.date
      ? (() => {
        const last = zonedToDate(lastDay, '12:00', tz);
        return `${formatDate(start, tz, { weekday: 'long' })} ${formatDate(start, tz, { day: 'numeric' })} y `
          + `${formatDate(last, tz, { weekday: 'long' })} ${formatDate(last, tz, { day: 'numeric', month: 'long', year: 'numeric' })}`;
      })()
      : formatDate(start, tz, { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
    facts.push(['Fecha', capitalize(fecha)]);
    if (clean(ev.start_time)) {
      facts.push(['Horario', `${ev.start_time}${ev.end_time ? ` – ${ev.end_time}` : ''} (hora de Madrid)`]);
    }
  }
  if (deadline) {
    facts.push(['Confirma antes del', formatDate(deadline, tz, { weekday: 'long', day: 'numeric', month: 'long' }), 'deadline']);
  }
  if (clean(ev.dress_code)) facts.push(['Dress code', ev.dress_code]);
  document.getElementById('cal-facts').replaceChildren(...facts.map(([k, v, cls]) =>
    el('div', {}, el('dt', {}, k), el('dd', cls ? { class: cls } : {}, v))));

  // Enlace a Google Calendar
  const link = document.getElementById('gcal-link');
  if (start && end) {
    const venue = data?.venue || {};
    const location = [clean(venue.name), clean(venue.address), clean(venue.city)].filter(Boolean).join(', ') || 'Afueras de Madrid';
    const params = new URLSearchParams({
      action: 'TEMPLATE',
      text: clean(ev.name) || 'GESEIN Fest 2026 · Convención de fin de año',
      // Día completo: AAAAMMDD/AAAAMMDD con fin exclusivo.
      dates: clean(ev.start_time)
        ? `${toICSUtc(start)}/${toICSUtc(end)}`
        : `${ev.date.replaceAll('-', '')}/${addDays(clean(ev.end_date) || ev.date, 1).replaceAll('-', '')}`,
      details: `${clean(ev.tagline) || ''}\n\nAgenda, mapa y registro: ${window.location.origin}/`.trim(),
      location,
      ctz: tz,
    });
    link.href = `https://calendar.google.com/calendar/render?${params.toString()}`;
  } else {
    link.setAttribute('aria-disabled', 'true');
    link.removeAttribute('href');
  }
}

/* ---------------- Kit ---------------- */

function renderKit(kit) {
  const card = (item, i) => el('li', { class: 'reveal', style: `--delay:${(i % 4) * 0.05}s` },
    el('article', { class: 'kit-card' },
      el('span', { class: 'kit-num', 'aria-hidden': 'true' }, String(i + 1).padStart(2, '0')),
      el('h4', {}, item.name || ''),
      clean(item.why) ? el('p', {}, item.why) : null));
  const welcome = document.getElementById('kit-welcome');
  const farewell = document.getElementById('kit-farewell');
  welcome.replaceChildren(...(kit.welcome || []).map(card));
  farewell.replaceChildren(...(kit.farewell || []).map(card));
  farewell.classList.add('kit-farewell');
  if (clean(kit.title)) document.getElementById('kit-title').textContent = kit.title;
}

/* ---------------- FAQ ---------------- */

function renderFaq(faq) {
  document.getElementById('faq-list').replaceChildren(...faq.map((q) =>
    el('details', { class: 'reveal' },
      el('summary', {}, el('span', {}, q.question || ''), icon('plus')),
      el('div', { class: 'faq-answer' },
        el('p', {}, clean(q.answer) || 'Pendiente de confirmar por Coordinación. Te avisaremos (por correo, prometido).')))));
}

/* ---------------- Contacto ---------------- */

function renderContact(contact) {
  const email = clean(contact.email);
  const phone = clean(contact.phone);
  document.getElementById('footer-contact').replaceChildren(
    el('li', {}, icon('mail'), email ? el('a', { href: `mailto:${email}` }, email) : el('span', { class: 'pending' }, 'Email de contacto por confirmar')),
    el('li', {}, icon('phone'), phone ? el('a', { href: `tel:${String(phone).replace(/\s+/g, '')}` }, phone) : el('span', { class: 'pending' }, 'Teléfono por confirmar')),
  );
}

/* ---------------- Estadísticas públicas ---------------- */

async function loadStats() {
  const totalEl = document.getElementById('stats-total');
  const bars = document.getElementById('stats-bars');
  const chips = document.getElementById('stats-chips');
  const empty = document.getElementById('stats-empty');
  let res;
  try {
    res = await fetchJSON('/api/stats');
  } catch { res = { ok: false }; }
  if (!res.ok || !res.data) {
    empty.hidden = false;
    return;
  }
  empty.hidden = true;
  const s = res.data;
  const total = Number(s.total) || 0;
  totalEl.textContent = String(total);

  chips.replaceChildren(...[
    chip('BBQ', s.bbq), chip('Paintball', s.paintball), chip('Juegos de mesa', s.board_games ?? 0),
  ].filter(Boolean));

  const byDept = s.by_department || {};
  const known = departments.length
    ? departments.map((d) => ({ id: d.id, name: d.name, n: Number(byDept[d.id]) || 0 }))
    : Object.entries(byDept).map(([id, n]) => ({ id, name: id, n: Number(n) || 0 }));
  // Departamentos que el backend devuelva y no estén en la config
  for (const [id, n] of Object.entries(byDept)) {
    if (!known.some((k) => k.id === id)) known.push({ id, name: id, n: Number(n) || 0 });
  }
  known.sort((a, b) => b.n - a.n || a.name.localeCompare(b.name, 'es'));
  const max = Math.max(1, ...known.map((k) => k.n));

  const rows = known.map((k) => {
    const fill = el('div', { class: 'bar-fill' });
    return {
      fill, pct: (k.n / max) * 100,
      node: el('li', { class: 'bar-row' },
        el('span', { class: 'bar-name' }, k.name),
        el('span', { class: 'bar-val' }, `${k.n}`, el('span', { class: 'sr-only' }, k.n === 1 ? ' persona' : ' personas')),
        el('div', { class: 'bar-track', 'aria-hidden': 'true' }, fill)),
    };
  });
  bars.replaceChildren(...rows.map((r) => r.node));
  requestAnimationFrame(() => requestAnimationFrame(() => {
    rows.forEach((r) => { r.fill.style.width = `${r.pct}%`; });
  }));
}

function chip(label, value) {
  if (value === undefined || value === null) return null;
  return el('li', {}, `${label}: `, el('strong', {}, String(value)));
}
