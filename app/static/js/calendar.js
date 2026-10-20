// Mini calendario mensual (semana empezando en lunes) con los días del evento destacados.
import { el } from './utils.js';

const WEEKDAYS = [
  ['L', 'lunes'], ['M', 'martes'], ['X', 'miércoles'], ['J', 'jueves'],
  ['V', 'viernes'], ['S', 'sábado'], ['D', 'domingo'],
];

/**
 * @param {HTMLElement} container
 * @param {{year:number, month:number, eventDays?:number[], eventDay?:number, eventLabel:string}} opts  month 1-12
 */
export function renderCalendar(container, { year, month, eventDays, eventDay, eventLabel }) {
  const days = eventDays?.length ? eventDays : [eventDay];
  const first = new Date(Date.UTC(year, month - 1, 1));
  const daysInMonth = new Date(Date.UTC(year, month, 0)).getUTCDate();
  const lead = (first.getUTCDay() + 6) % 7; // 0 = lunes

  const monthName = new Intl.DateTimeFormat('es-ES', { month: 'long', timeZone: 'UTC' }).format(first);

  const head = el('div', { class: 'cal-head' },
    el('p', { class: 'cal-month', id: 'cal-caption' }, monthName),
    el('p', { class: 'cal-year' }, String(year)),
  );

  const table = el('table', { class: 'cal-table', 'aria-labelledby': 'cal-caption' });
  table.append(el('thead', {}, el('tr', {},
    WEEKDAYS.map(([short, long]) => el('th', { scope: 'col', abbr: long }, short)))));

  const tbody = el('tbody');
  let row = el('tr');
  for (let i = 0; i < lead; i++) row.append(el('td', { 'aria-hidden': 'true' }));
  for (let day = 1; day <= daysInMonth; day++) {
    const col = (lead + day - 1) % 7;
    const isEvent = days.includes(day);
    const cls = ['cal-day', col >= 5 ? 'is-weekend' : '', isEvent ? 'is-event' : ''].join(' ').trim();
    const cell = el('span', { class: cls }, String(day));
    const td = el('td', isEvent ? { 'aria-current': 'date' } : {}, cell);
    if (isEvent) {
      cell.setAttribute('title', eventLabel);
      td.append(el('span', { class: 'sr-only' }, `: ${eventLabel}`));
    }
    row.append(td);
    if (col === 6) { tbody.append(row); row = el('tr'); }
  }
  if (row.children.length) {
    while (row.children.length < 7) row.append(el('td', { 'aria-hidden': 'true' }));
    tbody.append(row);
  }
  table.append(tbody);

  const legend = el('p', { class: 'cal-legend' },
    el('span', {}, el('i', { 'aria-hidden': 'true' }), eventLabel));

  container.replaceChildren(head, table, legend);
}
