from django.contrib import messages
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_POST

from usuarios.models import Rol
from usuarios.permisos import rol_requerido

from . import servicios
from .forms import EditarMetodoForm, MetodoPagoForm
from .models import MetodoPago
from .servicios import ErrorPago


def _metodos_con_formulario(cliente, form_edicion=None, metodo_editado_id=None):
    """Adjunta a cada método su formulario de edición para pintarlo en la lista."""
    metodos = list(servicios.listar_metodos(cliente))
    for metodo in metodos:
        if metodo_editado_id and metodo.pk == metodo_editado_id and form_edicion is not None:
            metodo.form_edicion = form_edicion
        else:
            metodo.form_edicion = EditarMetodoForm(
                metodo=metodo, auto_id=f"editar_{metodo.pk}_%s"
            )
    return metodos


def _contexto(request, form=None, form_edicion=None, metodo_editado_id=None):
    return {
        "metodos": _metodos_con_formulario(
            request.user, form_edicion=form_edicion, metodo_editado_id=metodo_editado_id
        ),
        "form": form or MetodoPagoForm(),
        "anio_minimo": timezone.localdate().year,
    }


@never_cache
@sensitive_post_parameters("numero", "cvv")
@rol_requerido(Rol.CLIENTE)
def metodos(request):
    """GET: lista los métodos del cliente. POST: registra uno nuevo.

    La página no se guarda en caché y los campos sensibles se marcan para que
    Django no los muestre si alguna vez se genera un informe de error.
    """
    if request.method == "POST":
        form = MetodoPagoForm(request.POST)
        if form.is_valid():
            datos = form.cleaned_data
            try:
                servicios.registrar_metodo(
                    request.user,
                    datos["tipo"],
                    datos["titular"],
                    datos["numero"],
                    form.mes_vencimiento,
                    form.anio_vencimiento,
                    cvv=form.cvv_validado,
                )
            except ErrorPago as error:
                form.add_error(None, str(error))
            else:
                messages.success(request, "Método de pago registrado.")
                return redirect("pagos:metodos")
        return render(request, "pagos/metodos_pago.html", _contexto(request, form=form))

    return render(request, "pagos/metodos_pago.html", _contexto(request))


@require_POST
@never_cache
@sensitive_post_parameters("titular")
@rol_requerido(Rol.CLIENTE)
def editar_metodo(request, metodo_id):
    metodo = MetodoPago.objects.filter(pk=metodo_id, cliente=request.user).first()
    if metodo is None:
        messages.error(request, "Método de pago no encontrado.")
        return redirect("pagos:metodos")

    form = EditarMetodoForm(
        request.POST, metodo=metodo, auto_id=f"editar_{metodo.pk}_%s"
    )
    if form.is_valid():
        try:
            servicios.editar_metodo(
                metodo_id,
                request.user,
                form.cleaned_data["titular"],
                getattr(form, "mes_vencimiento", None),
                getattr(form, "anio_vencimiento", None),
            )
        except ErrorPago as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, "Método de pago actualizado.")
            return redirect("pagos:metodos")

    return render(
        request,
        "pagos/metodos_pago.html",
        _contexto(request, form_edicion=form, metodo_editado_id=metodo.pk),
    )


@require_POST
@rol_requerido(Rol.CLIENTE)
def eliminar_metodo(request, metodo_id):
    try:
        servicios.eliminar_metodo(metodo_id, request.user)
        messages.success(request, "Método de pago eliminado.")
    except ErrorPago as error:
        messages.error(request, str(error))
    return redirect("pagos:metodos")
