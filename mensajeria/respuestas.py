"""Respuestas rápidas del chat, separadas por rol.

No son plantillas configurables: son frases cortas y revisadas que se copian al
campo de texto para que la persona pueda editarlas antes de enviar. El servidor
sigue validando el contenido final con `limpiar_texto`.
"""
from usuarios.models import Rol

TEXTO_CLIENTE = [
    ("hola_cliente", "Hola, ¿todavía puedes ayudarme con este servicio?"),
    ("horario_cliente", "¿A qué hora te quedaría conveniente llegar?"),
    ("direccion_cliente", "Te confirmo la dirección exacta en este chat."),
    ("gracias_cliente", "Gracias, quedo atento."),
]

TEXTO_TRABAJADOR = [
    ("hola_trabajador", "Hola, puedo ayudarte con este servicio."),
    ("horario_trabajador", "¿A qué hora te conviene que llegue?"),
    ("camino_trabajador", "Estoy en camino hacia tu zona."),
    ("llegue_trabajador", "Llegué al barrio, ¿me confirmas la dirección exacta?"),
]

POR_ROL = {
    Rol.CLIENTE: TEXTO_CLIENTE,
    Rol.TRABAJADOR: TEXTO_TRABAJADOR,
}


def para(usuario):
    """Devuelve las opciones permitidas para el rol del usuario."""
    opciones = POR_ROL.get(getattr(usuario, "rol", None), ())
    return [{"clave": clave, "texto": texto} for clave, texto in opciones]
