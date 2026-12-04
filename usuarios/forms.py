from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError

from config.validadores import (
    TipoDocumento,
    limpiar_correo,
    limpiar_documento,
    limpiar_nit,
    limpiar_nombre,
    limpiar_telefono,
    validar_nombre,
)
from solicitudes.models import CategoriaServicio

from .catalogos import OFICIOS, TIPOS_ALIADO
from .completar import CAMPOS_ARCHIVO
from .localidades import LOCALIDADES, nombres_localidades
from .models import CoberturaTrabajador, EstadoVerificacion, Rol, Usuario
from .politicas import validar_password
from .validadores import validar_archivo, validar_foto_perfil

ROLES_REGISTRABLES = [
    ("", "Selecciona un rol"),
    (Rol.CLIENTE.value, "Cliente"),
    (Rol.TRABAJADOR.value, "Trabajador"),
    (Rol.ALIADO_COMERCIAL.value, "Aliado comercial"),
]

# El administrador nunca se ofrece ni se acepta en el registro con Google.
ROLES_SOCIALES = [
    ("", "Selecciona un rol"),
    (Rol.CLIENTE.value, "Cliente"),
    (Rol.TRABAJADOR.value, "Trabajador"),
    (Rol.ALIADO_COMERCIAL.value, "Aliado comercial"),
]

def validar_numero_documento(numero, tipo, excluir_pk=None):
    """Normaliza el documento según su tipo y comprueba que no esté repetido.

    Es el único lugar donde se combinan ``limpiar_documento`` y la unicidad,
    para que el registro normal, el registro con Google y el reintento de
    verificación apliquen exactamente las mismas reglas.
    """
    numero = limpiar_documento(tipo, numero)
    repetido = Usuario.objects.filter(numero_documento=numero)
    if excluir_pk is not None:
        repetido = repetido.exclude(pk=excluir_pk)
    if repetido.exists():
        raise ValidationError(
            "No pudimos usar este número de documento. Revisa el dato o usa otro."
        )
    return numero


class LoginForm(AuthenticationForm):
    username = forms.EmailField(
        label="Correo",
        widget=forms.EmailInput(attrs={"autofocus": True, "autocomplete": "email"}),
    )
    password = forms.CharField(
        label="Contraseña",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )

    error_messages = {
        "invalid_login": "Correo o contraseña incorrectos. Intenta de nuevo.",
        "inactive": "Esta cuenta está desactivada.",
    }

    def clean_username(self):
        return self.cleaned_data["username"].strip().lower()

    def confirm_login_allowed(self, user):
        """Se ejecuta solo cuando el correo y la contrasena son correctos."""
        super().confirm_login_allowed(user)
        if user.bloqueo_temporal_activo:
            raise ValidationError(
                "Demasiados intentos fallidos. "
                f"Tu cuenta estará bloqueada {user.minutos_de_bloqueo()} minuto(s).",
                code="bloqueo_temporal",
            )


