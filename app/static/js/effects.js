// Micro-interacciones: reveal, nav, línea del roadmap, ripple, consola del hero.
import { reducedMotion, el, sleep } from './utils.js';

/* ---------- Aparición suave al hacer scroll ---------- */
let revealObserver = null;
export function observeReveals(root = document) {
  const items = root.querySelectorAll('.reveal:not(.is-visible)');
  if (reducedMotion() || !('IntersectionObserver' in window)) {
    items.forEach((n) => n.classList.add('is-visible'));
    return;
  }
  if (!revealObserver) {
    revealObserver = new IntersectionObserver((entries) => {
      for (const e of entries) {
        if (e.isIntersecting) {
          e.target.classList.add('is-visible');
          revealObserver.unobserve(e.target);
        }
      }
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
  }
  items.forEach((n) => revealObserver.observe(n));
}

/* ---------- Navegación ---------- */
export function initNav() {
  const header = document.querySelector('.site-header');
  const toggle = document.querySelector('.nav-toggle');
  const links = document.getElementById('nav-links');

  const onScroll = () => header.classList.toggle('is-scrolled', window.scrollY > 8);
  onScroll();
  window.addEventListener('scroll', onScroll, { passive: true });

  const setOpen = (open) => {
    toggle.setAttribute('aria-expanded', String(open));
    links.classList.toggle('is-open', open);
    toggle.querySelector('use').setAttribute('href', open ? '#i-close' : '#i-menu');
    toggle.querySelector('.sr-only').textContent = open ? 'Cerrar menú' : 'Abrir menú';
  };
  toggle.addEventListener('click', () => setOpen(toggle.getAttribute('aria-expanded') !== 'true'));
  links.addEventListener('click', (e) => { if (e.target.closest('a')) setOpen(false); });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && toggle.getAttribute('aria-expanded') === 'true') { setOpen(false); toggle.focus(); }
  });

  // Enlace activo según la sección visible
  if ('IntersectionObserver' in window) {
    const navLinks = [...links.querySelectorAll('a[href^="#"]:not(.btn)')];
    const byId = new Map(navLinks.map((a) => [a.getAttribute('href').slice(1), a]));
    const io = new IntersectionObserver((entries) => {
      for (const e of entries) {
        if (!e.isIntersecting) continue;
        navLinks.forEach((a) => a.removeAttribute('aria-current'));
        byId.get(e.target.id)?.setAttribute('aria-current', 'true');
      }
    }, { rootMargin: '-45% 0px -50% 0px' });
    byId.forEach((_, id) => { const s = document.getElementById(id); if (s) io.observe(s); });
  }
}

/* ---------- Línea del roadmap que se dibuja con el scroll ---------- */
export function initTimelineProgress() {
  const tl = document.getElementById('timeline');
  if (!tl) return;
  const items = [...tl.querySelectorAll('.tl-item')];
  if (reducedMotion()) {
    tl.style.setProperty('--progress', '1');
    items.forEach((i) => i.classList.add('is-active'));
    return;
  }
  let ticking = false;
  const update = () => {
    ticking = false;
    const r = tl.getBoundingClientRect();
    const anchor = window.innerHeight * 0.62; // "cabeza lectora"
    const p = Math.min(1, Math.max(0, (anchor - r.top) / Math.max(1, r.height)));
    tl.style.setProperty('--progress', p.toFixed(4));
    for (const it of items) {
      const node = it.querySelector('.tl-node').getBoundingClientRect();
      it.classList.toggle('is-active', node.top + node.height / 2 < anchor);
    }
  };
  const onScroll = () => { if (!ticking) { ticking = true; requestAnimationFrame(update); } };
  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll, { passive: true });
  update();
}

/* ---------- Ripple en botones ---------- */
export function initRipples() {
  if (reducedMotion()) return;
  document.addEventListener('pointerdown', (e) => {
    const btn = e.target.closest('.btn');
    if (!btn || btn.disabled) return;
    const r = btn.getBoundingClientRect();
    const size = Math.max(r.width, r.height) * 2;
    const dot = el('span', { class: 'ripple' });
    dot.style.width = dot.style.height = `${size}px`;
    dot.style.left = `${e.clientX - r.left - size / 2}px`;
    dot.style.top = `${e.clientY - r.top - size / 2}px`;
    btn.append(dot);
    dot.addEventListener('animationend', () => dot.remove());
  });
}

/* ---------- Consola del hero que se escribe sola ---------- */
export async function typeConsole(target, lines) {
  if (!target) return;
  target.textContent = '';
  const caret = el('span', { class: 'caret' });

  if (reducedMotion()) {
    for (const ln of lines) target.append(renderLine(ln, ln.text), '\n');
    return;
  }

  target.append(caret);
  await sleep(500);
  for (const ln of lines) {
    const line = renderLine(ln, '');
    target.insertBefore(line, caret);
    const span = line.lastChild;
    if (ln.type === 'cmd') {
      for (const ch of ln.text) {
        span.textContent += ch;
        await sleep(28 + Math.random() * 55);
      }
      await sleep(320);
    } else {
      await sleep(ln.delay ?? 260);
      span.textContent = ln.text;
    }
    target.insertBefore(document.createTextNode('\n'), caret);
  }
}

function renderLine(ln, text) {
  const wrap = el('span');
  if (ln.type === 'cmd') wrap.append(el('span', { class: 'c-prompt' }, '$ '));
  wrap.append(el('span', { class: ln.type === 'ok' ? 'c-ok' : ln.type === 'dim' ? 'c-dim' : '' }, text));
  return wrap;
}

/** Escribe un texto carácter a carácter (terminal de bienvenida). */
export async function typeText(target, text, { speed = 18 } = {}) {
  target.textContent = '';
  if (reducedMotion()) { target.textContent = text; return; }
  target.classList.add('is-typing');
  const token = Symbol('typing');
  target._typing = token;
  for (let i = 0; i < text.length; i++) {
    if (target._typing !== token) return; // otro tecleo empezó
    target.textContent += text[i];
    const ch = text[i];
    await sleep(/[.,;:!?]/.test(ch) ? speed * 6 : speed);
  }
  target.classList.remove('is-typing');
}
