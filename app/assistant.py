""" "Asistente IA" de bienvenida.

Genera el ``welcome_message`` de cada registro sin llamar a APIs externas:
plantillas por departamento y actividades, combinadas de forma determinista
con una semilla derivada del email (mismo email -> mismo mensaje).

``WelcomeGenerator`` es la interfaz: para sustituirlo por un LLM basta con
implementar otra clase con el mismo método ``generate`` y pasarla a
``create_app`` (o cambiar ``get_default_generator``).
"""

from __future__ import annotations

import hashlib
import random
from abc import ABC, abstractmethod
from typing import Protocol, runtime_checkable


@runtime_checkable
class RegistrationLike(Protocol):
    """Lo mínimo que necesita un generador de bienvenidas."""

    full_name: str
    email: str
    department: str
    attends_bbq: bool
    attends_paintball: bool
    plus_one: bool


class WelcomeGenerator(ABC):
    """Interfaz de los generadores de mensajes de bienvenida."""

    @abstractmethod
    def generate(self, reg: RegistrationLike) -> str:
        """Devuelve el mensaje de bienvenida para el registro dado."""


GREETINGS: tuple[str, ...] = (
    "¡Hola, {name}! Registro completado con éxito (código 201, nada de 500).",
    "¡Bienvenida/o a bordo, {name}! Tu inscripción ha pasado todos los tests.",
    "{name}, tu ticket de asistencia está abierto y, por una vez, con prioridad alta.",
    "¡Confirmado, {name}! Has hecho deploy en el GESEIN Fest 2026 sin romper nada.",
)

DEPARTMENT_LINES: dict[str, tuple[str, ...]] = {
    "tic": (
        "Desde TIC lo sabéis todo, así que no te contaremos la contraseña del wifi de invitados: ya la habrás adivinado.",
        "TIC en la casa: si algo falla el sábado, ya sabemos a quién mirar (con cariño).",
        "Como buen miembro de TIC, seguro que traes un cargador de repuesto. Y otro para quien lo olvide.",
        "TIC presente: el chalet ya se siente más seguro, aunque nadie haya leído la política de contraseñas.",
    ),
    "redes": (
        "Redes confirmado. Si algo no funciona ese día, ya sabemos que será DNS.",
        "Bienvenida/o, gente de Redes: hemos pedido al chalet buena cobertura. No prometemos nada.",
        "Redes en el evento: por fin podrás hacer ping a tus compañeros cara a cara. Latencia: cero.",
        "Desde Redes os tocará explicar la VPN en la BBQ. Hemos repartido tapones por si acaso.",
    ),
    "soporte-usuario": (
        "Soporte al Usuario a bordo: ese día nadie te preguntará si has probado a reiniciarlo. Promesa.",
        "Has cerrado tantos tickets este año que te mereces un día entero sin cola. Y con barbacoa.",
        "Soporte al Usuario confirmado. Si alguien se pierde en el chalet, te mandaremos un ticket. Es broma. O no.",
        "Tu paciencia ha tenido un uptime del 99,9 % este año. Hoy toca mantenimiento programado.",
    ),
    "soporte-vip": (
        "Soporte VIP confirmado. Tranquilidad: hemos dejado la impresora del CEO en la oficina.",
        "Del Soporte VIP esperamos lo de siempre: discreción, elegancia y saber dónde está todo.",
        "Soporte VIP en el evento: hoy el único cliente prioritario eres tú.",
        'Bienvenida/o, Soporte VIP. Si suena el móvil con un "no me va el correo", tienes permiso para no oírlo.',
    ),
    "sistemas": (
        "Sistemas confirmado. En tu máquina funciona; en el chalet, también. Lo hemos probado.",
        "Desde Sistemas os habéis ganado un día sin guardias. El pager se queda en casa.",
        "Sistemas en el evento: la parrilla será el único servidor que se calienta ese día.",
        "Bienvenida/o, Sistemas. Hoy el único parche que vas a aplicar es el de la camiseta del evento.",
    ),
    "coordinacion": (
        "Coordinación confirmado. Esta vez la reunión la organiza otro (bueno, vosotros, pero sin acta).",
        "Gracias por apuntarte, Coordinación: sin vosotros este evento sería un hilo de correo infinito.",
        "Coordinación en la casa: prometemos que nadie te pedirá un Excel ese día.",
        "Bienvenida/o, Coordinación. Hoy no hay orden del día, solo orden de llegada a la BBQ.",
    ),
    "otro": (
        "Departamento no catalogado, impacto incalculable. Nos alegra mucho tenerte.",
        "No sabemos exactamente en qué departamento encajas, y eso te convierte en el comodín del evento.",
        "Bienvenida/o. Tu departamento no sale en el organigrama, pero sí en la lista de la BBQ.",
    ),
}