class RegistroForm(forms.ModelForm):
    """Registro en pasos para cliente, trabajador y aliado comercial.

    Reproduce las reglas de RegistroController.java. La plantilla dibuja los campos a mano
    (cada rol ve su propio bloque), por eso aquí los widgets son los de Django por defecto.
    """

    nombre = forms.CharField(
        label="Nombre completo", min_length=2, max_length=60,
        validators=[validar_nombre],
        widget=forms.TextInput(attrs={
            "autocomplete": "name", "maxlength": 60, "minlength": 2,
        }),
    )
    correo = forms.EmailField(
        label="Correo",
        widget=forms.EmailInput(attrs={"autocomplete": "email", "maxlength": 254}),
    )
    password = forms.CharField(
        label="Contraseña", min_length=10, max_length=64, strip=False,
        validators=[validar_password],
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password", "maxlength": 64}),
    )
    confirm_password = forms.CharField(
        label="Confirmar contraseña", min_length=10, max_length=64, strip=False,
        required=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password", "maxlength": 64}),
    )
    rol = forms.ChoiceField(
        label="Rol", choices=ROLES_REGISTRABLES,
        error_messages={
            "required": "Debes seleccionar un rol",
            "invalid_choice": "Rol inválido: selecciona Cliente, Trabajador o Aliado comercial.",
        },
    )
    acepta_terminos = forms.BooleanField(
        required=True, error_messages={"required": "Debes aceptar los términos y condiciones."}
    )
    acepta_datos = forms.BooleanField(
        required=True,
        error_messages={"required": "Debes autorizar el tratamiento de tus datos personales."},
    )
    localidad = forms.ChoiceField(
        label="Localidad", required=False,
        choices=[("", "Selecciona tu localidad")] + [(n, n) for n in nombres_localidades()],
    )
    oficio = forms.ChoiceField(
        label="Oficio", required=False,
        choices=[("", "Selecciona tu oficio")] + [(o, o) for o in OFICIOS],
    )
    tipo_documento = forms.ChoiceField(
        label="Tipo de documento",
        required=False,
        choices=TipoDocumento.OPCIONES,
        initial=TipoDocumento.CC,
    )
    tipo_aliado = forms.ChoiceField(
        label="Tipo de aliado", required=False,
        choices=[("", "Selecciona un tipo")] + [(t, t) for t in TIPOS_ALIADO],
    )
    anios_experiencia = forms.IntegerField(
        label="Años de experiencia", required=False, min_value=0, max_value=60
    )

    class Meta:
        model = Usuario
        fields = [
            "nombre", "correo", "rol", "telefono", "localidad", "barrio",
            "oficio", "anios_experiencia", "tarifa_hora", "cuenta_bancaria", "bio",
            "foto_perfil", "tipo_documento", "numero_documento", "documento", "selfie",
            "razon_social", "nit", "tipo_aliado", "direccion_negocio", "documento_legal",
            "acepta_terminos", "acepta_datos",
        ]
        labels = {
            "telefono": "Teléfono", "barrio": "Barrio", "tarifa_hora": "Tarifa por hora",
            "cuenta_bancaria": "Datos para recibir pagos", "bio": "Descripción",
            "foto_perfil": "Foto de perfil",
            "tipo_documento": "Tipo de documento",
            "numero_documento": "Número de documento",
            "documento": "Foto del documento", "selfie": "Selfie de verificación",
            "razon_social": "Razón social", "nit": "NIT",
            "direccion_negocio": "Dirección del negocio", "documento_legal": "Documento legal",
        }
        widgets = {
            "tipo_documento": forms.Select(attrs={"autocomplete": "off"}),
            "numero_documento": forms.TextInput(attrs={
                "inputmode": "numeric", "autocomplete": "off", "maxlength": 15,
            }),
            "telefono": forms.TextInput(attrs={
                "inputmode": "numeric", "autocomplete": "tel", "maxlength": 10,
            }),
            "nit": forms.TextInput(attrs={
                "inputmode": "numeric", "autocomplete": "off", "maxlength": 10,
            }),
            "barrio": forms.TextInput(attrs={"autocomplete": "address-line2", "maxlength": 100}),
            "direccion_negocio": forms.TextInput(attrs={
                "autocomplete": "street-address", "maxlength": 120,
            }),
        }

    # ---- Archivos: extensión, tipo MIME y contenido real ----
    def _validar(self, campo):
        archivo = self.cleaned_data.get(campo)
        # Solo se revisa lo que la persona acaba de subir: si el campo llega
        # con un archivo ya guardado, no hay que volver a leerlo del disco.
        if archivo and campo in self.files:
            validador = validar_foto_perfil if campo == "foto_perfil" else validar_archivo
            validador(archivo)
        return archivo

    def clean_documento(self):
        return self._validar("documento")

    def clean_selfie(self):
        return self._validar("selfie")

    def clean_foto_perfil(self):
        return self._validar("foto_perfil")

    def clean_documento_legal(self):
        return self._validar("documento_legal")

    # ---- Datos ya en uso ----
    def clean_nombre(self):
        return limpiar_nombre(self.cleaned_data["nombre"])

    def _excluir_propio(self, consulta):
        """No marca como duplicado el valor que ya tiene esta misma cuenta."""
        if self.instance and self.instance.pk:
            return consulta.exclude(pk=self.instance.pk)
        return consulta

    def clean_correo(self):
        correo = limpiar_correo(self.cleaned_data["correo"])
        if self._excluir_propio(
            Usuario.objects.filter(correo__iexact=correo)
        ).exists():
            # Mensaje neutro: no se confirma si la cuenta existe o no.
            raise ValidationError(
                "No pudimos usar este correo. Si ya tienes una cuenta, inicia sesión "
                "o recupera tu contraseña."
            )
        return correo

    def clean_telefono(self):
        telefono = self.cleaned_data.get("telefono") or None
        if telefono:
            telefono = limpiar_telefono(telefono)
            if self._excluir_propio(
                Usuario.objects.filter(telefono=telefono)
            ).exists():
                raise ValidationError(
                    "No pudimos usar este teléfono. Revisa el número o usa otro."
                )
        return telefono

    def clean_nit(self):
        nit = self.cleaned_data.get("nit") or None
        if nit:
            nit = limpiar_nit(nit)
            # Solo el aliado comercial conserva el NIT; para otros roles se descarta.
            rol = self.cleaned_data.get("rol") or self.data.get("rol")
            if (
                rol == Rol.ALIADO_COMERCIAL
                and self._excluir_propio(Usuario.objects.filter(nit=nit)).exists()
            ):
                raise ValidationError("No pudimos usar este NIT. Revisa el dato o usa otro.")
        return nit

    def _presente(self, datos, campo):
        """True si el campo llega en el formulario o ya estaba guardado.

        Los archivos no se reenvían cuando la persona edita una cuenta: si ya
        tiene foto/documento/selfie, el campo llega vacío pero sigue siendo válido.
        """
        valor = datos.get(campo)
        if valor is not None and valor != "" and valor is not False:
            return True
        actual = getattr(self.instance, campo, None)
        return bool(getattr(actual, "name", None))

    def _obligatorio(self, datos, campo, mensaje):
        if not self._presente(datos, campo):
            self.add_error(campo, mensaje)

    # ---- Reglas por rol ----
    def clean(self):
        datos = super().clean()
        rol = datos.get("rol")

        # El tipo de documento tiene un valor por defecto (cédula). Si el
        # formulario antiguo no lo envía, se asume CC; si llega un valor
        # manipulado, ChoiceField ya lo rechaza.
        if not self.data.get("tipo_documento"):
            datos["tipo_documento"] = TipoDocumento.CC

        pw, confirmar = datos.get("password"), datos.get("confirm_password")
        if "password" in datos:
            if not confirmar:
                self.add_error("confirm_password", "Debes confirmar la contraseña.")
            elif pw != confirmar:
                self.add_error("confirm_password", "Las contraseñas no coinciden.")

        if rol == Rol.TRABAJADOR:
            self._obligatorio(datos, "telefono", "El teléfono / WhatsApp de contacto es obligatorio")
            self._obligatorio(datos, "localidad", "Selecciona tu ciudad o zona de cobertura")
            self._obligatorio(datos, "oficio", "Selecciona tu oficio o especialidad")
            self._obligatorio(datos, "anios_experiencia", "Indica tus años de experiencia")
            self._obligatorio(datos, "cuenta_bancaria", "Los datos para recibir pagos son obligatorios")
            self._obligatorio(datos, "numero_documento", "El número de documento es obligatorio para trabajadores")
            self._obligatorio(datos, "foto_perfil", "La foto de perfil es obligatoria para trabajadores")
            self._obligatorio(datos, "documento", "Debes subir una foto de tu documento")
            self._obligatorio(datos, "selfie", "Debes subir una selfie de verificación")
            numero = datos.get("numero_documento")
            if numero:
                try:
                    datos["numero_documento"] = validar_numero_documento(
                        numero,
                        datos.get("tipo_documento") or TipoDocumento.CC,
                        self.instance.pk,
                    )
                except ValidationError as error:
                    self.add_error("numero_documento", error)
            for campo in ("razon_social", "nit", "tipo_aliado", "direccion_negocio", "documento_legal"):
                datos[campo] = None
        elif rol == Rol.ALIADO_COMERCIAL:
            self._obligatorio(datos, "razon_social", "La razón social es obligatoria")
            self._obligatorio(datos, "nit", "El NIT es obligatorio para aliados comerciales")
            self._obligatorio(datos, "tipo_aliado", "Selecciona el tipo de aliado")
            self._obligatorio(datos, "telefono", "El teléfono / WhatsApp comercial es obligatorio")
            self._obligatorio(datos, "direccion_negocio", "La dirección del negocio es obligatoria")
            self._obligatorio(datos, "documento_legal",
                              "Debes subir el documento legal del negocio (RUT o cámara de comercio)")
            for campo in ("oficio", "anios_experiencia", "tarifa_hora", "cuenta_bancaria",
                          "numero_documento", "documento", "selfie"):
                datos[campo] = None
        elif rol == Rol.CLIENTE:
            self._obligatorio(datos, "telefono", "El teléfono de contacto es obligatorio")
            self._obligatorio(datos, "localidad", "Selecciona tu localidad")
            for campo in ("oficio", "anios_experiencia", "tarifa_hora", "cuenta_bancaria",
                          "numero_documento", "documento", "selfie",
                          "razon_social", "nit", "tipo_aliado", "direccion_negocio", "documento_legal"):
                datos[campo] = None
        return datos

    def _preparar_usuario(self, usuario, conservar_aprobado=False):
        # Cliente y aliado quedan activos; el trabajador pasa por verificación.
        if usuario.rol == Rol.TRABAJADOR:
            if not (
                conservar_aprobado
                and usuario.estado_verificacion == EstadoVerificacion.APROBADO
            ):
                usuario.estado_verificacion = EstadoVerificacion.PENDIENTE
        else:
            usuario.estado_verificacion = EstadoVerificacion.APROBADO
        return usuario

    def _verificar_trabajador(self, usuario):
        """Dispara la comparación facial cuando el trabajador ya tiene sus archivos.

        Si la cuenta ya estaba aprobada no se vuelve a evaluar: completar un dato
        que faltaba no debe quitar una aprobación vigente.
        """
        if (
            usuario.rol == Rol.TRABAJADOR
            and usuario.estado_verificacion != EstadoVerificacion.APROBADO
            and usuario.documento
            and usuario.selfie
        ):
            from .verificacion_facial import evaluar_y_registrar

            self.resultado_verificacion = evaluar_y_registrar(usuario)

    def guardar_sin_password(
        self, commit=True, conservar_password=False, conservar_aprobado=False
    ):
        """Guarda los datos del formulario sin pedir contraseña.

        Se usa en las cuentas de Google. En un alta nueva la cuenta queda sin
        contraseña utilizable; al completar una cuenta ya existente se conserva
        la contraseña que tuviera (pudo haberse vinculado antes con Google).
        Reutiliza exactamente la misma limpieza y validación del registro normal.
        """
        usuario = super().save(commit=False)
        if not conservar_password:
            usuario.set_unusable_password()
        self._preparar_usuario(usuario, conservar_aprobado=conservar_aprobado)
        if commit:
            usuario.save()
            self._verificar_trabajador(usuario)
        return usuario

    def save(self, commit=True):
        usuario = super().save(commit=False)
        usuario.set_password(self.cleaned_data["password"])
        self._preparar_usuario(usuario)
        if commit:
            usuario.save()
            # Si subió documento y selfie, se intenta la verificación automática.
            # Sin credenciales de Face++ la estrategia es manual y queda PENDIENTE.
            self._verificar_trabajador(usuario)
        return usuario


