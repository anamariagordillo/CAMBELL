"""Reglas de negocio de las solicitudes (equivale a SolicitudService.java)."""
import logging
import secrets

from django.db import transaction
from django.utils import timezone

from usuarios.models import EstadoVerificacion, Rol

from .models import Calificacion, EstadoSolicitud, Solicitud
from .observadores import EventoSolicitud, TipoEvento, notificador

# Sin letras ni números que se confunden entre sí (0/O, 1/I).
CARACTERES_CODIGO = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

logger = logging.getLogger(__name__)


class ErrorSolicitud(Exception):
    """Un error de negocio, con un mensaje listo para mostrarle a la persona."""


def generar_codigo():
    """Código de 6 caracteres que el cliente le dicta al trabajador para cerrar el servicio."""
    return "".join(secrets.choice(CARACTERES_CODIGO) for _ in range(6))


def componer_zona(localidad, barrio):
    partes = [p.strip() for p in (barrio, localidad) if p and p.strip()]
    partes.append("Bogotá")
    return ", ".join(partes)


def _buscar(solicitud_id):
    try:
        return Solicitud.objects.select_related("cliente", "trabajador").get(pk=solicitud_id)
    except Solicitud.DoesNotExist:
        raise ErrorSolicitud("Solicitud no encontrada")


def exigir_trabajador_aprobado(trabajador, accion):
    if trabajador is None or trabajador.rol != Rol.TRABAJADOR:
        raise ErrorSolicitud(f"Solo un trabajador puede {accion} solicitudes.")
    if trabajador.estado_verificacion != EstadoVerificacion.APROBADO:
        raise ErrorSolicitud(f"Debes tener la verificación APROBADA para {accion} solicitudes.")


def crear_solicitud(cliente, **datos):
    """Crea una solicitud PENDIENTE con su código de finalización."""
    solicitud = Solicitud(cliente=cliente, **datos)
    solicitud.estado = EstadoSolicitud.PENDIENTE
    solicitud.codigo_finalizacion = generar_codigo()
    solicitud.fecha_creacion = timezone.now()
    if not (solicitud.zona or "").strip():
        solicitud.zona = componer_zona(solicitud.localidad, solicitud.barrio)
    solicitud.save()
    notificador.notificar(EventoSolicitud(TipoEvento.CREADA, solicitud))

    # Fase 2: se clasifica la urgencia y se guardan los 3 trabajadores recomendados.
    # Un fallo del motor no debe impedir que la solicitud quede creada.
    try:
        from recomendacion.motor import analizar_y_recomendar

        analizar_y_recomendar(solicitud)
    except Exception:  # pragma: no cover - se registra para no romper la creación
        logger.exception("No se pudo generar la recomendación de la solicitud #%s", solicitud.pk)

    return solicitud


@transaction.atomic
def aceptar(solicitud_id, trabajador):
    """Un trabajador aprobado toma la solicitud. Si dos la aceptan a la vez, solo gana uno."""
    exigir_trabajador_aprobado(trabajador, "aceptar")


    # Una sola operación en la base de datos: "si sigue pendiente y sin dueño, asígnala".
    afectadas = Solicitud.objects.filter(
        pk=solicitud_id, estado=EstadoSolicitud.PENDIENTE, trabajador__isnull=True
    ).update(estado=EstadoSolicitud.ACEPTADA, trabajador=trabajador)

    if afectadas == 0:
        if not Solicitud.objects.filter(pk=solicitud_id).exists():
            raise ErrorSolicitud("Solicitud no encontrada")
        raise ErrorSolicitud("Esta solicitud ya no está disponible.")

    solicitud = _buscar(solicitud_id)
    notificador.notificar(EventoSolicitud(TipoEvento.ACEPTADA, solicitud))
    return solicitud


def rechazar(solicitud_id, motivo, trabajador):
    """El trabajador descarta una solicitud pendiente; vuelve a quedar disponible."""
    exigir_trabajador_aprobado(trabajador, "rechazar")
    # Actualización condicional: si otra persona la aceptó mientras tanto, no se pisa.
    afectadas = Solicitud.objects.filter(
        pk=solicitud_id, estado=EstadoSolicitud.PENDIENTE
    ).update(motivo_rechazo=motivo or "", estado=EstadoSolicitud.PENDIENTE, trabajador=None)

    if afectadas == 0:
        if not Solicitud.objects.filter(pk=solicitud_id).exists():
            raise ErrorSolicitud("Solicitud no encontrada")
        raise ErrorSolicitud("Esta solicitud ya no está disponible.")

    solicitud = _buscar(solicitud_id)
    notificador.notificar(EventoSolicitud(TipoEvento.REASIGNADA, solicitud))
    return solicitud


