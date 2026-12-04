"""Notificaciones push con Firebase Cloud Messaging (FcmService.java).

Son opcionales y están apagadas por defecto. Solo se envían si:

  - `FCM_HABILITADO=True` en `.env`, y
  - existe el archivo de credenciales indicado en `FCM_CREDENCIALES`, y
  - el paquete `firebase-admin` está instalado (ver requirements.txt).

Si falta cualquiera de las tres cosas, la función no hace nada y la bandeja de
notificaciones sigue funcionando normalmente.
"""
import logging
import re

from django.conf import settings

from .models import DispositivoNotificacion

logger = logging.getLogger(__name__)

# Se inicializa una sola vez por proceso.
_ESTADO = {"intentado": False, "app": None}

ETIQUETAS = {
    "ASIGNACION": "Solicitud compatible",
    "VERIFICACION": "Verificación",
    "ESTADO": "Estado del servicio",
    "CALIFICACION": "Calificación",
    "SUSCRIPCION": "Suscripción",
    "PAGO": "Pago",
    "DOCUMENTO": "Documento",
    "SEGURIDAD": "Seguridad",
    "MENSAJE": "Mensaje nuevo",
}


def habilitado():
    """True solo si el administrador configuró FCM y las credenciales."""
    return bool(settings.FCM_HABILITADO and settings.FCM_CREDENCIALES)


def web_configurada():
    """True si el navegador tiene todo lo necesario para obtener un token FCM."""
    config = settings.FIREBASE_WEB_CONFIG or {}
    obligatorias = ("apiKey", "projectId", "messagingSenderId", "appId")
    return bool(settings.FCM_VAPID_PUBLIC_KEY and all(config.get(k) for k in obligatorias))


def _aplicacion():
    """Inicializa firebase-admin de forma perezosa y tolerante a errores."""
    if _ESTADO["intentado"]:
        return _ESTADO["app"]
    _ESTADO["intentado"] = True

    try:
        import firebase_admin
        from firebase_admin import credentials
    except ImportError:
        logger.warning(
            "FCM está habilitado pero falta el paquete firebase-admin. "
            "Instálalo con: pip install firebase-admin"
        )
        return None

    try:
        # Si otra parte del proceso ya lo inicializó, se reutiliza.
        try:
            app = firebase_admin.get_app()
        except ValueError:
            app = firebase_admin.initialize_app(
                credentials.Certificate(settings.FCM_CREDENCIALES)
            )
        _ESTADO["app"] = app
        return app
    except Exception as error:
        logger.warning("No se pudo inicializar FCM: %s", error)
        return None


def etiqueta_tipo(tipo):
    return ETIQUETAS.get(tipo or "", "Cambell")


def _enviar_a_token(messaging, token, titulo, cuerpo, solicitud_id):
    datos = {"bandeja": "abrir"}
    if solicitud_id is not None:
        datos["solicitudId"] = str(solicitud_id)
    messaging.send(
        messaging.Message(
            token=token,
            notification=messaging.Notification(title=titulo, body=cuerpo[:200]),
            data=datos,
        )
    )


def enviar_push(usuario, notificacion):
    """Envía la notificación a todos los dispositivos del usuario. Devuelve cuántos."""
    if not habilitado() or usuario is None or usuario.pk is None:
        return 0
    if _aplicacion() is None:
        return 0

    from firebase_admin import messaging

    dispositivos = DispositivoNotificacion.objects.filter(usuario=usuario)
    enviados = 0
    titulo = etiqueta_tipo(notificacion.tipo)
    cuerpo = notificacion.mensaje or ""

    for dispositivo in dispositivos:
        token = (dispositivo.fcm_token or "").strip()
        if not token:
            continue
        try:
            _enviar_a_token(messaging, token, titulo, cuerpo, notificacion.solicitud_id)
            enviados += 1
        except Exception as error:
            # Un token vencido no debe romper la creación de la notificación.
            # No se escribe el token (ni un prefijo) en el log: es una credencial.
            logger.warning(
                "No se pudo enviar el push al dispositivo %s: %s",
                dispositivo.pk,
                error,
            )

    return enviados


# ------------------------------------------------------------------ Tokens
# Un token FCM tiene letras, números y unos pocos separadores; se limita el
# tamaño y el alfabeto para no guardar basura ni reventar la columna (500).
_TOKEN_VALIDO = re.compile(r"^[A-Za-z0-9_\-:.]+$")


def token_valido(token):
    token = (token or "").strip()
    return bool(token) and len(token) <= 500 and bool(_TOKEN_VALIDO.match(token))


def registrar_token(usuario, token):
    """Guarda el token del dispositivo si no estaba. Devuelve el total del usuario."""
    token = (token or "").strip()
    if not token_valido(token):
        return contar_dispositivos(usuario)

    # Un token es de un solo dispositivo: si otra cuenta lo había registrado,
    # se quita de allí para que no reciba notificaciones ajenas.
    DispositivoNotificacion.objects.filter(fcm_token=token).exclude(
        usuario=usuario
    ).delete()

    ya_estaba = DispositivoNotificacion.objects.filter(
        usuario=usuario, fcm_token=token
    ).exists()
    if not ya_estaba:
        # Se mantiene un máximo por cuenta y se descarta el más viejo al llegar
        # al tope, para que un usuario no pueda llenar la base de tokens.
        maximo = int(getattr(settings, "MAX_TOKENS_PUSH_POR_USUARIO", 10))
        while contar_dispositivos(usuario) >= maximo:
            viejo = DispositivoNotificacion.objects.filter(
                usuario=usuario
            ).order_by("fecha_registro", "id").first()
            if viejo is None:
                break
            viejo.delete()
        DispositivoNotificacion.objects.create(usuario=usuario, fcm_token=token)
    return contar_dispositivos(usuario)


def eliminar_tokens(usuario):
    """Desactiva el push borrando todos los tokens del usuario (como en Java)."""
    return DispositivoNotificacion.objects.filter(usuario=usuario).delete()[0]


def contar_dispositivos(usuario):
    return DispositivoNotificacion.objects.filter(usuario=usuario).count()
