"""Datos mínimos que debe tener una cuenta según su rol.

Las cuentas creadas con Google antes de este cambio solo guardaron nombre y
rol. Este módulo permite detectar qué les falta para llevarlas a completar sus
datos sin borrarlas ni romper nada.
"""
from .models import Rol

CAMPOS_ARCHIVO = ("foto_perfil", "documento", "selfie", "documento_legal")

CAMPOS_REQUERIDOS_POR_ROL = {
    Rol.CLIENTE: ("telefono", "localidad"),
    Rol.TRABAJADOR: (
        "telefono",
        "localidad",
        "oficio",
        "anios_experiencia",
        "cuenta_bancaria",
        "numero_documento",
        "foto_perfil",
        "documento",
        "selfie",
    ),
    Rol.ALIADO_COMERCIAL: (
        "razon_social",
        "nit",
        "tipo_aliado",
        "telefono",
        "direccion_negocio",
        "documento_legal",
    ),
}


def datos_faltantes(usuario):
    """Lista los campos obligatorios que le faltan a una cuenta según su rol."""
    faltantes = []
    for campo in CAMPOS_REQUERIDOS_POR_ROL.get(usuario.rol, ()):
        valor = getattr(usuario, campo, None)
        if campo in CAMPOS_ARCHIVO:
            if not (valor and getattr(valor, "name", "")):
                faltantes.append(campo)
        elif valor is None or valor == "":
            faltantes.append(campo)
    return faltantes


def es_cuenta_social(usuario):
    """True si la cuenta está vinculada a Google (u otro proveedor social)."""
    if not getattr(usuario, "pk", None):
        return False
    return usuario.socialaccount_set.exists()
