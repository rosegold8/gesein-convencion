<div align="center">

# 🎉 GESEIN Fest 2026 · Convención de fin de año

**`deploy --final 2026`** — toda la empresa, fuera de la oficina, con la VPN desconectada.

[![CI/CD](https://github.com/rosegold8/gesein-convencion/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/rosegold8/gesein-convencion/actions/workflows/ci-cd.yml)
![Fecha](https://img.shields.io/badge/fecha-5%20y%206%20dic%202026-6D5BD0?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.12-2C84C8?style=flat-square&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-backend-2C84C8?style=flat-square&logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-BD-45D0BD?style=flat-square&logo=sqlite&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-compose-45D0BD?style=flat-square&logo=docker&logoColor=white)
![Puerto](https://img.shields.io/badge/puerto-10-0B1733?style=flat-square)

</div>

---

## 📅 El evento

| | |
|---|---|
| **Qué** | Convención de fin de año de GESEIN - SEIDOR |
| **Cuándo** | Sábado **5 y domingo 6 de diciembre de 2026** (Europe/Madrid) |
| **Dónde** | La Torre de Esteban Hambrán · 45920, Toledo |
| **Quién** | TIC, Redes, Soporte al Usuario, Soporte VIP, Sistemas y Coordinación |
| **Confirmación** | Hasta el **04/12/2026** en [`/#registro`](http://localhost:10/#registro) |

**El plan:** 🧠 dinámicas grupales por departamentos · 🎤 conferencia sobre el trato al usuario · 🎲 bingo de convención · 🔥 BBQ en el chalet · 🏆 premios (*Ticket más absurdo del año*, *Uptime humano*) y sorteo.

**🩹 Kit de Primeros Auxilios:** cargador, cable USB-C, ibuprofeno, tapones (por si sale el tema de la VPN), pegatinas *"¿Has probado a reiniciarlo?"* y la tarjeta *"Escalado a nivel 2: abrazo"*.

```console
gesein@hq:~$ sudo convocar --todos --empresa=GESEIN
[sudo] contraseña para coordinacion: ********
> Comprobando disponibilidad de Redes ............ OK (latencia: aceptable)
> Comprobando disponibilidad de Sistemas ......... OK (el servidor aguanta solo)
> Localizando la impresora del CEO ............... WARN: sigue sin aparecer
> Mezclando Redes y Sistemas en dinámicas ........ OK (por fin, una causa raíz)
> Encendiendo la BBQ ............................. OK (sin abrir incidencia)
deploy --final 2026 programado para 05/12/2026 ✔
gesein@hq:~$ logout --graceful
```

> 📨 La invitación para Outlook está en [`docs/invitacion-outlook.html`](docs/invitacion-outlook.html) · cómo enviarla: [`docs/COMO-ENVIAR-OUTLOOK.md`](docs/COMO-ENVIAR-OUTLOOK.md)

---

## 🖥️ La web

| Hero con cuenta atrás | Registro y estadísticas en vivo |
|---|---|
| ![Hero](docs/img/hero.png) | ![Registro](docs/img/registro.png) |

Una sola página en tema oscuro azul marino con la paleta de marca SEIDOR GESEIN (degradado violeta→azul y acentos turquesa), con:

- **Cuenta atrás** hasta el 5/12/2026 00:00 (Europe/Madrid), con dígitos animados.
- **Registro web** guardado en SQLite, con validación en cliente y servidor, control de duplicados y estadísticas públicas por departamento.
- **Asistente de bienvenida**: al registrarte genera un mensaje personalizado (y algo sarcástico) según tu departamento y actividades. Está detrás de la interfaz `WelcomeGenerator`, así que puede sustituirse por un LLM sin tocar la API.
- **Roadmap** de actividades que se dibuja al hacer scroll.
- **Ubicación** con Google Maps embebido.
- **Calendario** de diciembre, descarga `.ics` y enlace a Google Calendar.
- **Kit de Primeros Auxilios** y **FAQ**.
- Accesible (AA, foco visible, `aria-live`), responsive y respetuosa con `prefers-reduced-motion`.
- **Easter egg navideño**: 5 toques (o clics) rápidos al logo desbloquean el *Nivel 2*, un panel 8-bit con nieve pixelada, sonido de moneda y vibración que muestra las actividades reales y convierte el roadmap en misiones con XP. Su contenido está en `secret_level` de `event.json`.

Todo el contenido editable (dirección, vestimenta, horarios, agenda, kit, FAQ) vive en [`config/event.json`](config/event.json). Los marcadores `{{ASI}}` se muestran como "Por confirmar" hasta que se rellenan.

## 🚀 Arranque rápido

```bash
docker compose up -d --build
```

Abre <http://localhost:10>. La base de datos persiste en el volumen `gesein-data` y `config/` se monta en solo lectura, así que puedes editar `event.json` sin reconstruir.

### 🔐 Panel de inscritos

Copia [`.env.example`](.env.example) a `.env` y define `ADMIN_USER`, `ADMIN_PASSWORD` y `SECRET_KEY`; `docker compose` lo carga con `env_file` (el archivo no se sube a git ni entra en la imagen). Tras `docker compose up -d --build` el panel está en <http://localhost:10/admin>, sin enlace desde la web pública:

- Login con sesión (cookie `HttpOnly`, 8 h), comparación de credenciales en tiempo constante y CSRF en los formularios.
- Totales, búsqueda por nombre o email, filtro por departamento y por actividad.
- Exportación a CSV (`;` y BOM para Excel) respetando los filtros activos.
- Diseño adaptado a móvil: la tabla pasa a tarjetas.

Si `ADMIN_USER` o `ADMIN_PASSWORD` están vacíos, `/admin` responde 404. El listado JSON sigue disponible en `GET /api/registrations` con la cabecera `X-Admin-Token` si defines `ADMIN_TOKEN`.

### En local, sin Docker

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows  ·  source .venv/bin/activate en Linux/macOS
pip install -r requirements-dev.txt
flask --app app.main run --port 10 --debug
```

## 🧪 Tests

```bash
python -m pytest --cov=app
```

Pruebas **unitarias** (asistente, esquemas, repositorio, generador iCalendar) e **integración** (API completa con el test client de Flask). 79 tests.

Cada push a `main` pasa por un pipeline de GitHub Actions: lint y formato (ruff) → auditoría de seguridad (pip-audit, bandit) y tests → build de la imagen Docker → deploy en el Docker local mediante un runner self-hosted. Detalles y registro del runner en [docs/CI-CD.md](docs/CI-CD.md).

## 🔌 API

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/health` | Estado del servicio |
| GET | `/api/event` | Datos del evento (`config/event.json`) |
| POST | `/api/registrations` | Alta de participante (201 / 409 duplicado / 422 validación) |
| GET | `/api/stats` | Totales por departamento y actividad, sin datos personales |
| GET | `/api/calendar.ics` | Evento para añadir al calendario |
| GET | `/api/registrations` | Listado completo (requiere `X-Admin-Token`) |

Especificación OpenAPI (JSON) en <http://localhost:10/api/openapi.json>.

## 🗂️ Estructura

```
app/            Flask, SQLite, asistente de bienvenida, generador .ics
app/static/     Frontend (HTML, CSS, JavaScript vanilla)
config/         event.json: todo lo que se rellena después
docs/           Invitación Outlook, guía de envío, planning de RRHH, especificación
tests/          unit/ e integration/ (pytest)
```

## 📋 Para Coordinación y RRHH

- [`docs/planning-rrhh.md`](docs/planning-rrhh.md): cronograma, logística, presupuesto, comunicación, riesgos, encuesta y marcadores pendientes.
- [`docs/invitacion-outlook.html`](docs/invitacion-outlook.html) y [`docs/COMO-ENVIAR-OUTLOOK.md`](docs/COMO-ENVIAR-OUTLOOK.md).

---

<sub>GESEIN - SEIDOR es una empresa ficticia usada para este proyecto de portafolio. Hecho con Python, café y cero tickets abiertos.</sub>
