"""Formularios de los métodos de pago.

La tarjeta se valida dos veces: en el navegador (para dar respuesta inmediata)
y aquí, en el servidor, que es la única validación en la que se confía. El
número completo y el CVV viven solo en memoria durante la petición; nunca se
guardan en la base de datos ni se escriben en los registros.
"""
import re

from django import forms
from django.core.exceptions import ValidationError

from config.validadores import (
    detectar_marca_tarjeta,
    limpiar_cvv,
    limpiar_tarjeta,
    limpiar_texto,
    limpiar_titular_tarjeta,
    validar_vencimiento_tarjeta,
)

from .models import MetodoPago

PATRON_VENCIMIENTO = re.compile(r"^\s*(\d{1,2})\s*/\s*(\d{2}|\d{4})\s*$")


def _parsear_vencimiento(valor):
    """'12/26' -> (12, 2026), usando las reglas centrales de vencimiento."""
    coincidencia = PATRON_VENCIMIENTO.match(valor or "")
    if not coincidencia:
        raise ValidationError("Usa el formato MM/AA, por ejemplo 12/26.")
    mes, anio = int(coincidencia.group(1)), int(coincidencia.group(2))
    try:
        return validar_vencimiento_tarjeta(mes, anio)
    except ValidationError as error:
        raise ValidationError(error.messages)


def _titular_card(valor):
    try:
        return limpiar_titular_tarjeta(valor)
    except ValidationError as error:
        raise forms.ValidationError(error.messages)


def _titular_otro(valor):
    try:
        return limpiar_texto(valor, maximo=100, minimo=2, permitir_saltos=False)
    except ValidationError as error:
        raise forms.ValidationError(error.messages)


