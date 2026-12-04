"""Respuestas rápidas del chat, separadas por rol.

No son plantillas configurables: son frases cortas y revisadas que se copian al
campo de texto para que la persona pueda editarlas antes de enviar. El servidor
sigue validando el contenido final con `limpiar_texto`.
"""
from usuarios.models import Rol

TEXTO_CLIENTE = [
    ("hora_llegada", "¿A qué hora llegas?"),
    ("foto_problema", "¿Puedes enviar una foto del problema?"),
    ("confirmado", "Confirmado"),
]

TEXTO_TRABAJADOR = [
    ("en_camino", "Ya estoy en camino"),
    ("confirmado", "Confirmado"),
    ("foto_problema", "¿Puedes enviar una foto del problema?"),
]

POR_ROL = {
    Rol.CLIENTE: TEXTO_CLIENTE,
    Rol.TRABAJADOR: TEXTO_TRABAJADOR,
}


def para(usuario):
    """Devuelve las opciones permitidas para el rol del usuario."""
    opciones = POR_ROL.get(getattr(usuario, "rol", None), ())
    return [{"clave": clave, "texto": texto} for clave, texto in opciones]
