import mimetypes

from cryptography.exceptions import InvalidTag
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render, resolve_url
from django.urls import reverse
from django.utils.http import content_disposition_header
from django.views.decorators.http import require_POST
from django.views.generic import TemplateView

from config.limites import permitir

from . import servicios
from .catalogos import OFICIOS, TIPOS_ALIADO
from .completar import datos_faltantes
from .destinos import destino_para
from .forms import (
    CambiarPasswordForm,
    CoberturaForm,
    CompletarRegistroForm,
    LoginForm,
    PerfilForm,
    RecuperarPasswordForm,
    RegistroForm,
    RestablecerPasswordForm,
)
from .localidades import nombres_localidades
from .models import Archivo, CoberturaTrabajador, EstadoVerificacion, Rol, Usuario
from .permisos import rol_requerido


class InicioView(TemplateView):
    template_name = "index.html"

    def get_context_data(self, **kwargs):
        from anuncios.models import Anuncio

        contexto = super().get_context_data(**kwargs)
        contexto["anuncios"] = Anuncio.objects.filter(estado=Anuncio.Estado.PUBLICADO)[:6]
        return contexto


class IniciarSesionView(LoginView):
    """Login por correo. Redirige según el rol (antes: CustomAuthSuccessHandler)."""

    template_name = "usuarios/login.html"
    authentication_form = LoginForm

    def dispatch(self, request, *args, **kwargs):
        # Si ya hay una sesión abierta no se cambia de cuenta en silencio: se
        # avisa y se deja al usuario en su panel para que cierre sesión primero.
        if request.user.is_authenticated:
            messages.warning(
                request,
                "Ya tienes una sesión abierta como "
                f"{request.user.nombre or request.user.correo}. "
                "Cierra sesión para entrar con otra cuenta.",
            )
            return redirect("usuarios:panel")
        return super().dispatch(request, *args, **kwargs)

    def get_default_redirect_url(self):
        return resolve_url(destino_para(self.request.user))

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["google_oauth_disponible"] = bool(
            settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_SECRET
        )
        return contexto

    def post(self, request, *args, **kwargs):
        # Se revisa antes de autenticar: así una conexión que ya falló muchas
        # veces no sigue consumiendo consultas a la base de datos.
        if servicios.login_bloqueado_por_ip(request):
            form = self.get_form()
            form.add_error(
                None,
                "Demasiados intentos fallidos desde esta conexión. "
                "Espera unos minutos e inténtalo de nuevo.",
            )
            return self.render_to_response(self.get_context_data(form=form))
        return super().post(request, *args, **kwargs)

    def form_invalid(self, form):
        # Cada intento fallido suma. Al llegar al límite, la cuenta se bloquea
        # temporalmente (ver usuarios/servicios.py).
        servicios.registrar_intento_fallido(form.data.get("username"))
        servicios.registrar_fallo_login_ip(self.request)
        return super().form_invalid(form)

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        # Entró bien: se limpia el contador de intentos.
        servicios.reiniciar_intentos(self.request.user)
        servicios.reiniciar_intentos_login_ip(self.request)
        # Igual que Java: si la contraseña no cumple la política vigente,
        # se marca para obligar el cambio antes de seguir navegando.
        if not servicios.cumple_politica(form.cleaned_data.get("password", "")):
            self.request.user.debe_cambiar_password = True
            self.request.user.save(update_fields=["debe_cambiar_password"])
        return respuesta


def registro(request):
    if request.user.is_authenticated:
        return redirect(destino_para(request.user))

    if request.method == "POST":
        form = RegistroForm(request.POST, request.FILES)
        if form.is_valid():
            usuario = form.save()
            if usuario.rol == Rol.TRABAJADOR:
                resultado = getattr(form, "resultado_verificacion", None)
                if resultado is not None:
                    from usuarios.verificacion_facial import mensaje_resultado

                    messages.success(
                        request,
                        f"Registro exitoso. {mensaje_resultado(resultado.resultado)} Ya puedes iniciar sesión.",
                    )
                else:
                    messages.success(
                        request,
                        "Registro exitoso. Tu cuenta está en revisión hasta confirmar tu identidad. "
                        "Ya puedes iniciar sesión.",
                    )
            else:
                messages.success(request, "Registro exitoso. Ya puedes iniciar sesión.")
            return redirect("usuarios:login")
    else:
        form = RegistroForm()

    return render(
        request,
        "usuarios/registro.html",
        {
            "form": form,
            "localidades": nombres_localidades(),
            "oficios": OFICIOS,
            "tipos_aliado": TIPOS_ALIADO,
            "google_oauth_disponible": bool(
                settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_SECRET
            ),
        },
    )


