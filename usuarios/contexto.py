"""Datos que necesita la barra de navegación en todas las páginas.

Equivale a fragments/layout.html + GlobalModelAttributes.java. Los enlaces se definen por
nombre de URL; si la pantalla todavía no existe (se construye en una fase posterior), el
enlace simplemente no aparece. Así la barra se completa sola al avanzar las fases.
"""
from django.conf import settings
from django.urls import NoReverseMatch, reverse

from .models import EstadoVerificacion, Rol

NAV_ADMIN = [
    ("Verificaciones", "panel_admin:verificaciones"),
    ("Usuarios", "panel_admin:usuarios"),
    ("Reportes", "panel_admin:reportes"),
    ("Reembolsos", "panel_admin:reembolsos"),
    ("Anuncios", "panel_admin:anuncios"),
    ("Estadísticas", "panel_admin:estadisticas"),
    ("Gestión", "admin:index"),
]

# Enlaces visibles en la barra superior del trabajador. El resto de enlaces
# de trabajador viven en una sección aparte del menú de cuenta.
NAV_TRABAJADOR_PRINCIPAL = [
    ("Disponibles", "solicitudes:disponibles"),
    ("Mis trabajos", "solicitudes:mis_trabajos"),
    ("Historial", "solicitudes:historial_trabajos"),
    ("Notificaciones", "mensajeria:notificaciones"),
]
NAV_TRABAJADOR_APROBADO = NAV_TRABAJADOR_PRINCIPAL + [
    ("Mis ingresos", "pagos:ingresos"),
    ("Mi cobertura", "usuarios:cobertura"),
    ("Mi suscripción", "pagos:suscripcion"),
]
NAV_TRABAJADOR_SIN_APROBAR = [
    ("Notificaciones", "mensajeria:notificaciones"),
]

NAV_CLIENTE_PRINCIPAL = [
    ("Mis solicitudes", "solicitudes:mis_solicitudes"),
    ("Historial", "solicitudes:historial_cliente"),
    ("Métodos de pago", "pagos:metodos"),
    ("Historial de pagos", "pagos:historial"),
    ("Notificaciones", "mensajeria:notificaciones"),
]
NAV_CLIENTE = [("Nueva solicitud", "solicitudes:nueva")] + NAV_CLIENTE_PRINCIPAL
NAV_ALIADO = [
    ("Mis anuncios", "anuncios:mios"),
    ("Notificaciones", "mensajeria:notificaciones"),
]

# Enlaces de cuenta compartidos por todos los roles autenticados.
MENU_CUENTA = [
    ("Ver perfil", "usuarios:perfil"),
    ("Cambiar mis datos", "usuarios:editar_perfil"),
    ("Cambiar contraseña", "usuarios:cambiar_password"),
]
# Premium solo se ofrece al trabajador; nunca a cliente, aliado ni administrador.
MENU_PREMIUM_TRABAJADOR = [
    ("Hazte premium", "pagos:suscripcion"),
]
MENU_TRABAJADOR = [
    ("Mis ingresos", "pagos:ingresos"),
    ("Mi cobertura", "usuarios:cobertura"),
    ("Mi suscripción", "pagos:suscripcion"),
]


def _resolver(items, vista_actual):
    resueltos = []
    for etiqueta, nombre in items:
        try:
            url = reverse(nombre)
        except NoReverseMatch:
            continue
        resueltos.append(
            {"etiqueta": etiqueta, "url": url, "nombre": nombre, "activo": nombre == vista_actual}
        )
    return resueltos


def _primero(items, vista_actual):
    resueltos = _resolver(items, vista_actual)
    return resueltos[0] if resueltos else None


def navegacion(request):
    usuario = getattr(request, "user", None)
    if usuario is None or not usuario.is_authenticated:
        return {}

    coincidencia = getattr(request, "resolver_match", None)
    vista = coincidencia.view_name if coincidencia else ""
    rol = usuario.rol

    if rol == Rol.ADMINISTRADOR:
        items = NAV_ADMIN
        principal = []
        inferior = []
        admin = NAV_ADMIN
    elif rol == Rol.TRABAJADOR:
        aprobado = usuario.estado_verificacion == EstadoVerificacion.APROBADO
        if aprobado:
            items = NAV_TRABAJADOR_APROBADO
            principal = NAV_TRABAJADOR_PRINCIPAL
        else:
            items = NAV_TRABAJADOR_SIN_APROBAR
            principal = list(NAV_TRABAJADOR_SIN_APROBAR)
            # Se ofrece subir documentos cuando el intento fue rechazado o cuando
            # la cuenta se creó por Google y todavía no tiene documento.
            if usuario.estado_verificacion == EstadoVerificacion.RECHAZADO or not usuario.documento:
                reintentar = [("Reintentar verificación", "verificacion:reintentar")]
                items = reintentar + items
                principal = reintentar + principal
        inferior = principal
        admin = []
    elif rol == Rol.CLIENTE:
        items = NAV_CLIENTE
        principal = NAV_CLIENTE_PRINCIPAL
        inferior = []
        admin = []
    else:
        items = NAV_ALIADO
        principal = NAV_ALIADO
        inferior = []
        admin = []

    es_trabajador = rol == Rol.TRABAJADOR
    return {
        # Compatibilidad con plantillas/tests anteriores: navegación completa del rol.
        "nav_items": _resolver(items, vista),
        # Barra superior, barra inferior móvil y barra lateral del administrador.
        "nav_principal": _resolver(principal, vista),
        "nav_inferior": _resolver(inferior, vista),
        "admin_nav_items": _resolver(admin, vista),
        "nueva_solicitud": _primero(
            [("Nueva solicitud", "solicitudes:nueva")], vista
        ) if rol == Rol.CLIENTE else None,
        # Menú de cuenta único (sin enlaces premium salvo trabajador).
        "menu_items": _resolver(MENU_CUENTA, vista),
        "menu_premium_items": _resolver(MENU_PREMIUM_TRABAJADOR, vista) if es_trabajador else [],
        "menu_trabajador_items": _resolver(MENU_TRABAJADOR, vista) if es_trabajador else [],
        "no_leidos": usuario.notificaciones.filter(leido=False).count(),
        "estado_verificacion": usuario.estado_verificacion,
        "umbral_verificacion_facial": settings.UMBRAL_VERIFICACION_FACIAL,
    }
