from django import forms

from config.validadores import (
    MONTO_MAX,
    limpiar_barrio,
    limpiar_monto,
)
from usuarios.localidades import LOCALIDADES, barrios_de

from .models import CategoriaServicio


class FiltroDisponiblesForm(forms.Form):
    """Lee y limpia los filtros de la pantalla 'Solicitudes disponibles' (vienen por la URL)."""

    localidad = forms.ChoiceField(
        required=False, choices=[("", "Todas")] + [(n, n) for n in LOCALIDADES]
    )
    barrio = forms.CharField(required=False, max_length=100)
    categoria = forms.ChoiceField(
        required=False, choices=[("", "Todas")] + list(CategoriaServicio.choices)
    )
    precio_min = forms.DecimalField(required=False, min_value=0, max_value=MONTO_MAX)
    precio_max = forms.DecimalField(required=False, min_value=0, max_value=MONTO_MAX)
    orden = forms.ChoiceField(
        required=False,
        choices=[("recientes", "Más recientes primero"), ("antiguas", "Más antiguas primero")],
    )

    def clean_barrio(self):
        barrio = (self.cleaned_data.get("barrio") or "").strip()
        return limpiar_barrio(barrio) if barrio else ""

    def clean_precio_min(self):
        valor = self.cleaned_data.get("precio_min")
        return limpiar_monto(valor, maximo=MONTO_MAX) if valor is not None else valor

    def clean_precio_max(self):
        valor = self.cleaned_data.get("precio_max")
        return limpiar_monto(valor, maximo=MONTO_MAX) if valor is not None else valor

    def clean(self):
        datos = super().clean()
        localidad = datos.get("localidad")
        barrio = datos.get("barrio")

        if barrio and localidad and barrio not in barrios_de(localidad):
            self.add_error("barrio", "El barrio no pertenece a esa localidad.")

        minimo = datos.get("precio_min")
        maximo = datos.get("precio_max")
        if minimo is not None and maximo is not None and minimo > maximo:
            self.add_error("precio_max", "El precio máximo no puede ser menor al mínimo.")

        return datos