class _RegistroSocialBase(RegistroForm):
    """Base del registro con Google: mismos campos y reglas que el registro normal.

    Quita la contraseña (la cuenta de Google no la usa) y bloquea el correo,
    porque lo aporta y lo verifica Google. La validación por rol se hereda de
    ``RegistroForm.clean()`` para no duplicar reglas.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields.pop("password", None)
        self.fields.pop("confirm_password", None)
        self.fields["correo"].disabled = True
        self.fields["rol"].choices = ROLES_SOCIALES
        for campo in ("barrio", "bio", "tarifa_hora"):
            self.fields[campo].widget.attrs["data-opcional"] = "1"
        for campo in CAMPOS_ARCHIVO:
            actual = getattr(self.instance, campo, None)
            if actual and getattr(actual, "name", ""):
                # El archivo ya está guardado: no se exige volver a subirlo.
                self.fields[campo].widget.attrs["data-existente"] = "1"

    def clean_rol(self):
        rol = self.cleaned_data["rol"]
        if rol not in {
            Rol.CLIENTE.value,
            Rol.TRABAJADOR.value,
            Rol.ALIADO_COMERCIAL.value,
        }:
            raise ValidationError(
                "Rol inválido: selecciona Cliente, Trabajador o Aliado comercial."
            )
        return rol


class SocialSignupForm(_RegistroSocialBase):
    """Alta de una cuenta nueva que llega desde Google.

    Use los mismos campos, la misma limpieza y las mismas reglas por rol que
    ``RegistroForm``. Si el trabajador no trae número de documento (o le faltan
    sus archivos), el formulario no es válido y la cuenta no se crea.
    """

    def __init__(self, *args, sociallogin=None, **kwargs):
        self.sociallogin = sociallogin
        if sociallogin is not None:
            kwargs.setdefault("instance", sociallogin.user)
        super().__init__(*args, **kwargs)
        correo_social = self._correo_social()
        if correo_social:
            # El correo de Google es la única fuente válida: se usa tanto para
            # mostrarlo como para crear la cuenta, aunque el usuario temporal de
            # allauth llegue sin el campo `correo` completo.
            self.fields["correo"].initial = correo_social
            self.initial["correo"] = correo_social
            self.instance.correo = correo_social

    def _correo_social(self):
        if not self.sociallogin:
            return ""
        return next(
            (
                direccion.email.strip().lower()
                for direccion in self.sociallogin.email_addresses
                if direccion.verified and direccion.email
            ),
            "",
        )

    def clean(self):
        datos = super().clean()
        correo_social = self._correo_social()
        correo = (datos.get("correo") or "").strip().lower()
        if not correo_social:
            self.add_error(
                None,
                "Google no confirmó tu correo. No podemos crear la cuenta.",
            )
        elif correo and correo != correo_social:
            self.add_error("correo", "El correo debe ser el mismo que verificó Google.")
        return datos

    def save(self, request, commit=True):
        """Guarda el usuario y lo vincula a la cuenta de Google de allauth."""
        usuario = self.guardar_sin_password(commit=False)
        usuario.save()
        # allauth guarda la cuenta social y el correo verificado. Se hace después
        # de tener el usuario para que el vínculo quede con la PK definitiva.
        self.sociallogin.user = usuario
        self.sociallogin.account.user = usuario
        self.sociallogin.save(request)
        self._verificar_trabajador(usuario)
        if usuario.rol == Rol.TRABAJADOR:
            from django.contrib import messages

            from .verificacion_facial import mensaje_resultado

            resultado = getattr(self, "resultado_verificacion", None)
            if resultado is not None:
                messages.success(
                    request,
                    f"Registro exitoso. {mensaje_resultado(resultado.resultado)}",
                )
            else:
                messages.success(
                    request,
                    "Registro exitoso. Tu verificación quedó pendiente de revisión.",
                )
        return usuario

    def try_save(self, request):
        """allauth espera ``(usuario, respuesta)``; aquí no hay conflicto previo."""
        return self.save(request), None


class CompletarRegistroForm(_RegistroSocialBase):
    """Completa los datos de una cuenta de Google ya creada.

    No crea usuarios nuevos ni cambia el rol elegido: solo rellena lo que falte
    (documento, teléfono, datos del negocio, etc.) y vuelve a aplicar la misma
    verificación del trabajador.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # El rol y el correo ya están decididos en esta cuenta.
        self.fields["rol"].disabled = True

    def save(self, commit=True):
        return self.guardar_sin_password(
            commit=commit, conservar_password=True, conservar_aprobado=True
        )


