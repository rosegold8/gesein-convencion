// Formulario de registro: validación en cliente, envío a POST /api/registrations y estados.
import { el, fetchJSON, clean } from './utils.js';
import { typeText } from './effects.js';

const SIZES = ['XS', 'S', 'M', 'L', 'XL', 'XXL'];
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
const FIELDS = ['full_name', 'email', 'department', 'tshirt_size', 'dietary'];

export function initForm({ departments = [], deadline = null, onRegistered = () => {} }) {
  const form = document.getElementById('reg-form');
  const submit = document.getElementById('reg-submit');
  const status = document.getElementById('form-status');
  const select = document.getElementById('f-dept');
  const deptHint = document.getElementById('h-dept');
  const diet = document.getElementById('f-diet');
  const dietCount = document.getElementById('diet-count');
  const sizesGroup = form.querySelector('.sizes');

  // Departamentos desde /api/event
  select.querySelectorAll('option:not([value=""])').forEach((o) => o.remove());
  for (const d of departments) select.append(el('option', { value: d.id }, d.name));
  const taglines = new Map(departments.map((d) => [d.id, d.tagline]));
  select.addEventListener('change', () => {
    deptHint.textContent = taglines.get(select.value) || '';
  });

  diet.addEventListener('input', () => { dietCount.textContent = String(diet.value.length); });

  // Plazo de confirmación
  if (deadline && Date.now() > deadline.getTime()) {
    form.classList.add('is-closed');
    form.querySelectorAll('input, select, textarea, button').forEach((n) => { n.disabled = true; });
    setStatus('El plazo de registro ha terminado: el formulario está en modo solo lectura. Escribe a Coordinación si es urgente.', 'error');
    return;
  }

  // Limpiar error al editar
  form.addEventListener('input', (e) => {
    const name = e.target.name;
    if (FIELDS.includes(name)) setFieldError(name, '');
  });

  let busy = false;

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (busy) return;

    const payload = readForm();
    const errors = validate(payload);
    FIELDS.forEach((f) => setFieldError(f, errors[f] || ''));
    const firstInvalid = FIELDS.find((f) => errors[f]);
    if (firstInvalid) {
      setStatus('Hay campos por revisar. Es como un ticket incompleto: no podemos procesarlo.', 'error');
      focusField(firstInvalid);
      return;
    }

    busy = true;
    setLoading(true);
    setStatus('Enviando… desplegando tu registro en producción.', '');

    let res;
    try {
      res = await fetchJSON('/api/registrations', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify(payload),
      });
    } catch {
      setStatus('No hemos podido contactar con el servidor. Revisa tu conexión (y sí, prueba a reiniciar el router).', 'error');
      setLoading(false);
      busy = false;
      return;
    }

    setLoading(false);
    busy = false;

    if (res.status === 201 || res.status === 200) {
      const data = res.data || {};
      setStatus(`¡Registro completado, ${firstName(payload.full_name)}! Nos vemos el 5 de diciembre.`, 'ok');
      showWelcome(data.full_name || payload.full_name, data.welcome_message);
      form.reset();
      dietCount.textContent = '0';
      deptHint.textContent = '';
      onRegistered(data);
    } else if (res.status === 409) {
      setFieldError('email', 'Este email ya tiene un registro.');
      setStatus('Ese email ya está registrado. ¿Has probado a no registrarte dos veces?', 'error');
      focusField('email');
    } else if (res.status === 422) {
      const fieldErrors = parse422(res.data);
      const names = Object.keys(fieldErrors);
      names.forEach((f) => setFieldError(f, fieldErrors[f]));
      setStatus('El servidor ha rechazado algunos datos. Revisa los campos marcados.', 'error');
      if (names.length) focusField(names[0]);
    } else {
      setStatus(`El servidor ha respondido con un error (${res.status}). Inténtalo de nuevo en un momento; ya hay alguien de Sistemas mirándolo.`, 'error');
    }
  });

  /* ---- helpers ---- */
  function readForm() {
    const fd = new FormData(form);
    const dietary = String(fd.get('dietary') || '').trim();
    const payload = {
      full_name: String(fd.get('full_name') || '').trim().replace(/\s+/g, ' '),
      email: String(fd.get('email') || '').trim().toLowerCase(),
      department: String(fd.get('department') || ''),
      attends_bbq: fd.get('attends_bbq') === 'on',
      attends_paintball: fd.get('attends_paintball') === 'on',
      dietary: dietary || null,
      tshirt_size: String(fd.get('tshirt_size') || ''),
      brings_board_game: fd.get('brings_board_game') === 'on',
    };
    // Campo opcional: si está vacío no se envía (el backend aplica su valor por defecto).
    if (!payload.dietary) delete payload.dietary;
    return payload;
  }

  function validate(p) {
    const err = {};
    if (p.full_name.length < 2) err.full_name = 'Escribe tu nombre (mínimo 2 caracteres).';
    else if (p.full_name.length > 80) err.full_name = 'Máximo 80 caracteres. No es un hash, es un nombre.';
    if (!p.email) err.email = 'Necesitamos tu email.';
    else if (!EMAIL_RE.test(p.email)) err.email = 'Ese email no parece válido. Revisa la @ y el dominio.';
    if (!p.department) err.department = 'Elige tu departamento.';
    else if (departments.length && !departments.some((d) => d.id === p.department)) err.department = 'Departamento no reconocido.';
    if (!SIZES.includes(p.tshirt_size)) err.tshirt_size = 'Elige una talla de camiseta.';
    if (p.dietary && p.dietary.length > 200) err.dietary = 'Máximo 200 caracteres.';
    return err;
  }

  function fieldNode(name) {
    return name === 'tshirt_size' ? sizesGroup : form.elements[name];
  }

  function setFieldError(name, msg) {
    const out = document.getElementById(`e-${name}`);
    const node = fieldNode(name);
    if (out) out.textContent = msg;
    if (node && node.setAttribute) {
      if (msg) node.setAttribute('aria-invalid', 'true');
      else node.removeAttribute('aria-invalid');
    }
  }

  function focusField(name) {
    const node = name === 'tshirt_size'
      ? (form.querySelector('input[name="tshirt_size"]:checked') || form.querySelector('input[name="tshirt_size"]'))
      : form.elements[name];
    node?.focus?.();
  }

  function setLoading(on) {
    submit.disabled = on;
    submit.classList.toggle('is-loading', on);
    submit.setAttribute('aria-busy', String(on));
    submit.querySelector('.btn-label').textContent = on ? 'Enviando…' : 'Registrarme';
  }

  function setStatus(msg, kind) {
    status.textContent = msg;
    status.classList.toggle('is-error', kind === 'error');
    status.classList.toggle('is-ok', kind === 'ok');
  }
}