@login_required
def completar_registro(request):
    """Completa los datos de una cuenta de Google creada antes de este cambio.

    No crea ni borra cuentas: actualiza la misma y vuelve a lanzar la
    verificación del trabajador si subió documento y selfie.
    """
    from .adaptadores import destino_seguro

    if request.user.rol == Rol.ADMINISTRADOR:
        return redirect(destino_para(request.user))

    if request.method != "POST" and not datos_faltantes(request.user):
        return redirect(destino_seguro(request.user))

    if request.method == "POST":
        form = CompletarRegistroForm(
            request.POST, request.FILES, instance=request.user
        )
        if form.is_valid():
            usuario = form.save()
            if usuario.rol == Rol.TRABAJADOR:
                resultado = getattr(form, "resultado_verificacion", None)
                if resultado is not None:
                    from usuarios.verificacion_facial import mensaje_resultado

                    messages.success(
                        request,
                        f"Datos actualizados. {mensaje_resultado(resultado.resultado)}",
                    )
                elif usuario.estado_verificacion == EstadoVerificacion.APROBADO:
                    messages.success(request, "Tus datos quedaron completos.")
                else:
                    messages.success(
                        request,
                        "Datos actualizados. Tu verificación quedó pendiente de revisión.",
                    )
            else:
                messages.success(request, "Tus datos quedaron completos.")
            return redirect(destino_seguro(usuario))
    else:
        form = CompletarRegistroForm(instance=request.user)

    return render(
        request,
        "usuarios/completar_registro.html",
        {"form": form, "faltantes": datos_faltantes(request.user)},
    )


@login_required
def panel(request):
    return render(request, "usuarios/panel.html")


# ============================================================ Recuperar contraseña
def recuperar_password(request):
    """Pide el correo y envía un enlace (si la cuenta existe)."""
    if request.user.is_authenticated:
        return redirect(destino_para(request.user))

    if request.method == "POST":
        # Evita que una misma conexión pida enlaces masivamente (spam de correos
        # y fuerza bruta sobre correos ajenos).
        ip = request.META.get("REMOTE_ADDR") or "desconocida"
        if not permitir(
            f"recuperar_password:{ip}",
            settings.RECUPERACIONES_PASSWORD_POR_HORA,
            3600,
        ):
            form = RecuperarPasswordForm(request.POST)
            form.add_error(
                None,
                "Pediste demasiados enlaces desde esta conexión. "
                "Espera una hora e inténtalo de nuevo.",
            )
            return render(request, "usuarios/recuperar_password.html", {"form": form})

        form = RecuperarPasswordForm(request.POST)
        if form.is_valid():
            correo = form.cleaned_data["correo"]
            usuario = Usuario.objects.filter(correo__iexact=correo).first()
            if usuario is not None:
                _, token = servicios.crear_token_recuperacion(usuario)
                enlace = request.build_absolute_uri(
                    reverse("usuarios:restablecer_password") + f"?token={token}"
                )
                servicios.enviar_correo_recuperacion(usuario, enlace)

            # Se responde igual exista o no el correo, para no revelar cuentas.
            messages.success(
                request,
                "Si el correo está registrado, recibirás un enlace para restablecer tu contraseña.",
            )
            return redirect("usuarios:recuperar_password")
    else:
        form = RecuperarPasswordForm()

    return render(request, "usuarios/recuperar_password.html", {"form": form})


def restablecer_password(request):
    """Guarda la nueva contraseña si el token del enlace es válido."""
    token = request.POST.get("token") or request.GET.get("token") or ""

    if request.method == "POST":
        form = RestablecerPasswordForm(request.POST)
        if form.is_valid():
            if servicios.restablecer_password(token, form.cleaned_data["password"]):
                messages.success(request, "Contraseña restablecida. Ya puedes iniciar sesión.")
                return redirect("usuarios:login")
            form.add_error(None, "El enlace es inválido o ha expirado. Solicita uno nuevo.")
    else:
        form = RestablecerPasswordForm(initial={"token": token})

    return render(
        request,
        "usuarios/restablecer_password.html",
        {
            "form": form,
            "token": token,
            "token_valido": bool(servicios.obtener_token_valido(token)),
        },
    )


