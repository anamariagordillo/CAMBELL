"""Reintento y actualización de documentos de verificación.

La comparación facial usa el patrón Strategy (`verificacion_facial.py`):
  - Con credenciales de Face++ configuradas se intenta la aprobación automática.
  - Sin credenciales, el intento queda PENDIENTE para revisión manual.

La actualización de un documento renovado siempre queda PENDIENTE, porque un
administrador debe confirmar que el documento nuevo es válido.
"""
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from usuarios.antecedentes import consultar_y_registrar
from usuarios.forms import validar_numero_documento
from usuarios.models import Archivo, EstadoVerificacion, Rol, Verificacion
from usuarios.permisos import rol_requerido
from usuarios.verificacion_facial import (
    evaluar_y_registrar,
    mensaje_resultado,
    registrar_archivo,
    registrar_intento,
)

from config.validadores import TipoDocumento

from .validadores import validar_archivo


def _validar_archivo(archivo, etiqueta):
    """Devuelve un mensaje de error, o None si el archivo sirve."""
    if archivo is None:
        return f"Debes subir {etiqueta}."
    try:
        validar_archivo(archivo)
    except ValidationError as error:
        return f"{etiqueta.capitalize()}: {error.messages[0]}"
    return None


@rol_requerido(Rol.TRABAJADOR)
def reintentar(request):
    """Formulario para volver a subir documento y selfie tras un rechazo."""
    if request.method != "POST":
        return render(request, "solicitudes/verificacion_pendiente.html")

    documento = request.FILES.get("documento")
    selfie = request.FILES.get("selfie")

    error = _validar_archivo(documento, "la foto del documento") or _validar_archivo(
        selfie, "la selfie"
    )
    if error:
        messages.error(request, error)
        return redirect("verificacion:reintentar")

    trabajador = request.user
    campos_actualizados = ["documento", "selfie"]

    # Las cuentas creadas con Google antes de este cambio no tienen número de
    # documento. Se pide aquí para poder comparar el rostro y reparar la cuenta.
    if not trabajador.numero_documento:
        tipo = (request.POST.get("tipo_documento") or TipoDocumento.CC).strip().upper()
        numero = (request.POST.get("numero_documento") or "").strip()
        if not numero:
            messages.error(
                request,
                "Ingresa tu número de documento para completar la verificación.",
            )
            return redirect("verificacion:reintentar")
        try:
            numero = validar_numero_documento(numero, tipo, trabajador.pk)
        except ValidationError as error:
            messages.error(request, error.messages[0])
            return redirect("verificacion:reintentar")
        trabajador.tipo_documento = tipo
        trabajador.numero_documento = numero
        campos_actualizados += ["tipo_documento", "numero_documento"]

    trabajador.documento = documento
    trabajador.selfie = selfie
    trabajador.save(update_fields=campos_actualizados)

    resultado = evaluar_y_registrar(trabajador)
    # Igual que VerificacionController.java: después de cada reintento se
    # consultan los antecedentes. Sin URL configurada queda como PENDIENTE.
    consultar_y_registrar(trabajador)
    if resultado is not None:
        messages.success(request, mensaje_resultado(resultado.resultado))
    else:
        messages.success(
            request,
            "Recibimos tus documentos. Un administrador revisará tu identidad nuevamente.",
        )
    return redirect("solicitudes:disponibles")


@require_POST
@rol_requerido(Rol.TRABAJADOR)
def actualizar_documento(request):
    """El trabajador sube un documento renovado; vuelve a quedar pendiente."""
    documento = request.FILES.get("documento")
    error = _validar_archivo(documento, "la foto del documento renovado")
    if error:
        messages.error(request, error)
        return redirect("solicitudes:mis_trabajos")

    trabajador = request.user
    trabajador.documento = documento
    trabajador.estado_verificacion = EstadoVerificacion.PENDIENTE
    trabajador.motivo_verificacion = "Documento renovado por el trabajador."
    trabajador.save(
        update_fields=["documento", "estado_verificacion", "motivo_verificacion"]
    )

    documento_registrado = registrar_archivo(
        trabajador, Archivo.Tipo.DOCUMENTO, trabajador.documento.name
    )
    registrar_intento(
        trabajador,
        documento=documento_registrado,
        motivo="Actualización de documento.",
    )

    messages.success(
        request,
        "Tu documento fue actualizado y quedó pendiente de verificación por un administrador.",
    )
    return redirect("solicitudes:mis_trabajos")
