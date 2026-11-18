"""Politica de contrasenas de Cambell.

Entre 10 y 64 caracteres, con al menos una minuscula, una mayuscula, un numero
y un simbolo. No se permiten espacios (ni al inicio ni al final).
Se deja en un solo archivo para que el registro, el cambio y la recuperacion
usen exactamente la misma regla.
"""
import re

from config.validadores import limpiar_password

# El patron se usa tanto en Python (re.match) como en los formularios de Django.
PATRON_PASSWORD = (
    r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z0-9\s])\S{10,64}$"
)
_PATRON_COMPILADO = re.compile(PATRON_PASSWORD)

MSG_PASSWORD = (
    "La contraseña debe tener entre 10 y 64 caracteres, "
    "con al menos una mayúscula, una minúscula, un número y un símbolo."
)


def cumple_politica(password):
    """Devuelve True si la contrasena cumple la politica vigente."""
    return bool(password and _PATRON_COMPILADO.match(password))


def validar_password(password):
    """Aplica la politica propia y tambien las reglas comunes de Django."""
    limpiar_password(password)
