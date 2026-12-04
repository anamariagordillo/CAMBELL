"""Pantallas de mensajería: chat de una solicitud y bandeja de notificaciones."""
import json

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from . import push, respuestas, servicios
from .servicios import ErrorMensajeria

POR_PAGINA = 10


# ------------------------------------------------------------------ Chat
@login_required
def chat(request, solicitud_id):
    """Conversación entre el cliente y el trabajador de una solicitud."""
    try:
        solicitud = servicios.buscar_solicitud(solicitud_id)
    except ErrorMensajeria:
        raise Http404("Solicitud no encontrada")

    if not servicios.puede_participar(solicitud, request.user):
        raise PermissionDenied

    if request.method == "POST":
        try:
            servicios.enviar_mensaje(solicitud, request.user, request.POST.get("contenido"))
            messages.success(request, "Mensaje enviado.")
        except ErrorMensajeria as error:
            messages.error(request, str(error))
        return redirect("mensajeria:chat", solicitud_id=solicitud_id)

    # Al abrir la conversación se marcan como leídos los mensajes recibidos.
    servicios.marcar_mensajes_leidos(solicitud, request.user)

    return render(request, "mensajeria/chat.html", {
        "solicitud": solicitud,
        "mensajes": servicios.listar_mensajes(solicitud),
        "respuestas_rapidas": respuestas.para(request.user),
    })


# ------------------------------------------------------------------ Notificaciones
@login_required
def notificaciones(request):
    tipo = request.GET.get("tipo") or "TODOS"
    if tipo not in dict(servicios.TIPOS_NOTIFICACION):
        tipo = "TODOS"

    lista = servicios.listar_notificaciones(request.user, tipo)
    pagina = Paginator(lista, POR_PAGINA).get_page(request.GET.get("pag"))

    return render(request, "mensajeria/notificaciones.html", {
        "notificaciones": pagina,
        "tipos": servicios.TIPOS_NOTIFICACION,
        "tipo_filtro": tipo,
        "total": pagina.paginator.count,
        "no_leidos": servicios.contar_no_leidas(request.user),
        "push_habilitado": push.habilitado() and push.web_configurada(),
        "push_vapid": settings.FCM_VAPID_PUBLIC_KEY,
        "firebase_config": settings.FIREBASE_WEB_CONFIG,
        "dispositivos": push.contar_dispositivos(request.user),
    })


@require_POST
@login_required
def marcar_leida(request, notificacion_id):
    if not servicios.marcar_leida(notificacion_id, request.user):
        messages.error(request, "No se encontró la notificación.")
    return redirect("mensajeria:notificaciones")


@require_POST
@login_required
def marcar_todas(request):
    servicios.marcar_todas_leidas(request.user)
    messages.success(request, "Todas las notificaciones quedaron marcadas como leídas.")
    return redirect("mensajeria:notificaciones")


@require_POST
@login_required
def eliminar(request, notificacion_id):
    if not servicios.eliminar_notificacion(notificacion_id, request.user):
        messages.error(request, "No se encontró la notificación.")
    return redirect("mensajeria:notificaciones")


# ------------------------------------------------------------------ Push (FCM)
@require_POST
@login_required
def registrar_push(request):
    """Registra el token FCM que envía el navegador o la app móvil."""
    token = (request.POST.get("token") or "").strip()
    if not token:
        return JsonResponse({"ok": False, "error": "Falta el token del dispositivo."}, status=400)
    if not push.token_valido(token):
        return JsonResponse({"ok": False, "error": "El token del dispositivo no es válido."}, status=400)

    total = push.registrar_token(request.user, token)
    return JsonResponse({"ok": True, "dispositivos": total})


@require_POST
@login_required
def desactivar_push(request):
    push.eliminar_tokens(request.user)
    messages.success(request, "Notificaciones push desactivadas en este dispositivo.")
    return redirect("mensajeria:notificaciones")


def firebase_sw(request):
    """Sirve el service worker de Firebase en la raíz del sitio.

    El service worker necesita estar en `/firebase-messaging-sw.js` para poder
    controlar todas las páginas. Su configuración es la misma app Web pública
    que usa la bandeja de notificaciones.
    """
    respuesta = render(
        request,
        "mensajeria/firebase-messaging-sw.js",
        {"firebase_config_json": json.dumps(settings.FIREBASE_WEB_CONFIG)},
        content_type="application/javascript",
    )
    respuesta["Cache-Control"] = "no-cache, no-store, must-revalidate"
    respuesta["Service-Worker-Allowed"] = "/"
    return respuesta