def cancelar(solicitud_id, cliente):
    solicitud = _buscar(solicitud_id)
    if solicitud.cliente_id != cliente.id:
        raise ErrorSolicitud("Solo el cliente que creó la solicitud puede cancelarla.")

    # Solo cambia si sigue PENDIENTE: si un trabajador la aceptó a la vez,
    # la cancelación no le gana la carrera.
    afectadas = Solicitud.objects.filter(
        pk=solicitud_id, estado=EstadoSolicitud.PENDIENTE
    ).update(estado=EstadoSolicitud.CANCELADA)

    if afectadas == 0:
        raise ErrorSolicitud("Solo puedes cancelar solicitudes que aún no han sido aceptadas.")

    return _buscar(solicitud_id)


def liberar(solicitud_id, trabajador):
    """El trabajador suelta un trabajo que había aceptado; vuelve a estar disponible."""
    exigir_trabajador_aprobado(trabajador, "liberar")
    solicitud = _buscar(solicitud_id)
    if solicitud.trabajador_id != trabajador.id:
        raise ErrorSolicitud("Solo el trabajador asignado puede liberar este trabajo.")

    afectadas = Solicitud.objects.filter(
        pk=solicitud_id,
        estado=EstadoSolicitud.ACEPTADA,
        trabajador=trabajador,
    ).update(estado=EstadoSolicitud.PENDIENTE, trabajador=None)

    if afectadas == 0:
        raise ErrorSolicitud("Solo puedes liberar un trabajo que esté en curso.")

    solicitud = _buscar(solicitud_id)
    notificador.notificar(EventoSolicitud(TipoEvento.REASIGNADA, solicitud))
    return solicitud


def validar_codigo(solicitud_id, codigo):
    solicitud = _buscar(solicitud_id)
    return bool(solicitud.codigo_finalizacion) and (
        solicitud.codigo_finalizacion.upper() == (codigo or "").strip().upper()
    )


@transaction.atomic
def finalizar_con_evidencia(solicitud_id, evidencia):
    """Marca el trabajo como COMPLETADA y guarda la foto de evidencia."""
    try:
        # Se bloquea y se vuelve a comprobar el estado: si otro proceso la liberó
        # o la canceló mientras se subía la foto, no se completa por error.
        solicitud = Solicitud.objects.select_for_update().get(pk=solicitud_id)
    except Solicitud.DoesNotExist:
        raise ErrorSolicitud("Solicitud no encontrada")
    if solicitud.estado != EstadoSolicitud.ACEPTADA:
        raise ErrorSolicitud("Este trabajo ya no está en curso.")

    solicitud.evidencia = evidencia
    solicitud.estado = EstadoSolicitud.COMPLETADA
    solicitud.fecha_finalizacion = timezone.now()
    solicitud.save()
    notificador.notificar(EventoSolicitud(TipoEvento.COMPLETADA, solicitud))
    return solicitud


@transaction.atomic
def calificar(solicitud_id, calificacion, comentario, cliente):
    solicitud = _buscar(solicitud_id)
    if solicitud.estado != EstadoSolicitud.COMPLETADA:
        raise ErrorSolicitud("Solo puedes calificar servicios que ya estén completados.")
    if solicitud.cliente_id != cliente.id:
        raise ErrorSolicitud("Solo el cliente que solicitó el servicio puede calificarlo.")

    try:
        calificacion = int(calificacion)
    except (TypeError, ValueError):
        raise ErrorSolicitud("La calificación debe estar entre 1 y 5 estrellas.")
    if not (1 <= calificacion <= 5):
        raise ErrorSolicitud("La calificación debe estar entre 1 y 5 estrellas.")

    # Solo se guarda si la solicitud aún no tenía calificación: si dos envíos
    # llegan a la vez, solo el primero gana y el otro recibe el aviso.
    comentario = (comentario or "")[:500]
    afectadas = Solicitud.objects.filter(
        pk=solicitud_id, calificacion__isnull=True
    ).update(calificacion=calificacion, comentario=comentario)

    if afectadas == 0:
        raise ErrorSolicitud("Este servicio ya fue calificado.")

    solicitud = _buscar(solicitud_id)
    # Además de los campos de la solicitud, se guarda el modelo Calificacion
    # (la tabla ya existía, pero no se estaba usando).
    Calificacion.objects.update_or_create(
        solicitud=solicitud,
        defaults={"puntuacion": calificacion, "comentario": comentario},
    )
    notificador.notificar(EventoSolicitud(TipoEvento.CALIFICADA, solicitud))
    return solicitud


def listar_del_cliente(cliente, estado=None):
    """Las solicitudes del cliente, de la más reciente a la más antigua."""
    solicitudes = Solicitud.objects.filter(cliente=cliente).select_related(
        "trabajador", "metodo_pago"
    )
    if estado:
        solicitudes = solicitudes.filter(estado=estado)
    return solicitudes.order_by("-id")


def historial_del_cliente(cliente):
    """Todo lo que ya salió de 'pendiente': aceptadas, completadas y canceladas."""
    return (
        Solicitud.objects.filter(cliente=cliente)
        .exclude(estado=EstadoSolicitud.PENDIENTE)
        .select_related("trabajador")
        .order_by("-id")
    )