# ============================================================ Cuenta y seguridad
class RecuperarPasswordForm(forms.Form):
    """Pide el correo para enviar el enlace de recuperacion."""

    correo = forms.EmailField(
        label="Correo registrado",
        widget=forms.EmailInput(attrs={"autocomplete": "email", "autofocus": True}),
    )

    def clean_correo(self):
        return limpiar_correo(self.cleaned_data["correo"])


class RestablecerPasswordForm(forms.Form):
    """Nueva contrasena, usando el token que llega en el enlace del correo."""

    token = forms.CharField(widget=forms.HiddenInput)
    password = forms.CharField(
        label="Nueva contraseña",
        min_length=10,
        max_length=64,
        strip=False,
        validators=[validar_password],
        widget=forms.PasswordInput(attrs={
            "autocomplete": "new-password", "maxlength": 64, "minlength": 10,
            "data-fortaleza": "fortalezaRestablecer",
        }),
    )
    confirmar_password = forms.CharField(
        label="Confirmar contraseña",
        min_length=10,
        max_length=64,
        strip=False,
        widget=forms.PasswordInput(attrs={
            "autocomplete": "new-password", "maxlength": 64, "minlength": 10,
            "data-igual-a": "id_password", "data-mensaje": "Las contraseñas no coinciden.",
        }),
    )

    def clean(self):
        datos = super().clean()
        nueva = datos.get("password")
        confirmar = datos.get("confirmar_password")
        if nueva and confirmar and nueva != confirmar:
            self.add_error("confirmar_password", "Las contraseñas no coinciden.")
        return datos