PAINTBALL_YES: tuple[str, ...] = (
    "Te hemos apuntado al paintball: las gafas van en el kit, porque los ojos no tienen backup.",
    "Paintball confirmado. Recuerda: el fuego amigo no se reporta por ticket.",
    "Prepárate para el paintball: Redes y Sistemas ya están discutiendo quién tiene la culpa.",
)
PAINTBALL_NO: tuple[str, ...] = (
    "Sin paintball para ti: te reservamos un puesto de árbitro, que es poder sin manchas.",
    "Has esquivado el paintball antes de que empezara. Táctica de veterano.",
)
BBQ_YES: tuple[str, ...] = (
    "Te esperamos en la BBQ: la única parrilla que no se cae en producción.",
    "BBQ confirmada. El táper para las sobras viene en el kit de despedida; úsalo con responsabilidad.",
    "Tu plaza en la barbacoa está reservada con SLA de respuesta inmediata.",
)
BBQ_NO: tuple[str, ...] = (
    "No te quedas a la BBQ, pero si cambias de idea, la parrilla acepta peticiones en caliente.",
    "Sin BBQ esta vez. Nos quedamos con tu ración en la caché, por si acaso.",
)
PLUS_ONE: tuple[str, ...] = (
    "Y vienes con acompañante: alta redundancia, nos encanta.",
    "Traes acompañante: por fin alguien que confirme que el wifi funcionaba.",
)
SIGNOFFS: tuple[str, ...] = (
    "Nos vemos el 5 y 6 de diciembre. — El Asistente de Bienvenida (versión estable)",
    "Hasta el 5/12. logout --graceful. — Tu asistente de confianza",
    "Guarda la fecha en el calendario antes de que se te olvide como la contraseña. — El Asistente",
    "Te esperamos el 5 y 6 de diciembre. Sin VPN. — El Asistente de Bienvenida",
)


def _seed_from_email(email: str) -> int:
    digest = hashlib.sha256(email.strip().lower().encode("utf-8")).hexdigest()
    return int(digest[:16], 16)


def _first_name(full_name: str) -> str:
    parts = full_name.strip().split()
    return parts[0] if parts else full_name.strip()


class TemplateWelcomeGenerator(WelcomeGenerator):
    """Generador por plantillas, determinista con semilla del email."""

    def generate(self, reg: RegistrationLike) -> str:
        # Aleatoriedad determinista para variar el texto, no para cripto.
        rng = random.Random(_seed_from_email(reg.email))  # noqa: S311  # nosec B311
        name = _first_name(reg.full_name)
        dept_lines = DEPARTMENT_LINES.get(reg.department, DEPARTMENT_LINES["otro"])
        parts = [
            rng.choice(GREETINGS).format(name=name),
            rng.choice(dept_lines),
            rng.choice(PAINTBALL_YES if reg.attends_paintball else PAINTBALL_NO),
            rng.choice(BBQ_YES if reg.attends_bbq else BBQ_NO),
        ]
        if reg.plus_one:
            parts.append(rng.choice(PLUS_ONE))
        parts.append(rng.choice(SIGNOFFS))
        return " ".join(parts)


def get_default_generator() -> WelcomeGenerator:
    return TemplateWelcomeGenerator()
