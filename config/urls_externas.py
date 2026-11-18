"""Validación mínima de las URLs de servicios externos configuradas por entorno.

`urllib.request.urlopen` acepta cualquier esquema (incluido `file:`), así que una
variable de entorno mal escrita podría terminar leyendo archivos locales. Solo se
permiten `http` y `https` con un host.
"""
from urllib.parse import urlparse

ESQUEMAS_PERMITIDOS = {"http", "https"}


def validar_url_externa(url, nombre="servicio externo"):
    """Devuelve la URL limpia o lanza ValueError si el esquema no es seguro."""
    valor = (url or "").strip()
    partes = urlparse(valor)
    if partes.scheme.lower() not in ESQUEMAS_PERMITIDOS or not partes.netloc:
        raise ValueError(
            f"La URL de {nombre} debe usar http o https e incluir un host."
        )
    return valor