class MetodoPagoForm(forms.Form):
    """Registro de un método de pago (tarjeta, Nequi o efectivo)."""

    tipo = forms.ChoiceField(
        label="Tipo",
        choices=MetodoPago.Tipo.choices,
        initial=MetodoPago.Tipo.TARJETA,
        widget=forms.Select(attrs={"id": "tipoMetodo", "class": "campo txt-p p10 w100 mb10"}),
    )
    titular = forms.CharField(
        label="Titular",
        max_length=100,
        required=False,
        widget=forms.TextInput(
            attrs={
                "id": "titularTarjeta",
                "autocomplete": "cc-name",
                "maxlength": 26,
                "placeholder": "COMO APARECE EN LA TARJETA",
            }
        ),
    )
    numero = forms.CharField(
        label="Número de la tarjeta",
        max_length=23,
        required=False,
        widget=forms.TextInput(
            attrs={
                "id": "numeroTarjeta",
                "inputmode": "numeric",
                "autocomplete": "cc-number",
                "maxlength": 19,
                "placeholder": "0000 0000 0000 0000",
            }
        ),
    )
    vencimiento = forms.CharField(
        label="Vencimiento",
        max_length=5,
        required=False,
        widget=forms.TextInput(
            attrs={
                "id": "vencimientoTarjeta",
                "inputmode": "numeric",
                "autocomplete": "cc-exp",
                "maxlength": 5,
                "placeholder": "MM/AA",
            }
        ),
    )
    cvv = forms.CharField(
        label="CVV",
        max_length=4,
        required=False,
        widget=forms.PasswordInput(
            attrs={
                "id": "cvvTarjeta",
                "inputmode": "numeric",
                "autocomplete": "cc-csc",
                "maxlength": 4,
                "placeholder": "123",
            },
            render_value=False,
        ),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.marca = ""
        self.mes_vencimiento = None
        self.anio_vencimiento = None
        self.cvv_validado = ""

    def _es_tarjeta(self):
        return self.cleaned_data.get("tipo") == MetodoPago.Tipo.TARJETA

    def clean_tipo(self):
        tipo = self.cleaned_data.get("tipo")
        if tipo not in MetodoPago.Tipo.values:
            raise forms.ValidationError("Selecciona un tipo de método de pago válido.")
        return tipo

    def clean_titular(self):
        valor = (self.cleaned_data.get("titular") or "").strip()
        if not valor:
            return ""
        if self._es_tarjeta():
            return _titular_card(valor)
        return _titular_otro(valor)

    def clean_numero(self):
        valor = (self.cleaned_data.get("numero") or "").strip()
        if not valor:
            return ""
        if self._es_tarjeta():
            try:
                datos = limpiar_tarjeta(valor)
            except ValidationError as error:
                raise forms.ValidationError(error.messages)
            self.marca = datos["marca"]
            # El número completo se conserva solo en memoria para el servicio.
            return datos["numero"]
        digitos = re.sub(r"\D", "", valor)
        if len(digitos) < 4 or len(digitos) > 20:
            raise forms.ValidationError(
                "Ingresa un número válido (entre 4 y 20 dígitos)."
            )
        return digitos

    def clean_vencimiento(self):
        valor = (self.cleaned_data.get("vencimiento") or "").strip()
        if not self._es_tarjeta():
            return ""
        if not valor:
            return ""
        self.mes_vencimiento, self.anio_vencimiento = _parsear_vencimiento(valor)
        return f"{self.mes_vencimiento:02d}/{self.anio_vencimiento % 100:02d}"

    def clean_cvv(self):
        valor = (self.cleaned_data.get("cvv") or "").strip()
        if not self._es_tarjeta():
            return ""
        if not valor:
            return ""
        marca = self.marca or detectar_marca_tarjeta(self.data.get("numero", ""))
        try:
            return limpiar_cvv(valor, marca)
        except ValidationError as error:
            raise forms.ValidationError(error.messages)

    def clean(self):
        datos = super().clean()
        es_tarjeta = datos.get("tipo") == MetodoPago.Tipo.TARJETA

        # Los campos se declaran opcionales para que el mismo formulario sirva
        # a tarjeta, Nequi y efectivo. Aquí se exigen según el tipo elegido.
        if not datos.get("titular"):
            self.add_error("titular", "Ingresa el nombre del titular.")
        if not datos.get("numero"):
            if es_tarjeta:
                self.add_error("numero", "Ingresa el número de la tarjeta.")
            else:
                self.add_error("numero", "Ingresa el número o la referencia.")

        if es_tarjeta:
            if not datos.get("vencimiento"):
                self.add_error("vencimiento", "Ingresa el vencimiento (MM/AA).")
            if not datos.get("cvv"):
                self.add_error("cvv", "Ingresa el CVV de la tarjeta.")

        # El CVV ya se validó; se conserva solo en memoria para pasarlo al
        # servicio y se borra de los datos del formulario para que no pueda
        # guardarse ni mostrarse de nuevo al re-renderizar.
        self.cvv_validado = datos.get("cvv") or ""
        datos["cvv"] = ""
        return datos


class EditarMetodoForm(forms.Form):
    """Edición de un método ya registrado (nunca se vuelve a pedir el número)."""

    titular = forms.CharField(
        label="Titular",
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={"maxlength": 26, "autocomplete": "cc-name", "class": "campo txt-p p10 w100 mb8"}),
    )
    vencimiento = forms.CharField(
        label="Vencimiento",
        max_length=5,
        required=False,
        widget=forms.TextInput(
            attrs={
                "inputmode": "numeric",
                "autocomplete": "cc-exp",
                "maxlength": 5,
                "placeholder": "MM/AA",
                "class": "campo txt-p p10 w100 mb8",
            }
        ),
    )

    def __init__(self, *args, metodo=None, **kwargs):
        self.metodo = metodo
        super().__init__(*args, **kwargs)
        if metodo and not self.is_bound:
            self.initial["titular"] = metodo.titular
        if metodo and metodo.tipo == MetodoPago.Tipo.TARJETA:
            if not self.is_bound and metodo.mes_vencimiento and metodo.anio_vencimiento:
                self.initial["vencimiento"] = (
                    f"{metodo.mes_vencimiento:02d}/{metodo.anio_vencimiento % 100:02d}"
                )
        else:
            self.fields.pop("vencimiento")
            self.fields["titular"].widget.attrs["maxlength"] = 100

    def _es_tarjeta(self):
        return bool(self.metodo and self.metodo.tipo == MetodoPago.Tipo.TARJETA)

    def clean_titular(self):
        valor = (self.cleaned_data.get("titular") or "").strip()
        if not valor:
            raise forms.ValidationError("Ingresa el nombre del titular.")
        if self._es_tarjeta():
            return _titular_card(valor)
        return _titular_otro(valor)

    def clean_vencimiento(self):
        valor = (self.cleaned_data.get("vencimiento") or "").strip()
        if not self._es_tarjeta():
            return ""
        if not valor:
            raise forms.ValidationError("Ingresa el vencimiento (MM/AA).")
        mes, anio = _parsear_vencimiento(valor)
        self.mes_vencimiento, self.anio_vencimiento = mes, anio
        return f"{mes:02d}/{anio % 100:02d}"

    def clean(self):
        datos = super().clean()
        self.mes_vencimiento = getattr(self, "mes_vencimiento", None)
        self.anio_vencimiento = getattr(self, "anio_vencimiento", None)
        return datos