/** Traduce el "detail" de Flask/Pydantic (422) a {campo: mensaje}. */
function parse422(data) {
  const out = {};
  const detail = data && data.detail;
  if (Array.isArray(detail)) {
    for (const d of detail) {
      const loc = Array.isArray(d.loc) ? d.loc : [];
      const field = [...loc].reverse().find((x) => FIELDS.includes(x));
      if (field && !out[field]) out[field] = humanize(field, d);
    }
  }
  return out;
}

function humanize(field, d) {
  const msgs = {
    full_name: 'El nombre debe tener entre 2 y 80 caracteres.',
    email: 'El servidor no acepta este email.',
    department: 'Departamento no válido.',
    tshirt_size: 'Talla no válida (XS, S, M, L, XL o XXL).',
    dietary: 'Máximo 200 caracteres.',
  };
  return msgs[field] || d.msg || 'Valor no válido.';
}

const firstName = (full) => (full || '').split(' ')[0] || '';

/** Tarjeta tipo terminal con el welcome_message del "asistente". */
function showWelcome(fullName, message) {
  const card = document.getElementById('welcome-card');
  const user = document.getElementById('welcome-user');
  const typed = document.getElementById('welcome-typed');
  const sr = document.getElementById('welcome-sr');
  const text = clean(message) || `Bienvenido/a, ${firstName(fullName)}. Tu registro está confirmado. Trae abrigo.`;

  user.textContent = `"${fullName}"`;
  card.hidden = false;
  card.classList.add('is-visible');
  card.classList.remove('pop');
  void card.offsetWidth; // reinicia la animación
  card.classList.add('pop');
  sr.textContent = `Mensaje del asistente: ${text}`;
  if (window.matchMedia('(max-width: 900px)').matches) {
    card.scrollIntoView({ behavior: 'smooth', block: 'center' });
  }
  typeText(typed, text, { speed: 16 });
}

