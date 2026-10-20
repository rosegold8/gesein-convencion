# Especificación compartida · Convención GESEIN - SEIDOR 2026

Documento de referencia para todos los agentes. Si algo no está aquí, elige lo razonable y anótalo.

## Evento
- Nombre: **GESEIN Fest 2026 · Convención de fin de año** (alias interno: `deploy --final 2026`)
- Fecha: **sábado 5 y domingo 6 de diciembre de 2026** (días completos, sin horario), zona horaria Europe/Madrid
- Lugar: chalet a las afueras de Madrid. Dirección, coordenadas y fotos: **marcadores** (`{{DIRECCION}}`, etc.) que se rellenan después en `config/event.json`
- Público: toda la empresa. Departamentos: **TIC, Redes, Soporte al Usuario, Soporte VIP, Sistemas, Coordinación** (+ "Otro")

## Agenda borrador (horas como marcadores editables en config/event.json)
| Hora | Bloque | Nota de humor |
|---|---|---|
| 10:00 | Llegada, check-in y entrega del Kit de Primeros Auxilios | "Handshake inicial: SYN, SYN-ACK, café" |
| 10:30 | Bienvenida de Coordinación | "Prometemos que no es otra reunión que podría haber sido un correo" |
| 11:00 | Torneo de Paintball por departamentos | Redes vs Sistemas: "¿quién tiene la culpa ahora?" |
| 13:30 | Gran BBQ en el chalet | "Sistemas a la parrilla: por fin algo que no se cae en producción" |
| 15:30 | Juegos y retos (trivial IT, escape room "Ticket sin cerrar") | |
| 17:30 | Premios (MVP, "Ticket más absurdo del año", "Uptime humano") | |
| 18:30 | Cierre, foto de grupo y kit de despedida | "logout --graceful" |

## Kit de Primeros Auxilios (bolsa de bienvenida)
Cargador universal, cable USB-C, protector solar / ibuprofeno, tapones para los oídos (por si hablan de la VPN), pegatinas "¿Has probado a reiniciarlo?", botella reutilizable, gafas de paintball, tarjeta "Escalado a nivel 2: abrazo". Al final: kit de despedida (táper para sobras de BBQ, ibuprofeno, camiseta del evento).

## Tono y estilo
- Español, amigable, jocoso/sarcástico sin pasarse de profesional. Humor IT ligero (tickets, reinicios, VPN, "en mi máquina funciona", Soporte VIP y el CEO que no encuentra la impresora).
- Minimalista y formal. Tonos cálidos opacos: escarlata y variaciones.
  - `--scarlet-700: #8E1F1A` · `--scarlet-600: #A8322A` · `--scarlet-500: #C0392B` · `--scarlet-100: #F6E3DF`
  - Neutros cálidos: `--ink: #2A1F1D` · `--muted: #6B5B57` · `--paper: #FBF7F4` · `--line: #E8DCD6`
  - Tipografía: Inter (texto) + un serif sobrio para titulares (p. ej. "Fraunces" o Georgia).
- Claridad antes que decoración. Sin logos reales de empresas (GESEIN - SEIDOR es ficticia aquí).

## Arquitectura
- Backend: Python (Flask + Pydantic v2 para validación; gunicorn en producción), SQLite, sirve el frontend estático.
- Frontend: HTML + CSS + JS vanilla. Secciones: Hero + cuenta atrás al 5/12/2026, Registro, Roadmap de actividades, Mapa (Google Maps embed con marcador), Calendario (diciembre 2026 + botón "Añadir a calendario" .ics), Kit, FAQ.
- Fuente única de verdad de los datos editables: `config/event.json` (servido en `GET /api/event`).
- Tests: pytest (unitarios + integración con el test client de Flask).
- Docker: `docker compose up`, puerto anfitrión **10** → contenedor 8000. Volumen para la BD SQLite.

## Estructura de carpetas
```
gesein-convencion/
  app/            backend (main.py, db.py, schemas.py, ...)
  app/static/     frontend (index.html, css/, js/, img/)
  config/         event.json (marcadores editables)
  docs/           SPEC.md, planning-rrhh.md, invitacion-outlook.html
  tests/unit/  tests/integration/
  Dockerfile  docker-compose.yml  README.md
```

## Contrato de API (backend ⇄ frontend)
Base: Flask, Python 3.12, sirve `app/static/` en `/`. BD SQLite en `DATA_DIR` (env, por defecto `./data`), archivo `gesein.db`.

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/health` | `{"status":"ok"}` |
| GET | `/api/event` | Contenido de `config/event.json` (ruta configurable con env `EVENT_CONFIG`) |
| POST | `/api/registrations` | Alta. 201 con el registro + `welcome_message`; 409 si el email ya existe; 422 si la validación falla |
| GET | `/api/stats` | `{"total": n, "by_department": {"redes": n, ...}, "paintball": n, "bbq": n, "plus_ones": n}` (público, sin datos personales) |
| GET | `/api/calendar.ics` | Evento iCalendar descargable (5–6/12/2026, día completo) |
| GET | `/api/registrations` | Listado completo, solo con cabecera `X-Admin-Token` igual a env `ADMIN_TOKEN`; si `ADMIN_TOKEN` no está definido → 403 siempre |
| GET | `/admin` | Panel HTML de inscritos (login con `ADMIN_USER` / `ADMIN_PASSWORD` del `.env`; 404 si no están definidos). Filtros `q`, `dept` y `f` (`bbq`, `paintball`, `plus_one`, `board_game`); `/admin/export.csv` exporta con los mismos filtros |

Cuerpo de `POST /api/registrations`:
```json
{
  "full_name": "Ada Lovelace",          // 2-80 chars
  "email": "ada@gesein.example",         // email válido, único (case-insensitive)
  "department": "redes",                 // id de config/event.json → departments
  "attends_bbq": true,
  "attends_paintball": true,
  "dietary": "vegetariana",              // opcional, máx 200
  "tshirt_size": "M",                    // XS,S,M,L,XL,XXL
  "plus_one": false
}
```
Respuesta 201: los mismos campos + `id`, `created_at` (ISO) y `welcome_message` (string).

### "Asistente IA" de bienvenida
`app/assistant.py`: genera `welcome_message` personalizado y sarcástico según departamento, actividades elegidas y nombre, sin APIs externas (plantillas + combinación determinista con semilla del email). Diseñado como interfaz `WelcomeGenerator` para poder sustituirlo por un LLM en el futuro (documentado en README).
