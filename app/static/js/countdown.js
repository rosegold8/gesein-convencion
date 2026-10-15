// Cuenta atrás con dígitos que giran (tira vertical 0-9 desplazada con transform).

const UNITS = ['days', 'hours', 'minutes', 'seconds'];

function buildDigit() {
  const d = document.createElement('span');
  d.className = 'digit';
  const strip = document.createElement('span');
  strip.className = 'digit-strip';
  for (let i = 0; i < 10; i++) {
    const s = document.createElement('span');
    s.textContent = String(i);
    strip.append(s);
  }
  d.append(strip);
  return d;
}

function setDigits(container, value, minLen = 2) {
  const str = String(value).padStart(minLen, '0');
  while (container.children.length < str.length) container.prepend(buildDigit());
  while (container.children.length > str.length) container.firstElementChild.remove();
  [...container.children].forEach((digitEl, i) => {
    const n = Number(str[i]);
    if (digitEl.dataset.v === String(n)) return;
    digitEl.dataset.v = String(n);
    digitEl.firstElementChild.style.transform = `translateY(${-n}em)`;
  });
}

function split(ms) {
  const total = Math.max(0, Math.floor(ms / 1000));
  return {
    days: Math.floor(total / 86400),
    hours: Math.floor((total % 86400) / 3600),
    minutes: Math.floor((total % 3600) / 60),
    seconds: total % 60,
  };
}

const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;

/**
 * @param {HTMLElement} root  #countdown
 * @param {Date} start        inicio del evento (instante)
 * @param {Date|null} end     fin del evento (instante), opcional
 */
export function startCountdown(root, start, end = null) {
  const grid = root.querySelector('#countdown-grid');
  const done = root.querySelector('#countdown-done');
  const label = root.querySelector('#countdown-label');
  const sr = root.querySelector('#countdown-sr');
  const boxes = Object.fromEntries(UNITS.map((u) => [u, root.querySelector(`[data-unit="${u}"]`)]));
  grid.setAttribute('aria-hidden', 'true');
  sr.removeAttribute('aria-live'); // no anunciar cada segundo
  let timer = null;
  let lastSr = '';

  const tick = () => {
    const now = Date.now();
    const left = start.getTime() - now;
    if (left <= 0) {
      clearInterval(timer);
      setDigits(boxes.days, 0); setDigits(boxes.hours, 0); setDigits(boxes.minutes, 0); setDigits(boxes.seconds, 0);
      label.textContent = 'Despliegue completado';
      done.hidden = false;
      done.setAttribute('role', 'status');
      done.textContent = end && now > end.getTime()
        ? 'logout --graceful completado. Gracias por venir: el próximo deploy, en 2027.'
        : '¡Estamos en producción! Si estás leyendo esto en vez de estar en la BBQ, abre un ticket de prioridad crítica.';
      sr.textContent = done.textContent;
      return;
    }
    const t = split(left);
    UNITS.forEach((u) => setDigits(boxes[u], t[u]));
    const text = `Faltan ${plural(t.days, 'día', 'días')}, ${plural(t.hours, 'hora', 'horas')} y ${plural(t.minutes, 'minuto', 'minutos')}.`;
    if (text !== lastSr) { sr.textContent = text; lastSr = text; }
  };

  tick();
  timer = setInterval(tick, 1000);
  return () => clearInterval(timer);
}
