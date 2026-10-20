# Cómo enviar la invitación desde Outlook

Archivo: `docs/invitacion-outlook.html`

## 1. Rellenar los marcadores

Abre el HTML con un editor de texto (Bloc de notas, VS Code) y usa **Buscar y reemplazar**:

| Marcador | Qué poner | Ejemplo |
|---|---|---|
| `{{DIRECCION}}` | Dirección completa del chalet | Camino del Pinar 12, 28290 Las Rozas (Madrid) |
| `{{VESTIMENTA}}` | Indicación de ropa | Ropa cómoda que se pueda manchar y calzado deportivo |
| `{{URL_REGISTRO}}` | URL del formulario de registro (aparece **3 veces**: botón de Outlook, botón HTML y enlace de texto) | `http://localhost:10/#registro` (por defecto) |

Usa "Reemplazar todo" para no dejarte ninguna aparición. Antes de enviarlo a toda la empresa, `localhost` debe cambiarse por la dirección real del servidor: `localhost` solo funciona en el equipo donde corre la app.

**Asunto sugerido:** `[GESEIN Fest 2026] sudo convocar --todos: sábado 5 de diciembre`
El preheader (texto de vista previa) ya va incluido en el HTML.

## 2. Outlook clásico (escritorio, Windows)

1. **Nuevo correo**. Comprueba que el formato es HTML: pestaña *Formato de texto* > **HTML**.
2. Haz clic en el cuerpo del mensaje.
3. Pestaña **Insertar** > **Adjuntar archivo** > **Buscar en este equipo...**
4. Selecciona `invitacion-outlook.html`, despliega la flecha del botón **Insertar** y elige **Insertar como texto**.
5. El diseño aparece renderizado en el cuerpo. Escribe asunto y destinatarios.

> Si no aparece "Adjuntar archivo" en Insertar, añade el comando desde *Archivo > Opciones > Personalizar cinta de opciones* o usa la opción del apartado 3.

## 3. Outlook web / nuevo Outlook

El nuevo Outlook no tiene "Insertar como texto". Alternativa:

1. Abre `invitacion-outlook.html` con doble clic en el navegador (Edge o Chrome).
2. Selecciona todo con **Ctrl + A** y copia con **Ctrl + C**.
3. En Outlook, crea un mensaje nuevo, haz clic en el cuerpo y pega con **Ctrl + V**.

Puede perder algún detalle (márgenes del fondo, el botón sale como enlace con fondo). Revisa la prueba antes de enviarlo.

## 4. Envíate una prueba primero

- Envíatela a ti y a una o dos personas con clientes distintos (Outlook escritorio, Outlook web, móvil).
- Comprueba: que no queda ningún `{{...}}`, que el botón **Registrarme** abre la URL correcta, y que la fecha límite (01/11/2026) es correcta.
- Para envíos masivos usa **CCO** o una lista de distribución, no 200 direcciones en "Para".

Y si alguien pregunta si es phishing: el pie ya lo responde.
