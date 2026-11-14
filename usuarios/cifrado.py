"""Cifrado de archivos sensibles con AES-GCM (CifradoArchivosService.java).

Se usa la librería `cryptography`, que es gratuita y no depende de servicios en
la nube. El formato es el mismo de Java:

    base64( IV de 12 bytes + contenido cifrado + etiqueta de autenticación )

La clave AES de 128 bits se deriva de `CLAVE_CIFRADO` con SHA-256. GCM, además
de cifrar, detecta si el archivo fue alterado.
"""
import base64
import hashlib
import secrets
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from django.conf import settings

IV_LARGO = 12
TAG_LARGO = 16  # AES-GCM agrega 128 bits de autenticación al final


def _clave():
    """Deriva la clave de 16 bytes igual que CifradoArchivosService.java."""
    return hashlib.sha256(settings.CLAVE_CIFRADO.encode("utf-8")).digest()[:16]


def cifrar(contenido):
    """Recibe bytes y devuelve el texto base64 con el contenido cifrado."""
    iv = secrets.token_bytes(IV_LARGO)
    cifrado = AESGCM(_clave()).encrypt(iv, contenido, None)
    return base64.b64encode(iv + cifrado).decode("ascii")


def descifrar(contenido_base64):
    """Recibe el texto base64 y devuelve los bytes originales."""
    completo = base64.b64decode(contenido_base64)
    if len(completo) < IV_LARGO + TAG_LARGO:
        raise ValueError("El contenido cifrado está incompleto")
    iv = completo[:IV_LARGO]
    cifrado = completo[IV_LARGO:]
    return AESGCM(_clave()).decrypt(iv, cifrado, None)


def cifrar_archivo(ruta_origen, ruta_destino=None):
    """Cifra un archivo del disco y escribe el resultado como texto base64."""
    origen = Path(ruta_origen)
    destino = Path(ruta_destino) if ruta_destino else origen.with_suffix(origen.suffix + ".enc")
    destino.write_text(cifrar(origen.read_bytes()), encoding="ascii")
    return destino


def descifrar_archivo(ruta_cifrada):
    """Lee un archivo .enc del disco y devuelve sus bytes originales."""
    return descifrar(Path(ruta_cifrada).read_text(encoding="ascii"))
