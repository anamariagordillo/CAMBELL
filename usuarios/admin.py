from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import ReadOnlyPasswordHashField

from config.validadores import limpiar_password

from .models import CoberturaTrabajador, DocumentoVersion, TokenRecuperacion, Usuario


class UsuarioCreationForm(forms.ModelForm):
    password1 = forms.CharField(label="Contraseña", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Confirmar contraseña", widget=forms.PasswordInput)

    class Meta:
        model = Usuario
        fields = ("correo", "nombre", "rol")

    def clean_password1(self):
        return limpiar_password(self.cleaned_data.get("password1"))

    def clean_password2(self):
        p1, p2 = self.cleaned_data.get("password1"), self.cleaned_data.get("password2")
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError("Las contraseñas no coinciden.")
        return p2

    def save(self, commit=True):
        usuario = super().save(commit=False)
        usuario.set_password(self.cleaned_data["password1"])
        if commit:
            usuario.save()
        return usuario


class UsuarioChangeForm(forms.ModelForm):
    password = ReadOnlyPasswordHashField(
        label="Contraseña",
        help_text='Las contraseñas no se guardan en claro. Cámbiala con <a href="../password/">este formulario</a>.',
    )

    class Meta:
        model = Usuario
        # Lista explícita: `__all__` incluiría campos internos (bloqueos, intentos
        # fallidos, fechas) que no deben poder enviarse desde el formulario.
        fields = (
            "correo",
            "password",
            "nombre",
            "rol",
            "telefono",
            "localidad",
            "barrio",
            "estado_verificacion",
            "tipo_documento",
            "numero_documento",
            "documento",
            "selfie",
            "fecha_vencimiento_documento",
            "antecedentes",
            "fecha_consulta_antecedentes",
            "calificacion_promedio",
            "total_calificaciones",
            "bloqueado",
            "is_superuser",
            "groups",
            "user_permissions",
        )


@admin.register(Usuario)
class UsuarioAdmin(BaseUserAdmin):
    form = UsuarioChangeForm
    add_form = UsuarioCreationForm
    list_display = ("id", "nombre", "correo", "rol", "estado_verificacion", "bloqueado")
    list_filter = ("rol", "estado_verificacion", "bloqueado")
    search_fields = ("nombre", "correo", "numero_documento", "telefono")
    ordering = ("id",)
    filter_horizontal = ("groups", "user_permissions")
    fieldsets = (
        (None, {"fields": ("correo", "password")}),
        ("Datos personales", {"fields": ("nombre", "rol", "telefono", "localidad", "barrio")}),
        ("Verificación de identidad", {"fields": (
            "estado_verificacion", "tipo_documento", "numero_documento", "documento", "selfie",
            "fecha_vencimiento_documento", "antecedentes", "fecha_consulta_antecedentes",
        )}),
        ("Reputación", {"fields": ("calificacion_promedio", "total_calificaciones")}),
        ("Acceso", {"fields": ("bloqueado", "is_superuser", "groups", "user_permissions")}),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("correo", "nombre", "rol", "password1", "password2")}),
    )

    # Un administrador que no sea superusuario no puede ascenderse a sí mismo ni
    # cambiar roles o permisos. Django ya limita el acceso al panel, pero esto
    # evita una escalada de privilegios si alguien delega el cambio de usuarios.
    CAMPOS_PRIVILEGIADOS = ("rol", "is_superuser", "groups", "user_permissions")

    def get_readonly_fields(self, request, obj=None):
        if request.user.is_superuser:
            return super().get_readonly_fields(request, obj)
        return self.CAMPOS_PRIVILEGIADOS


@admin.register(CoberturaTrabajador)
class CoberturaAdmin(admin.ModelAdmin):
    list_display = ("trabajador", "radio_km", "disponible", "hora_inicio", "hora_fin")


@admin.register(DocumentoVersion)
class DocumentoVersionAdmin(admin.ModelAdmin):
    list_display = ("trabajador", "tipo", "version", "vigente", "fecha")
    list_filter = ("tipo", "vigente")


admin.site.register(TokenRecuperacion)
