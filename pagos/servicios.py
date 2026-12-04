"""Reglas de los métodos de pago del cliente (parte de PagoService.java).

Importante: del número de la tarjeta NUNCA se guarda el número completo ni el
CVV; solo la marca, los últimos 4 dígitos enmascarados (por ejemplo
"•••• 4242"), el titular y el vencimiento. El número y el CVV se usan
únicamente en memoria mientras se valida la petición.
"""
import re
import secrets

from django.core.exceptions import ValidationError
from django.utils import timezone

from config.validadores import (
    limpiar_cvv,
    limpiar_tarjeta,
    limpiar_texto,
    limpiar_titular_tarjeta,
    validar_vencimiento_tarjeta,
)

from .models import MetodoPago


class ErrorPago(Exception):
    """Un error de negocio, con un mensaje listo para mostrarle a la persona."""


def enmascarar(numero):
    """'4242 4242 4242 4242' -> '•••• 4242'. Si tiene 4 dígitos o menos, se deja igual."""
    limpio = re.sub(r"\D", "", numero or "")
    if len(limpio) <= 4:
        return limpio
    return "•••• " + limpio[-4:]


def es_tarjeta_vigente(mes, anio):
    """Una tarjeta sirve hasta el último día de su mes de vencimiento."""
    if mes is None or anio is None:
        return False
    if not (1 <= mes <= 12):
        return False
    hoy = timezone.localdate()
    return (anio, mes) >= (hoy.year, hoy.month)


def _buscar_del_cliente(metodo_id, cliente, accion):
    try:
        metodo = MetodoPago.objects.get(pk=metodo_id)
    except MetodoPago.DoesNotExist:
        raise ErrorPago("Método de pago no encontrado")
    if metodo.cliente_id != cliente.id:
        raise ErrorPago(f"No puedes {accion} un método de pago que no te pertenece.")
    return metodo


def _validar_titular(titular, es_tarjeta):
    titular = (titular or "").strip()
    if not titular:
        raise ErrorPago("El nombre del titular es obligatorio.")
    try:
        if es_tarjeta:
            return limpiar_titular_tarjeta(titular)
        return limpiar_texto(titular, maximo=100, minimo=2, permitir_saltos=False)
    except ValidationError as error:
        raise ErrorPago(" ".join(error.messages))


def _generar_token_pasarela():
    """Referencia simulada. No se deriva del número ni guarda datos de la tarjeta."""
    return "sim_" + secrets.token_urlsafe(24)


def registrar_metodo(
    cliente,
    tipo,
    titular,
    numero,
    mes_vencimiento=None,
    anio_vencimiento=None,
    cvv=None,
):
    """Registra un método de pago.

    Para tarjetas exige número válido (longitud y Luhn), vencimiento vigente y
    CVV. Para Nequi/efectivo solo guarda el titular y el número enmascarado.
    """
    if tipo not in MetodoPago.Tipo.values:
        raise ErrorPago("El tipo de método de pago no es válido.")

    es_tarjeta = tipo == MetodoPago.Tipo.TARJETA
    titular = _validar_titular(titular, es_tarjeta)

    if es_tarjeta:
        try:
            datos = limpiar_tarjeta(numero)
            if not cvv:
                raise ValidationError("El CVV de la tarjeta es obligatorio.")
            limpiar_cvv(cvv, datos["marca"])
            if mes_vencimiento is None or anio_vencimiento is None:
                raise ValidationError("Ingresa el vencimiento de la tarjeta (MM/AA).")
            mes_vencimiento, anio_vencimiento = validar_vencimiento_tarjeta(
                mes_vencimiento, anio_vencimiento
            )
        except ValidationError as error:
            raise ErrorPago(" ".join(error.messages))

        return MetodoPago.objects.create(
            cliente=cliente,
            tipo=tipo,
            titular=titular,
            numero_enmascarado=enmascarar(datos["numero"]),
            marca=datos["marca"],
            mes_vencimiento=mes_vencimiento,
            anio_vencimiento=anio_vencimiento,
            token_pasarela=_generar_token_pasarela(),
        )

    digitos = re.sub(r"\D", "", numero or "")
    if len(digitos) < 4:
        raise ErrorPago("Ingresa un número válido (mínimo 4 dígitos).")

    return MetodoPago.objects.create(
        cliente=cliente,
        tipo=tipo,
        titular=titular,
        numero_enmascarado=enmascarar(digitos),
        marca="",
        mes_vencimiento=None,
        anio_vencimiento=None,
        token_pasarela="",
    )


def editar_metodo(metodo_id, cliente, titular, mes_vencimiento=None, anio_vencimiento=None):
    metodo = _buscar_del_cliente(metodo_id, cliente, "editar")
    es_tarjeta = metodo.tipo == MetodoPago.Tipo.TARJETA
    metodo.titular = _validar_titular(titular, es_tarjeta)

    if es_tarjeta:
        try:
            metodo.mes_vencimiento, metodo.anio_vencimiento = validar_vencimiento_tarjeta(
                mes_vencimiento, anio_vencimiento
            )
        except ValidationError as error:
            raise ErrorPago(" ".join(error.messages))

    metodo.save()
    return metodo


def eliminar_metodo(metodo_id, cliente):
    metodo = _buscar_del_cliente(metodo_id, cliente, "eliminar")
    metodo.delete()


def listar_metodos(cliente):
    return MetodoPago.objects.filter(cliente=cliente).order_by("id")


def buscar_metodo_del_cliente(metodo_id, cliente):
    """El método si existe y es del cliente; si no, None (no revela si existe para otro)."""
    if not metodo_id:
        return None
    return MetodoPago.objects.filter(pk=metodo_id, cliente=cliente).first()
