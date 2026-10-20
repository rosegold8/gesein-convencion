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
const getAudio = () => {
  audio ??= new (window.AudioContext || window.webkitAudioContext)();
  if (audio.state === 'suspended') audio.resume();
  return audio;
};

export function coinSound() {
  try {
    getAudio();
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

/* ---------- Música chiptune: «Jingle Bells» (dominio público) ---------- */
const NOTE = {
  C3: 130.81, D3: 146.83, F3: 174.61, G3: 196.0,
  C5: 523.25, D5: 587.33, E5: 659.25, F5: 698.46, G5: 783.99,
};
const BPM = 150;
// [nota, tiempos]
const VERSE_A = [
  ['E5', 1], ['E5', 1], ['E5', 2], ['E5', 1], ['E5', 1], ['E5', 2],
  ['E5', 1], ['G5', 1], ['C5', 1.5], ['D5', 0.5], ['E5', 4],
  ['F5', 1], ['F5', 1], ['F5', 1.5], ['F5', 0.5], ['F5', 1], ['E5', 1], ['E5', 1], ['E5', 0.5], ['E5', 0.5],
];
const MELODY = [
  ...VERSE_A,
  ['E5', 1], ['D5', 1], ['D5', 1], ['E5', 1], ['D5', 2], ['G5', 2],
  ...VERSE_A,
  ['G5', 1], ['G5', 1], ['F5', 1], ['D5', 1], ['C5', 4],
];
// Bajo "oom-pah": raíz y quinta en cada compás de 4 tiempos.
const BASS = ['C', 'C', 'C', 'C', 'F', 'C', 'G', 'G', 'C', 'C', 'C', 'C', 'F', 'C', 'G', 'C'];
const CHORD = { C: ['C3', 'G3'], F: ['F3', 'C3'], G: ['G3', 'D3'] };

function tone(ctx, out, type, freq, t, dur, vol) {
  const osc = ctx.createOscillator();
  const g = ctx.createGain();
  osc.type = type;
  osc.frequency.setValueAtTime(freq, t);
  g.gain.setValueAtTime(vol, t);
  g.gain.setValueAtTime(vol, t + dur * 0.7);
  g.gain.linearRampToValueAtTime(0.0001, t + dur * 0.95);
  osc.connect(g).connect(out);
  osc.start(t);
  osc.stop(t + dur);
}

function bell(ctx, out, noise, t) {
  const src = ctx.createBufferSource();
  src.buffer = noise;
  const hp = ctx.createBiquadFilter();
  hp.type = 'highpass';
  hp.frequency.value = 7000;
  const g = ctx.createGain();
  g.gain.setValueAtTime(0.05, t);
  g.gain.exponentialRampToValueAtTime(0.0001, t + 0.08);
  src.connect(hp).connect(g).connect(out);
  src.start(t);
  src.stop(t + 0.09);
}

/** Villancico 8-bit en bucle: onda cuadrada (melodía), triangular (bajo) y cascabeles de ruido. */
export function chiptune() {
  let master = null;
  let timer = 0;
  let noise = null;

  const scheduleLoop = (ctx, start) => {
    const beat = 60 / BPM;
    let t = start;
    for (const [n, beats] of MELODY) {
      tone(ctx, master, 'square', NOTE[n], t, beats * beat, 0.05);
      t += beats * beat;
    }
    if (!noise) {
      noise = ctx.createBuffer(1, Math.round(ctx.sampleRate * 0.1), ctx.sampleRate);
      const data = noise.getChannelData(0);
      for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
    }
    BASS.forEach((chord, bar) => {
      const [root, fifth] = CHORD[chord];
      const b0 = start + bar * 4 * beat;
      tone(ctx, master, 'triangle', NOTE[root], b0, beat * 1.8, 0.12);
      tone(ctx, master, 'triangle', NOTE[fifth], b0 + 2 * beat, beat * 1.8, 0.12);
      for (let k = 0; k < 4; k++) bell(ctx, master, noise, b0 + (k + 0.5) * beat);
    });
    return t; // fin del bucle
  };

  const stop = () => {
    clearTimeout(timer);
    timer = 0;
    if (!master) return;
    const m = master;
    master = null;
    try {
      const now = audio.currentTime;
      m.gain.setValueAtTime(m.gain.value, now);
      m.gain.linearRampToValueAtTime(0, now + 0.15);
      setTimeout(() => m.disconnect(), 250);
    } catch { /* nada que parar */ }
  };

  const play = (delay = 0) => {
    if (master) return;
    try {
      const ctx = getAudio();
      master = ctx.createGain();
      master.gain.value = 0.8;
      master.connect(ctx.destination);
      const loop = (start) => {
        if (!master) return;
        const end = scheduleLoop(ctx, start);
        // Programa la siguiente vuelta un segundo antes de que acabe esta.
        timer = setTimeout(() => loop(end), Math.max(0, (end - ctx.currentTime - 1) * 1000));
      };
      loop(ctx.currentTime + delay);
    } catch { master = null; }
  };

  return { play, stop };
}