class CambiarPasswordForm(forms.Form):
    """Cambio de contrasena desde la cuenta.

    `forzado=True` se usa cuando el sistema obliga el cambio: no se pide la
    contrasena actual (puede estar vencida por la politica nueva).
    """

    password_actual = forms.CharField(
        label="Contraseña actual",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )
    password_nueva = forms.CharField(
        label="Nueva contraseña",
        min_length=10,
        max_length=64,
        strip=False,
        validators=[validar_password],
        widget=forms.PasswordInput(attrs={
            "autocomplete": "new-password", "maxlength": 64, "minlength": 10,
            "data-fortaleza": "fortalezaCambio",
        }),
    )
    confirmar_password = forms.CharField(
        label="Confirmar contraseña",
        min_length=10,
        max_length=64,
        strip=False,
        widget=forms.PasswordInput(attrs={
            "autocomplete": "new-password", "maxlength": 64, "minlength": 10,
            "data-igual-a": "id_password_nueva", "data-mensaje": "Las contraseñas no coinciden.",
        }),
    )

    def __init__(self, *args, usuario=None, forzado=False, **kwargs):
        self.usuario = usuario
        self.forzado = forzado
        super().__init__(*args, **kwargs)
        if forzado:
            self.fields["password_actual"].required = False
            self.fields["password_actual"].widget = forms.HiddenInput()

    def clean_password_actual(self):
        if self.forzado:
            return ""
        actual = self.cleaned_data.get("password_actual", "")
        if not self.usuario or not self.usuario.check_password(actual):
            raise ValidationError("La contraseña actual es incorrecta.")
        return actual

    def clean(self):
        datos = super().clean()
        nueva = datos.get("password_nueva")
        confirmar = datos.get("confirmar_password")
        if nueva and confirmar and nueva != confirmar:
            self.add_error("confirmar_password", "Las contraseñas no coinciden.")
        return datos


