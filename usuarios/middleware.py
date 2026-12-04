"""Middleware que obliga a cambiar la contrasena cuando no cumple la politica.

Equivale a PasswordChangeFilter.java: si el usuario tiene `debe_cambiar_password`,
solo puede entrar al login, al logout y a la pantalla de cambio de contrasena.
"""
from django.shortcuts import redirect

from .completar import datos_faltantes, es_cuenta_social

# Rutas que si se pueden visitar aunque la contrasena este vencida.
RUTAS_PERMITIDAS = (
    "/login",
    "/logout",
    "/cambiar-password",
    "/recuperar-password",
    "/restablecer-password",
    "/static/",
    "/uploads/",
)


class ForzarCambioPasswordMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        usuario = getattr(request, "user", None)

        if usuario is not None and usuario.is_authenticated and usuario.debe_cambiar_password:
            ruta = request.path
            # /django-admin/ se deja libre para que un administrador no quede encerrado.
            permitida = ruta.startswith(RUTAS_PERMITIDAS) or ruta.startswith("/django-admin/")
            if not permitida:
                return redirect("usuarios:cambiar_password")

        return self.get_response(request)


class CompletarRegistroMiddleware:
    """Lleva a completar datos a las cuentas de Google que quedaron a medias.

    No bloquea la pantalla de completar, el cierre de sesión ni la verificación
    de identidad (que también puede pedir el documento). Así una cuenta antigua
    puede repararse sin perder su historial ni sus archivos.
    """

    RUTAS_PERMITIDAS = (
        "/completar-registro",
        "/login",
        "/logout",
        "/cambiar-password",
        "/recuperar-password",
        "/restablecer-password",
        "/verificacion/reintentar",
        "/accounts/",
        "/static/",
        "/uploads/",
        "/django-admin/",
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        usuario = getattr(request, "user", None)
        if (
            usuario is not None
            and usuario.is_authenticated
            and not request.path.startswith(self.RUTAS_PERMITIDAS)
            and datos_faltantes(usuario)
            and es_cuenta_social(usuario)
        ):
            return redirect("usuarios:completar_registro")
        return self.get_response(request)


class SinCacheAutenticadoMiddleware:
    """Marca como no cacheables las respuestas de usuarios autenticados.

    Evita que el botón "atrás" del navegador muestre datos personales después de
    cerrar sesión. Los archivos estáticos quedan fuera para no perder su caché.
    """

    RUTAS_EXCLUIDAS = ("/static/", "/uploads/anuncios/")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        usuario = getattr(request, "user", None)
        if (
            usuario is not None
            and usuario.is_authenticated
            and not request.path.startswith(self.RUTAS_EXCLUIDAS)
        ):
            # Se respeta una cabecera más específica puesta por la vista
            # (por ejemplo "private, no-store").
            if "no-store" not in response.get("Cache-Control", ""):
                response["Cache-Control"] = "no-store"
        return response
