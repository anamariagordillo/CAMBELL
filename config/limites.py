"""Límites sencillos con la caché para acciones costosas (exportar, regenerar).

Con un solo proceso de Django la caché local basta. Si se despliegan varios
procesos, hay que configurar una caché compartida (ver SEGURIDAD.md).
"""
from django.core.cache import cache


def permitir(clave, maximo, segundos=60):
    """Cuenta una acción en la ventana actual. False si ya se superó el máximo."""
    if maximo <= 0:
        return True

    intentos = cache.get(clave, 0)
    if intentos >= maximo:
        return False
    cache.set(clave, intentos + 1, segundos)
    return True