class PerfilForm(forms.ModelForm):
    """Datos basicos y foto que el usuario puede cambiar de su propio perfil."""

    class Meta:
        model = Usuario
        fields = ["nombre", "correo", "telefono", "localidad", "barrio", "foto_perfil"]
        labels = {
            "nombre": "Nombre completo",
            "correo": "Correo",
            "telefono": "Teléfono",
            "localidad": "Localidad",
            "barrio": "Barrio",
            "foto_perfil": "Foto de perfil",
        }
        widgets = {
            "nombre": forms.TextInput(attrs={
                "autocomplete": "name", "maxlength": 60, "minlength": 2,
            }),
            "correo": forms.EmailInput(attrs={"autocomplete": "email", "maxlength": 254}),
            "telefono": forms.TextInput(attrs={
                "inputmode": "numeric", "autocomplete": "tel", "maxlength": 10,
            }),
            "barrio": forms.TextInput(attrs={"autocomplete": "address-line2", "maxlength": 100}),
            "foto_perfil": forms.FileInput(attrs={
                "accept": "image/jpeg,image/png,image/webp", "data-foto-perfil": True,
                "data-vista-preview": "previewFotoPerfil",
                "data-vista-estado": "estadoFotoPerfil",
            }),
        }

    def clean_nombre(self):
        return limpiar_nombre(self.cleaned_data["nombre"])

    def clean_correo(self):
        correo = limpiar_correo(self.cleaned_data["correo"])
        repetido = Usuario.objects.filter(correo__iexact=correo).exclude(pk=self.instance.pk)
        if repetido.exists():
            raise ValidationError("Este correo ya está registrado con otra cuenta.")
        return correo

    def clean_telefono(self):
        telefono = (self.cleaned_data.get("telefono") or "").strip()
        if not telefono:
            return None
        telefono = limpiar_telefono(telefono)
        repetido = Usuario.objects.filter(telefono=telefono).exclude(pk=self.instance.pk)
        if repetido.exists():
            raise ValidationError("Este teléfono ya está registrado con otra cuenta.")
        return telefono

    def clean_localidad(self):
        localidad = (self.cleaned_data.get("localidad") or "").strip()
        if localidad and localidad not in set(LOCALIDADES):
            raise ValidationError("Selecciona una localidad válida.")
        return localidad

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if (
            getattr(self.instance, "rol", None) == Rol.TRABAJADOR
            and not (self.instance.foto_perfil and self.instance.foto_perfil.name)
        ):
            self.fields["foto_perfil"].widget.attrs["required"] = True
            self.fields["foto_perfil"].widget.attrs["data-mensaje"] = (
                "La foto de perfil es obligatoria para trabajadores."
            )

    def clean_foto_perfil(self):
        foto = self.cleaned_data.get("foto_perfil")
        if foto and "foto_perfil" in self.files:
            validar_foto_perfil(foto)
        return foto

    def clean(self):
        datos = super().clean()
        if getattr(self.instance, "rol", None) == Rol.TRABAJADOR:
            foto_nueva = datos.get("foto_perfil")
            foto_actual = self.instance.foto_perfil
            if not foto_nueva and not (foto_actual and foto_actual.name):
                self.add_error(
                    "foto_perfil",
                    "Los trabajadores deben tener una foto de perfil visible para los clientes.",
                )
        return datos


