"""Pantalla con los trabajadores recomendados para una solicitud."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from solicitudes.models import EstadoSolicitud, Solicitud

from . import motor


@login_required
def ver(request, solicitud_id):
    solicitud = get_object_or_404(
        Solicitud.objects.select_related("cliente", "trabajador"), pk=solicitud_id
    )
    if not motor.puede_ver(solicitud, request.user):
        raise PermissionDenied

    recomendaciones = list(motor.listar(solicitud))
    # Las solicitudes creadas antes de esta fase no tienen recomendaciones:
    # se calculan la primera vez que alguien abre la pantalla.
    if not recomendaciones and solicitud.estado == EstadoSolicitud.PENDIENTE:
        recomendaciones = motor.recomendar(solicitud)

    return render(request, "recomendacion/recomendaciones.html", {
        "solicitud": solicitud,
        "recomendaciones": recomendaciones,
        "puede_regenerar": solicitud.estado == EstadoSolicitud.PENDIENTE,
    })


@require_POST
@login_required
def regenerar(request, solicitud_id):
    solicitud = get_object_or_404(Solicitud, pk=solicitud_id)
    if not motor.puede_ver(solicitud, request.user):
        raise PermissionDenied
    if solicitud.estado != EstadoSolicitud.PENDIENTE:
        messages.error(request, "Solo se recomiendan trabajadores para solicitudes pendientes.")
        return redirect("recomendacion:ver", solicitud_id=solicitud.id)

    motor.analizar_y_recomendar(solicitud)
    messages.success(request, "Recomendaciones actualizadas con los datos más recientes.")
    return redirect("recomendacion:ver", solicitud_id=solicitud.id)
