// Easter egg: 5 toques (o clics) rápidos al logo abren el "Nivel 2" en 8-bit navideño.
import { el, clean, reducedMotion } from './utils.js';
import { sprite, pixelSnow, coinSound, chiptune } from './pixel.js';

const TAPS_NEEDED = 5;
const MAX_GAP_MS = 700;     // tiempo máximo entre toques para que cuenten como seguidos
const STORE_KEY = 'gesein-egg-done';
const MUTE_KEY = 'gesein-egg-muted';
const FONTS_HREF = 'https://fonts.googleapis.com/css2?family=Press+Start+2P&family=VT323&display=swap';

/**
 * @param {object} secret  bloque `secret_level` de /api/event
 * @param {{ onRoadmap?: () => void }} [opts]  acción del botón "roadmap modo misión"
 */
export function initEasterEgg(secret, { onRoadmap } = {}) {
  const brand = document.querySelector('.brand');
  if (!brand || !secret || !Array.isArray(secret.missions)) return;

  let dialog = null;
  let taps = 0;
  let last = 0;

  brand.addEventListener('click', (e) => {
    const now = performance.now();
    taps = now - last > MAX_GAP_MS ? 1 : taps + 1;
    last = now;
    if (taps >= 3 && taps < TAPS_NEEDED) {
      // Pista sutil: el logo "tiembla" a partir del tercer toque.
      brand.classList.remove('egg-hint');
      void brand.offsetWidth;
      brand.classList.add('egg-hint');
    }
    if (taps < TAPS_NEEDED) return;
    e.preventDefault();
    taps = 0;
    dialog ??= buildDialog(secret, { onRoadmap, close: () => dialog.close() });
    activate(dialog);
  });
}

/* ---------- Activación: vibración, moneda, temblor y panel ---------- */
function activate(dialog) {
  loadPixelFonts();
  navigator.vibrate?.([40, 30, 40, 30, 120]);
  coinSound();
  if (!reducedMotion()) {
    const root = document.documentElement;
    root.classList.remove('egg-shake');
    void root.offsetWidth;
    root.classList.add('egg-shake');
    setTimeout(() => root.classList.remove('egg-shake'), 500);
  }
  document.documentElement.classList.add('egg-open');
  dialog.showModal();
  dialog._snow.start();
  if (!dialog._muted()) dialog._music.play(0.5); // después de la moneda
  dialog.querySelector('.egg-close').focus();
}

function loadPixelFonts() {
  if (document.querySelector(`link[href="${FONTS_HREF}"]`)) return;
  document.head.append(el('link', { rel: 'stylesheet', href: FONTS_HREF }));
}

/* ---------- Progreso y sonido guardados en el navegador (opcional) ---------- */
function readDone() {
  try { return new Set(JSON.parse(localStorage.getItem(STORE_KEY) || '[]')); } catch { return new Set(); }
}
function saveDone(done) {
  try { localStorage.setItem(STORE_KEY, JSON.stringify([...done])); } catch { /* modo privado */ }
}
function readMuted() {
  try { return localStorage.getItem(MUTE_KEY) === '1'; } catch { return false; }
}
function saveMuted(muted) {
  try { localStorage.setItem(MUTE_KEY, muted ? '1' : '0'); } catch { /* modo privado */ }
}

/* ---------- Construcción del panel ---------- */
function buildDialog(secret, { onRoadmap, close }) {
  const done = readDone();
  const missions = secret.missions;
  const scoreEl = el('b', {}, '000000');
  const totalXp = () => missions.reduce((sum, m, i) => sum + (done.has(i) ? Number(m.xp) || 0 : 0), 0);
  let shown = 0;
  const renderScore = (animate) => {
    const target = totalXp();
    if (!animate || reducedMotion()) { shown = target; scoreEl.textContent = String(target).padStart(6, '0'); return; }
    const from = shown;
    const t0 = performance.now();
    const step = (t) => {
      const k = Math.min(1, (t - t0) / 450);
      shown = Math.round(from + (target - from) * k);
      scoreEl.textContent = String(shown).padStart(6, '0');
      if (k < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  };

  const items = missions.map((m, i) => {
    const btn = el('button', { type: 'button', class: 'egg-mission', 'aria-pressed': String(done.has(i)) },
      el('span', { class: 'egg-mission-icon' }, sprite(m.sprite)),
      el('span', { class: 'egg-mission-text' },
        clean(m.time) ? el('span', { class: 'egg-mission-time' }, m.time) : null,
        el('span', { class: 'egg-mission-title' }, m.title || ''),
        clean(m.description) ? el('span', { class: 'egg-mission-desc' }, m.description) : null),
      el('span', { class: 'egg-mission-xp' }, `+${Number(m.xp) || 0} XP`));
    btn.addEventListener('click', () => {
      if (done.has(i)) done.delete(i); else { done.add(i); coinSound(); navigator.vibrate?.(25); }
      btn.setAttribute('aria-pressed', String(done.has(i)));
      saveDone(done);
      renderScore(true);
    });
    return el('li', {}, btn);
  });

  const canvas = el('canvas', { class: 'egg-snow', 'aria-hidden': 'true' });
  const closeBtn = el('button', { type: 'button', class: 'egg-close', 'aria-label': 'Cerrar el nivel secreto' }, '×');
  closeBtn.addEventListener('click', close);

  const music = chiptune();
  let muted = readMuted();
  const muteBtn = el('button', { type: 'button', class: 'egg-mute', 'aria-label': 'Música', 'aria-pressed': String(!muted) }, '♪');
  muteBtn.addEventListener('click', () => {
    muted = !muted;
    saveMuted(muted);
    muteBtn.setAttribute('aria-pressed', String(!muted));
    if (muted) music.stop(); else music.play();
  });

  const actions = [];
  if (onRoadmap) {
    const go = el('button', { type: 'button', class: 'egg-btn egg-btn-primary' }, '▶ Jugar roadmap');
    go.addEventListener('click', () => { close(); onRoadmap(); });
    actions.push(go);
  }

  const dialog = el('dialog', { class: 'egg', 'aria-labelledby': 'egg-title' },
    canvas,
    el('div', { class: 'egg-screen' },
      el('header', { class: 'egg-hud' },
        el('span', { class: 'egg-player' }, secret.player || 'P1'),
        el('span', { class: 'egg-lives', 'aria-label': '3 vidas' }, sprite('heart'), sprite('heart'), sprite('heart')),
        el('span', { class: 'egg-score' }, 'XP ', scoreEl),
        muteBtn,
        closeBtn),
      el('div', { class: 'egg-body' },
        el('div', { class: 'egg-tree' }, sprite('tree')),
        el('p', { class: 'egg-kicker' }, '★ ¡Truco activado! ★'),
        el('h2', { class: 'egg-title', id: 'egg-title' }, secret.title || 'Nivel 2'),
        clean(secret.subtitle) ? el('p', { class: 'egg-sub' }, secret.subtitle) : null,
        el('p', { class: 'egg-howto' }, 'Toca cada misión cuando la completes para sumar XP.'),
        el('ol', { class: 'egg-missions' }, items)),
      el('footer', { class: 'egg-actions' }, actions)));

  dialog._snow = pixelSnow(canvas);
  dialog._music = music;
  dialog._muted = () => muted;
  dialog.addEventListener('close', () => {
    dialog._snow.stop();
    music.stop();
    document.documentElement.classList.remove('egg-open');
    document.querySelector('.brand')?.focus();
  });

  renderScore(false);
  document.body.append(dialog);
  return dialog;
}