# ============================================================ Cuenta
@login_required
def cambiar_password(request):
    forzado = request.user.debe_cambiar_password

    if request.method == "POST":
        form = CambiarPasswordForm(request.POST, usuario=request.user, forzado=forzado)
        if form.is_valid():
            servicios.cambiar_password(
                request.user,
                form.cleaned_data["password_actual"],
                form.cleaned_data["password_nueva"],
                exigir_actual=not forzado,
            )
            update_session_auth_hash(request, request.user)
            messages.success(request, "Contraseña actualizada correctamente.")
            return redirect(destino_para(request.user))
    else:
        form = CambiarPasswordForm(usuario=request.user, forzado=forzado)

    return render(
        request,
        "usuarios/cambiar_password.html",
        {"form": form, "forzado": forzado},
    )


@login_required
def perfil(request):
    return render(request, "usuarios/perfil.html")


@login_required
def editar_perfil(request):
    if request.method == "POST":
        form = PerfilForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Perfil actualizado correctamente.")
            return redirect("usuarios:perfil")
    else:
        form = PerfilForm(instance=request.user)

    return render(request, "usuarios/editar_perfil.html", {"form": form})


@login_required
def ver_foto_perfil(request, usuario_id):
    """Sirve la foto de perfil solo a su dueño, al admin o a alguien con una solicitud en común.

    La ruta del archivo sale de la base de datos (no del navegador) y nunca se
    publica como media estática: las fotos son datos personales.
    """
    from solicitudes.models import Solicitud

    usuario = get_object_or_404(Usuario, pk=usuario_id)
    es_propio = request.user.id == usuario.id
    es_admin = request.user.rol == Rol.ADMINISTRADOR
    es_relacionado = Solicitud.objects.filter(
        Q(cliente=request.user, trabajador=usuario) | Q(cliente=usuario, trabajador=request.user)
    ).exists()
    if not (es_propio or es_admin or es_relacionado):
        raise PermissionDenied

    foto = usuario.foto_perfil
    tipo = mimetypes.guess_type(foto.name)[0] if foto and foto.name else None
    if not tipo or not tipo.startswith("image/"):
        raise Http404("Esta cuenta no tiene foto de perfil.")

    respuesta = FileResponse(foto.open("rb"), content_type=tipo)
    respuesta["Content-Disposition"] = content_disposition_header(False, "perfil.jpg")
    respuesta["Cache-Control"] = "private, no-store"
    respuesta["X-Content-Type-Options"] = "nosniff"
    return respuesta


@rol_requerido(Rol.TRABAJADOR)
def cobertura(request):
    """Zona, oficios y horario del trabajador (la usará el motor de recomendación)."""
    datos, _ = CoberturaTrabajador.objects.get_or_create(trabajador=request.user)

    if request.method == "POST":
        form = CoberturaForm(request.POST, instance=datos)
        if form.is_valid():
            form.save()
            messages.success(request, "Tu cobertura y disponibilidad se guardaron.")
            return redirect("usuarios:cobertura")
    else:
        form = CoberturaForm(instance=datos)

    return render(request, "usuarios/cobertura.html", {"form": form, "cobertura": datos})


@login_required
@require_POST
def desactivar_cuenta(request):
    """Desactiva la cuenta (igual que Java: usuario.bloqueado = true) y cierra sesión."""
    servicios.desactivar_cuenta(request.user)
    logout(request)
    messages.success(request, "Tu cuenta fue desactivada.")
    return redirect("usuarios:login")


@login_required
def descargar_archivo(request, archivo_id):
    """Entrega un archivo cifrado solo a su dueño o a un administrador.

    No hay URL pública para documentos ni selfies: esta vista descifra el
    archivo en memoria y lo envía con cabeceras para que no quede en caché.
    """
    archivo = get_object_or_404(
        Archivo.objects.select_related("propietario"), pk=archivo_id
    )
    if request.user.rol != Rol.ADMINISTRADOR and request.user.id != archivo.propietario_id:
        raise PermissionDenied

    try:
        contenido = archivo.contenido_descifrado()
    except (OSError, ValueError, InvalidTag):
        raise Http404("El archivo no está disponible")

    nombre = archivo.nombre_original or f"archivo-{archivo.pk}"
    respuesta = HttpResponse(
        contenido,
        content_type=mimetypes.guess_type(nombre)[0] or "application/octet-stream",
    )
    # `attachment` evita que un archivo con HTML/SVG se abra dentro del sitio, y
    # el helper de Django escapa comillas, saltos de línea y acentos del nombre.
    respuesta["Content-Disposition"] = content_disposition_header(True, nombre)
    respuesta["Cache-Control"] = "private, no-store"
    respuesta["X-Content-Type-Options"] = "nosniff"
    return respuesta
