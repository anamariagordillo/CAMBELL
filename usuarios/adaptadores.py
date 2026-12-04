"""Adaptadores de django-allauth para el modelo Usuario de Cambell.

Reglas que se aplican aquí:
  - Google solo puede iniciar sesión si devuelve un correo verificado.
  - Un correo ya registrado se vincula a su cuenta, sin crear duplicados.
  - Una cuenta bloqueada (manual o temporalmente) no entra por Google.
  - El rol ADMINISTRADOR nunca se crea ni se autentica por Google.
  - Los trabajadores no aprobados siempre van a la verificación de identidad.
"""
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.shortcuts import redirect, resolve_url
from django.urls import reverse

from allauth.account.adapter import DefaultAccountAdapter
from allauth.core.exceptions import ImmediateHttpResponse
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter

from . import servicios
from .completar import datos_faltantes, es_cuenta_social
from .destinos import destino_para
from .models import EstadoVerificacion, Rol

Usuario = get_user_model()


def destino_seguro(usuario):
    """Destino posterior al login social, respetando la verificación del trabajador.

    Las cuentas de Google antiguas que quedaron incompletas van primero a
    completar sus datos; después siguen el destino normal de su rol.
    """
    if es_cuenta_social(usuario) and datos_faltantes(usuario):
        return reverse("usuarios:completar_registro")
    if (
        usuario.rol == Rol.TRABAJADOR
        and usuario.estado_verificacion != EstadoVerificacion.APROBADO
    ):
        return reverse("verificacion:reintentar")
    return resolve_url(destino_para(usuario))


def _rechazar(request, mensaje):
    messages.error(request, mensaje)
    raise ImmediateHttpResponse(redirect("usuarios:login"))


class AdaptadorCuenta(DefaultAccountAdapter):
    """Redirecciones de allauth alineadas con los destinos por rol de Cambell."""

    def get_login_redirect_url(self, request):
        return destino_seguro(request.user)

    def get_signup_redirect_url(self, request):
        return destino_seguro(request.user)


class AdaptadorSocial(DefaultSocialAccountAdapter):
    """Controla la vinculación y creación de cuentas que llegan desde Google."""

    def new_user(self, request, sociallogin):
        # El formulario de rol completa estos datos antes de guardar.
        return Usuario(nombre="", rol=Rol.CLIENTE)

    def pre_social_login(self, request, sociallogin):
        email_verificado = next(
            (
                direccion.email.strip().lower()
                for direccion in sociallogin.email_addresses
                if direccion.verified and direccion.email
            ),
            None,
        )

        if sociallogin.is_existing:
            # Cuenta de Google ya vinculada: basta con respetar los bloqueos.
            usuario = sociallogin.user
            self._comprobar_acceso(request, usuario)
            servicios.reiniciar_intentos(usuario)
            servicios.reiniciar_intentos_login_ip(request)
            return

        if not email_verificado:
            _rechazar(
                request,
                "Google no confirmó tu correo. No podemos iniciar sesión con esa cuenta.",
            )

        vinculado = Usuario.objects.filter(correo__iexact=email_verificado).first()
        if vinculado is None:
            # Usuario nuevo: se creará con el formulario de elección de rol.
            return

        if vinculado.rol == Rol.ADMINISTRADOR:
            _rechazar(
                request,
                "Las cuentas administradoras deben iniciar sesión con correo y contraseña.",
            )

        self._comprobar_acceso(request, vinculado)

        # Según allauth, solo se vincula con un correo verificado por Google.
        # Al hacerlo aquí evitamos que se borre la contraseña local existente.
        sociallogin.connect(request, vinculado)
        servicios.reiniciar_intentos(vinculado)
        servicios.reiniciar_intentos_login_ip(request)
        messages.success(
            request,
            "Vinculamos tu cuenta de Google con tu cuenta de Cambell.",
        )

    @staticmethod
    def _comprobar_acceso(request, usuario):
        if usuario.rol == Rol.ADMINISTRADOR:
            _rechazar(
                request,
                "Las cuentas administradoras deben iniciar sesión con correo y contraseña.",
            )
        if usuario.bloqueado:
            _rechazar(request, "Esta cuenta está desactivada.")
        if usuario.bloqueo_temporal_activo:
            mensaje = (
                "Demasiados intentos fallidos. "
                f"Tu cuenta estará bloqueada {usuario.minutos_de_bloqueo()} minuto(s)."
            )
            _rechazar(request, mensaje)
