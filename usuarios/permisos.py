"""Control de acceso por rol (equivalente a hasRole(...) de Spring Security)."""
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render

from .models import EstadoVerificacion, Rol

# Pantallas que un trabajador debe poder usar aunque su verificación no esté aprobada.
VISTAS_VERIFICACION = {"verificacion:reintentar"}


def trabajador_aprobado(usuario):
    """True si el usuario puede operar como trabajador (identidad aprobada)."""
    return (
        usuario.rol == Rol.TRABAJADOR
        and usuario.estado_verificacion == EstadoVerificacion.APROBADO
    )


def _bloquear_trabajador_sin_aprobar(request):
    """Corta la acción y muestra la pantalla de verificación.

    Es el respaldo central: ninguna vista de trabajador debe operar mientras su
    estado no sea APROBADO, sin importar cómo haya iniciado sesión (incluido Google).
    """
    messages.error(
        request,
        "Debes completar la verificación de identidad antes de usar esta función.",
    )
    return redirect("verificacion:reintentar")


def rol_requerido(*roles):
    """Decorador para vistas basadas en funciones.

    Uso:
        @rol_requerido(Rol.CLIENTE)
        def nueva_solicitud(request): ...
    """

    def decorador(vista):
        @wraps(vista)
        def envoltura(request, *args, **kwargs):
            if request.user.rol not in roles:
                raise PermissionDenied

            vista_actual = getattr(request.resolver_match, "view_name", "")
            if (
                request.user.rol == Rol.TRABAJADOR
                and request.user.estado_verificacion != EstadoVerificacion.APROBADO
                and vista_actual not in VISTAS_VERIFICACION
            ):
                if request.method == "GET":
                    # Se mantiene la pantalla explicativa para que la persona
                    # entienda qué falta y pueda subir sus documentos.
                    return render(request, "solicitudes/verificacion_pendiente.html")
                return _bloquear_trabajador_sin_aprobar(request)

            return vista(request, *args, **kwargs)

        return login_required(envoltura)

    return decorador


class RolRequeridoMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Mixin para vistas basadas en clases. Define `roles_permitidos`."""

    roles_permitidos = ()

    def test_func(self):
        usuario = self.request.user
        if usuario.rol not in self.roles_permitidos:
            return False
        if usuario.rol == Rol.TRABAJADOR:
            return usuario.estado_verificacion == EstadoVerificacion.APROBADO
        return True
