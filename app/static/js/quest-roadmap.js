// Roadmap en "modo misión": mismo horario, títulos y descripciones divertidos, estética 8-bit.
import { el, clean } from './utils.js';
import { sprite, pixelSnow } from './pixel.js';

const ICON_TO_SPRITE = {
  coffee: 'coffee', megaphone: 'star', puzzle: 'dice', flame: 'flame',
  trophy: 'trophy', door: 'gift', target: 'target',
};

const HEAD = {
  eyebrow: '02 / modo misión',
  title: 'Misiones del día',
  lead: 'Mismo horario, otro juego. Completa misiones y sube de nivel.',
};

/** Devuelve la acción que activa el modo misión en la sección #roadmap. */
export function questRoadmap(secret) {
  const quests = secret?.quests || {};
  const section = document.getElementById('roadmap');
  let saved = null; // estado original para poder volver

  const exit = () => {
    if (!saved) return;
    saved.restore.forEach((fn) => fn());
    saved.snow.stop();
    saved.extras.forEach((n) => n.remove());
    section.classList.remove('is-quest');
    saved = null;
  };

  const enter = () => {
    if (saved) { section.scrollIntoView(); return; }
    const restore = [];
    const setText = (node, text) => {
      const prev = node.textContent;
      node.textContent = text;
      restore.push(() => { node.textContent = prev; });
    };

    const head = section.querySelector('.section-head');
    setText(head.querySelector('.eyebrow'), HEAD.eyebrow);
    setText(head.querySelector('h2'), HEAD.title);
    setText(head.querySelector('.section-lead'), HEAD.lead);

    const extras = [];
    for (const li of section.querySelectorAll('.tl-item[data-id]')) {
      const q = quests[li.dataset.id];
      if (!q) continue;
      const content = li.querySelector('.tl-content');
      setText(content.querySelector('.tl-title'), q.title);

      for (const [cls, text] of [['tl-desc', q.description], ['tl-joke', `Recompensa: +${Number(q.xp) || 0} XP`]]) {
        const node = content.querySelector(`.${cls}`);
        if (node) setText(node, text);
        else if (clean(text)) { const n = el('p', { class: cls }, text); content.append(n); extras.push(n); }
      }

      const node = li.querySelector('.tl-node');
      const original = [...node.childNodes];
      const iconName = node.querySelector('use')?.getAttribute('href')?.replace('#i-', '');
      node.replaceChildren(sprite(ICON_TO_SPRITE[iconName] || 'tree'));
      restore.push(() => node.replaceChildren(...original));
    }

    const canvas = el('canvas', { class: 'quest-snow', 'aria-hidden': 'true' });
    const back = el('button', { type: 'button', class: 'egg-btn' }, 'Volver al modo serio');
    back.addEventListener('click', () => {
      exit();
      section.scrollIntoView();
    });
    const banner = el('div', { class: 'quest-banner', role: 'status' },
      sprite('tree'), el('p', {}, '★ Modo misión activo ★'), back);
    head.after(banner);
    section.prepend(canvas);
    extras.push(banner, canvas);

    section.classList.add('is-quest');
    const snow = pixelSnow(canvas);
    snow.start();
    saved = { restore, extras, snow };
    section.scrollIntoView();
  };

  return enter;
}
