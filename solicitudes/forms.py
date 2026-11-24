from django import forms
from django.core.exceptions import ValidationError

from config.validadores import (
    DESCRIPCION_MINIMA,
    MONTO_MAX,
    limpiar_barrio,
    limpiar_direccion,
    limpiar_texto,
    validar_coordenadas,
)
from pagos.models import MetodoPago
from usuarios.cobertura import coordenadas_de_barrio, distancia_km
from usuarios.localidades import LOCALIDADES, barrios_de

from .models import CategoriaServicio, MAX_DESCRIPCION, Solicitud
from .precios import formato_pesos, minimo_para, rango_sugerido, validar_precio

# Distancia máxima aceptable entre el punto marcado y el barrio elegido.
ZONA_RADIO_KM = 10


class SolicitudForm(forms.ModelForm):
    categoria = forms.ChoiceField(
        label="Categoría del servicio",
        choices=[("", "Selecciona una categoría")] + list(CategoriaServicio.choices),
        widget=forms.Select(attrs={"data-precio-categoria": True}),
    )
    metodo_pago = forms.ModelChoiceField(
        queryset=MetodoPago.objects.none(), required=False, label="Método de pago"
    )

    class Meta:
        model = Solicitud
        fields = [
            "descripcion", "categoria", "localidad", "barrio", "latitud", "longitud",
            "direccion_especifica", "precio_ofertado", "metodo_pago",
        ]
        labels = {
            "descripcion": "Descripción del trabajo",
            "localidad": "Localidad",
            "barrio": "Barrio",
            "latitud": "Ubicación en el mapa",
            "longitud": "Ubicación en el mapa",
            "direccion_especifica": "Dirección específica",
            "precio_ofertado": "Precio que ofertas",
        }
        widgets = {
            "descripcion": forms.Textarea(attrs={
                "rows": 4, "minlength": DESCRIPCION_MINIMA, "maxlength": MAX_DESCRIPCION,
                "required": True,
                "placeholder": "Ej. Necesito arreglar una fuga en la cocina y revisar la tubería principal.",
                "title": f"Escribe al menos {DESCRIPCION_MINIMA} caracteres para explicar el trabajo.",
                "data-mensaje": f"Describe el trabajo con al menos {DESCRIPCION_MINIMA} caracteres.",
            }),
            # Estos cuatro los llena el JavaScript del mapa; la persona no los escribe.
            "localidad": forms.HiddenInput(attrs={"id": "inputLocalidad"}),
            "barrio": forms.HiddenInput(attrs={"id": "inputBarrio"}),
            "latitud": forms.HiddenInput(attrs={"id": "inputLatitud"}),
            "longitud": forms.HiddenInput(attrs={"id": "inputLongitud"}),
            "direccion_especifica": forms.TextInput(attrs={
                "placeholder": "Ej. Cra 15 # 45-32, Apto 301, Torre B",
                "maxlength": 120,
                "autocomplete": "street-address",
                "pattern": r"[A-Za-zÀ-ÿÑñ0-9#\-., ]{2,120}",
                "list": "sugerenciasDireccion",
                "title": "Usa letras, números, espacios y los símbolos # - . ,",
            }),
            "precio_ofertado": forms.NumberInput(attrs={
                "max": int(MONTO_MAX), "step": "0.01",
                "inputmode": "decimal", "required": True,
            }),
        }

    def __init__(self, *args, cliente=None, **kwargs):
        super().__init__(*args, **kwargs)
        # Solo se pueden elegir los métodos de pago del propio cliente.
        if cliente is not None:
            self.fields["metodo_pago"].queryset = MetodoPago.objects.filter(cliente=cliente)
        categoria = self.data.get("categoria") if self.is_bound else self.initial.get("categoria")
        self.actualizar_precio(categoria or "")

    def actualizar_precio(self, categoria):
        """Refleja en el HTML el mínimo y el rango que manda la base de datos."""
        minimo = minimo_para(categoria)
        rango = rango_sugerido(categoria)
        attrs = self.fields["precio_ofertado"].widget.attrs
        attrs["min"] = str(minimo)
        attrs["placeholder"] = f"Desde {formato_pesos(minimo)}"
        if rango:
            attrs["title"] = (
                f"Para esta categoría el precio mínimo es {formato_pesos(minimo)}; "
                f"el rango sugerido es {formato_pesos(rango[0])} a {formato_pesos(rango[1])}."
            )
        else:
            attrs["title"] = f"El precio mínimo es {formato_pesos(minimo)}."
        attrs["data-mensaje"] = f"El precio mínimo para esta categoría es {formato_pesos(minimo)}."

    def clean_descripcion(self):
        return limpiar_texto(
            self.cleaned_data["descripcion"],
            maximo=MAX_DESCRIPCION,
            minimo=DESCRIPCION_MINIMA,
        )

    def clean_categoria(self):
        categoria = self.cleaned_data["categoria"]
        self.actualizar_precio(categoria)
        return categoria

    def clean_direccion_especifica(self):
        direccion = (self.cleaned_data.get("direccion_especifica") or "").strip()
        return limpiar_direccion(direccion) if direccion else ""

    def clean_precio_ofertado(self):
        precio = self.cleaned_data.get("precio_ofertado")
        if precio is None:
            return precio
        try:
            return validar_precio(self.cleaned_data.get("categoria"), precio)
        except ValidationError as error:
            raise forms.ValidationError(error.messages) from error

    def clean(self):
        datos = super().clean()
        localidad = datos.get("localidad")
        barrio = datos.get("barrio")

        if not localidad:
            self.add_error("localidad", "Selecciona la localidad.")
        elif localidad not in LOCALIDADES:
            self.add_error("localidad", "La localidad no es válida.")
        elif not barrio:
            self.add_error("barrio", "Selecciona el barrio.")
        elif barrio not in barrios_de(localidad):
            self.add_error("barrio", "El barrio no pertenece a esa localidad.")
        else:
            try:
                datos["barrio"] = limpiar_barrio(barrio)
            except ValidationError as error:
                self.add_error("barrio", error)

        latitud = datos.get("latitud")
        longitud = datos.get("longitud")
        if latitud is None or longitud is None:
            self.add_error("latitud", "Marca el punto de ubicación en el mapa o usa la ubicación aproximada.")
        else:
            try:
                validar_coordenadas(latitud, longitud)
            except ValidationError as error:
                self.add_error("latitud", error)
            else:
                referencia = coordenadas_de_barrio(localidad, barrio)
                if referencia and distancia_km(latitud, longitud, *referencia) > ZONA_RADIO_KM:
                    self.add_error(
                        "latitud",
                        f"El punto marcado queda lejos de {barrio}. "
                        "Mueve el marcador o usa la ubicación aproximada del barrio.",
                    )
        return datos