class CoberturaForm(forms.ModelForm):
    """Zona, oficios y horario en que trabaja un trabajador."""

    localidades = forms.MultipleChoiceField(
        label="Localidades de cobertura",
        required=False,
        choices=[(nombre, nombre) for nombre in LOCALIDADES],
        widget=forms.CheckboxSelectMultiple,
    )
    categorias = forms.MultipleChoiceField(
        label="Especialidades",
        required=False,
        choices=CategoriaServicio.choices,
        widget=forms.CheckboxSelectMultiple,
    )

    class Meta:
        model = CoberturaTrabajador
        fields = ["radio_km", "localidades", "categorias", "disponible", "hora_inicio", "hora_fin"]
        labels = {
            "radio_km": "Radio de cobertura (km)",
            "disponible": "Estoy disponible ahora",
            "hora_inicio": "Hora de inicio",
            "hora_fin": "Hora de fin",
        }
        widgets = {
            "radio_km": forms.NumberInput(attrs={"min": 1, "max": 50, "step": "0.5"}),
            "hora_inicio": forms.TimeInput(attrs={"type": "time"}),
            "hora_fin": forms.TimeInput(attrs={"type": "time"}),
        }

    def clean_radio_km(self):
        radio = self.cleaned_data["radio_km"]
        if radio <= 0:
            raise ValidationError("El radio de cobertura debe ser mayor a 0 km.")
        if radio > 50:
            raise ValidationError("El radio de cobertura no puede superar 50 km.")
        return radio

    def clean(self):
        datos = super().clean()
        inicio = datos.get("hora_inicio")
        fin = datos.get("hora_fin")
        if inicio and fin and fin < inicio:
            self.add_error("hora_fin", "La hora de fin debe ser posterior a la hora de inicio.")
        return datos
