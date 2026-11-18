"""Formulario de anuncios del aliado comercial."""
from django import forms
from django.core.exceptions import ValidationError

from config.validadores import limpiar_texto
from .models import Anuncio
from usuarios.validadores import validar_archivo


class AnuncioForm(forms.ModelForm):
    class Meta:
        model = Anuncio
        fields = ["titulo", "descripcion", "imagen"]
        widgets = {
            "titulo": forms.TextInput(attrs={"maxlength": 200, "required": True}),
            "descripcion": forms.Textarea(
                attrs={"rows": 4, "maxlength": 1000, "required": True}
            ),
            "imagen": forms.ClearableFileInput(attrs={"accept": "image/*"}),
        }

    def clean_titulo(self):
        titulo = (self.cleaned_data.get("titulo") or "").strip()
        if not titulo:
            raise ValidationError("El título es obligatorio.")
        return limpiar_texto(titulo, maximo=200, minimo=2)

    def clean_descripcion(self):
        descripcion = (self.cleaned_data.get("descripcion") or "").strip()
        if not descripcion:
            raise ValidationError("La descripción es obligatoria.")
        return limpiar_texto(descripcion, maximo=1000, minimo=2)

    def clean_imagen(self):
        imagen = self.cleaned_data.get("imagen")
        # Al editar un anuncio puede llegarse aquí con la imagen ya guardada:
        # solo se validan las subidas nuevas.
        if imagen and "imagen" in self.files:
            validar_archivo(imagen)
        return imagen
