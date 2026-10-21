# CI/CD

El workflow [`.github/workflows/ci-cd.yml`](../.github/workflows/ci-cd.yml) se ejecuta en cada
push y pull request a `main`. Las etapas van en cadena: si una falla, las siguientes no corren.

| Etapa | Dónde corre | Qué hace |
|---|---|---|
| 1 · Comprobación de código | GitHub (ubuntu) | `ruff check` (lint) y `ruff format --check` (formato) |
| 2 · Seguridad y tests | GitHub (ubuntu) | `pip-audit` (dependencias con CVEs), `bandit` (análisis estático), tests unitarios, de integración y cobertura |
| 3 · Build de la imagen | GitHub (ubuntu) | `docker build` y smoke test contra `/api/health` |
| 4 · Deploy | **Tu PC** (runner self-hosted) | Reconstruye la imagen y recrea el contenedor en `http://localhost:10`. Solo en push a `main`, nunca en pull requests |

## Comprobaciones en local

```powershell
.venv\Scripts\pip install -r requirements-dev.txt
.venv\Scripts\ruff check app tests ; .venv\Scripts\ruff format --check app tests
.venv\Scripts\pip-audit -r requirements.txt ; .venv\Scripts\bandit -c pyproject.toml -r app
.venv\Scripts\pytest
```

`ruff check --fix` y `ruff format` corrigen casi todo automáticamente.

## Registrar el runner en tu PC (una sola vez)

El deploy necesita un *self-hosted runner*: un pequeño programa de GitHub que corre en tu
Windows, recoge el job 4 y lo ejecuta contra tu Docker Desktop.

1. En GitHub abre el repo → **Settings → Actions → Runners → New self-hosted runner** y elige
   **Windows / x64**. Esa página muestra los comandos y un **token de registro** temporal (caduca
   en una hora). Ese token solo se usa en tu PC en el paso 3; no lo copies a ningún fichero del repo.
2. En PowerShell, crea la carpeta fuera de OneDrive y descarga el runner con los comandos de esa
   página (algo como):
   ```powershell
   mkdir C:\actions-runner ; cd C:\actions-runner
   # Invoke-WebRequest ... ; Expand-Archive ...   (copiar de la página de GitHub)
   ```
3. Configúralo con el token de la página:
   ```powershell
   .\config.cmd --url https://github.com/rosegold8/gesein-convencion --token <TOKEN_DE_LA_PAGINA>
   ```
   Acepta las etiquetas por defecto (`self-hosted, Windows, X64`); el workflow las usa.
4. Arráncalo:
   - **Sencillo:** `.\run.cmd` y deja la ventana abierta mientras quieras que haga deploys.
   - **Como servicio:** responde `Y` a "run as service" en el paso 3 e indica **tu usuario de
     Windows** (no `NT AUTHORITY\NETWORK SERVICE`), que debe estar en el grupo `docker-users`.
     Activa en Docker Desktop "Start Docker Desktop when you sign in".
5. Comprueba que el runner aparece como **Idle** en Settings → Actions → Runners.

## Secretos y variables

- **No hace falta ningún token personal.** GitHub da a cada ejecución un `GITHUB_TOKEN` automático
  de solo lectura, y el runner usa sus propias credenciales, que guarda en `C:\actions-runner`.
- Las credenciales del panel (`ADMIN_USER`, `ADMIN_PASSWORD`, `SECRET_KEY`, `ADMIN_TOKEN`) siguen
  en el `.env` de tu carpeta, que no se sube a git. El deploy lo lee de ahí.
- Si algún día hace falta un secreto en el workflow, se crea en **Settings → Secrets and
  variables → Actions → New repository secret** y se usa como `${{ secrets.NOMBRE }}`.
- Variable opcional `DEPLOY_DIR` (pestaña *Variables* de esa misma pantalla): la carpeta del PC con
  `.env`, `data/` y `config/`. Por defecto `D:\ProyectosRS\gesein-convencion`.

## Datos

El deploy hace `docker compose up -d` usando `data/` de `DEPLOY_DIR`, así que la base de datos
(`data\gesein.db`) se conserva entre despliegues. **No uses nunca `docker compose down -v`.**
