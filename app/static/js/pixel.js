// Piezas 8-bit compartidas por el easter egg: sprites, nieve pixelada y sonido de moneda.
import { reducedMotion } from './utils.js';

/* ---------- Sprites 8x8 (un carácter por píxel, "." = transparente) ---------- */
const PALETTE = {
  G: '#3DDC6B', g: '#1E8A3C', Y: '#FFD23F', R: '#F2545B', W: '#FFFFFF',
  B: '#9A6334', O: '#FF9F1C', P: '#C3A6FF', k: '#0B1030',
};

const SPRITES = {
  tree: ['...YY...', '...GG...', '..GGgG..', '..GRGG..', '.GGgGYG.', 'GGRGGgGG', '...BB...', '...BB...'],
  gift: ['..Y..Y..', '...YY...', 'RRRYYRRR', 'RRRYYRRR', 'YYYYYYYY', 'RRRYYRRR', 'RRRYYRRR', 'RRRYYRRR'],
  target: ['..RRRR..', '.RWWWWR.', 'RWRRRRWR', 'RWRWWRWR', 'RWRWWRWR', 'RWRRRRWR', '.RWWWWR.', '..RRRR..'],
  flame: ['...O....', '..OO....', '..OOO.O.', '.OOYOOO.', '.OYYYOO.', 'OOYWYYOO', 'OOYYYYOO', '.OOOOOO.'],
  dice: ['WWWWWWW.', 'WkWWWkW.', 'WWWWWWW.', 'WWWkWWW.', 'WWWWWWW.', 'WkWWWkW.', 'WWWWWWW.', '........'],
  star: ['...YY...', '...YY...', 'YYYYYYYY', '.YYYYYY.', '..YYYY..', '.YYYYYY.', '.YY..YY.', 'YY....YY'],
  trophy: ['YYYYYYYY', 'YYYYYYYY', '.YYYYYY.', '..YYYY..', '...YY...', '...YY...', '..BBBB..', '.BBBBBB.'],
  note: ['..PPPPP.', '..P...P.', '..P...P.', '..P...P.', 'PPP.PPP.', 'PPP.PPP.', '........', '........'],
  coffee: ['..W.W...', '.W.W....', '........', 'WWWWWW..', 'WBBBBWWW', 'WBBBBW.W', 'WBBBBWWW', '.WWWW...'],
  heart: ['.RR.RR..', 'RRRRRRR.', 'RRRRRRR.', '.RRRRR..', '..RRR...', '...R....', '........', '........'],
};

/** SVG de un sprite 8x8 con píxeles nítidos. */
export function sprite(name, cls = 'px-sprite') {
  const ns = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(ns, 'svg');
  svg.setAttribute('viewBox', '0 0 8 8');
  svg.setAttribute('class', cls);
  svg.setAttribute('aria-hidden', 'true');
  svg.setAttribute('focusable', 'false');
  svg.setAttribute('shape-rendering', 'crispEdges');
  (SPRITES[name] || SPRITES.star).forEach((row, y) => {
    [...row].forEach((ch, x) => {
      if (ch === '.') return;
      const r = document.createElementNS(ns, 'rect');
      r.setAttribute('x', x); r.setAttribute('y', y);
      r.setAttribute('width', 1); r.setAttribute('height', 1);
      r.setAttribute('fill', PALETTE[ch]);
      svg.append(r);
    });
  });
  return svg;
}

/* ---------- Nieve pixelada en un <canvas> de baja resolución ---------- */
const SCALE = 4; // cada píxel del canvas se pinta como un bloque de 4x4

export function pixelSnow(canvas) {
  const ctx = canvas.getContext('2d');
  let flakes = [];
  let raf = 0;
  let w = 0;
  let h = 0;

  const resize = () => {
    const r = canvas.getBoundingClientRect();
    w = canvas.width = Math.max(1, Math.round(r.width / SCALE));
    h = canvas.height = Math.max(1, Math.round(r.height / SCALE));
    const count = Math.min(140, Math.round((w * h) / 90));
    flakes = Array.from({ length: count }, () => ({
      x: Math.random() * w, y: Math.random() * h,
      vy: 0.12 + Math.random() * 0.28, drift: Math.random() * Math.PI * 2,
      big: Math.random() < 0.18,
    }));
  };

  const draw = () => {
    ctx.clearRect(0, 0, w, h);
    for (const f of flakes) {
      ctx.fillStyle = f.big ? '#FFFFFF' : 'rgba(255,255,255,.7)';
      ctx.fillRect(Math.round(f.x), Math.round(f.y), f.big ? 2 : 1, f.big ? 2 : 1);
    }
  };

  const tick = () => {
    for (const f of flakes) {
      f.drift += 0.02;
      f.y += f.vy;
      f.x += Math.sin(f.drift) * 0.15;
      if (f.y > h) { f.y = -2; f.x = Math.random() * w; }
    }
    draw();
    raf = requestAnimationFrame(tick);
  };

  return {
    start() {
      resize();
      window.addEventListener('resize', resize, { passive: true });
      if (reducedMotion()) draw(); else if (!raf) tick();
    },
    stop() {
      cancelAnimationFrame(raf);
      raf = 0;
      window.removeEventListener('resize', resize);
    },
  };
}

/* ---------- Sonido de moneda (onda cuadrada, sin archivos) ---------- */
let audio = null;
export function coinSound() {
  try {
    audio ??= new (window.AudioContext || window.webkitAudioContext)();
    const t = audio.currentTime;
    const osc = audio.createOscillator();
    const gain = audio.createGain();
    osc.type = 'square';
    osc.frequency.setValueAtTime(988, t);         // Si5
    osc.frequency.setValueAtTime(1319, t + 0.08); // Mi6
    gain.gain.setValueAtTime(0.06, t);
    gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.45);
    osc.connect(gain).connect(audio.destination);
    osc.start(t);
    osc.stop(t + 0.46);
  } catch { /* sin audio: no pasa nada */ }
}
