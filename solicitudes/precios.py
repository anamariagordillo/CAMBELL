"""Precios mínimos y rangos sugeridos configurables por categoría.

Toda la lógica que necesita la base de datos vive aquí: el formulario, la vista
y el panel de administración comparten estas funciones para que no haya dos
reglas distintas del mismo precio.
"""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _

from config.validadores import MONTO_MAX, MONTO_MIN_SOLICITUD, limpiar_monto

from .models import CategoriaServicio, PrecioCategoria


def _configuracion(categoria):
    if categoria not in CategoriaServicio.values:
        return None
    return PrecioCategoria.objects.filter(categoria=categoria, activo=True).first()


def minimo_para(categoria):
    """Mínimo vigente para la categoría; si no hay configuración, el general."""
    configuracion = _configuracion(categoria)
    return configuracion.precio_minimo if configuracion else MONTO_MIN_SOLICITUD


def rango_sugerido(categoria):
    """Par (desde, hasta) configurado, o None si la categoría no lo tiene."""
    configuracion = _configuracion(categoria)
    if not configuracion:
        return None
    return configuracion.sugerido_desde, configuracion.sugerido_hasta


def validar_precio(categoria, precio):
    """Normaliza y valida el precio usando el mínimo de su categoría."""
    if precio is None:
        return None
    minimo = minimo_para(categoria)
    try:
        return limpiar_monto(precio, minimo=minimo, maximo=MONTO_MAX, positivo=True)
    except ValidationError as error:
        etiqueta = CategoriaServicio(categoria).label if categoria in CategoriaServicio.values else "este servicio"
        if any("mínimo" in mensaje for mensaje in error.messages):
            raise ValidationError(
                _("Para %(categoria)s el precio mínimo es %(minimo)s.")
                % {"categoria": etiqueta, "minimo": formato_pesos(minimo)}
            ) from error
        raise


def precios_para_formulario():
    """Datos simples para el HTML y el JavaScript del formulario de solicitud."""
    configuraciones = {
        configuracion.categoria: configuracion
        for configuracion in PrecioCategoria.objects.filter(activo=True)
    }
    resultado = []
    for valor, etiqueta in CategoriaServicio.choices:
        configuracion = configuraciones.get(valor)
        minimo = configuracion.precio_minimo if configuracion else MONTO_MIN_SOLICITUD
        desde = configuracion.sugerido_desde if configuracion else None
        hasta = configuracion.sugerido_hasta if configuracion else None
        resultado.append({
            "categoria": valor,
            "etiqueta": etiqueta,
            "minimo": str(minimo),
            "desde": str(desde) if desde is not None else "",
            "hasta": str(hasta) if hasta is not None else "",
        })
    return resultado


def formato_pesos(valor):
    """Texto corto para mostrar un valor en el formulario."""
    if valor is None or valor == "":
        return ""
    numero = Decimal(str(valor))
    return f"${numero:,.0f}".replace(",", ".")
