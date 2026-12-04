"""Pruebas del inicio de sesión con Google y del bloqueo de trabajadores no aprobados."""
import shutil
import tempfile
from unittest import mock

from django.contrib.messages.storage.fallback import FallbackStorage
from django.contrib.sessions.backends.db import SessionStore
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from allauth.account.models import EmailAddress
from allauth.core.exceptions import ImmediateHttpResponse
from allauth.socialaccount.models import SocialAccount, SocialLogin

from pagos import suscripcion
from pagos.servicios import ErrorPago
from solicitudes.finalizacion import finalizar_trabajo
from solicitudes.models import CategoriaServicio, EstadoSolicitud, Solicitud
from solicitudes.servicios import ErrorSolicitud, liberar

from .adaptadores import AdaptadorSocial, destino_seguro
from .forms import SocialSignupForm
from .models import EstadoVerificacion, Rol, Usuario, Verificacion

PASSWORD = "Clave1234"
MEDIA_TEMPORAL = tempfile.mkdtemp()

# PNG real de 1x1: la validación revisa el contenido, no solo la extensión.
PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010802000000907753de"
    "0000000c49444154789c63f8ffff3f0005fe02fe0def46b80000000049454e44ae426082"
)


def tearDownModule():
    shutil.rmtree(MEDIA_TEMPORAL, ignore_errors=True)


def imagen(nombre="foto.png"):
    return SimpleUploadedFile(nombre, PNG, content_type="image/png")


def _request():
    request = RequestFactory().get("/")
    request.session = SessionStore()
    request._messages = FallbackStorage(request)
    return request


def _sociallogin(correo, verificado=True, uid="google-123"):
    sociallogin = SocialLogin(
        account=SocialAccount(provider="google", uid=uid, extra_data={}),
        email_addresses=[
            EmailAddress(email=correo, verified=verificado, primary=True)
        ],
    )
    # Es el usuario temporal que crea allauth antes de mostrar el formulario de rol.
    sociallogin.user = Usuario(correo=correo, nombre="", rol=Rol.CLIENTE)
    return sociallogin


def _datos_formulario(correo, rol):
    datos = {
        "correo": correo,
        "nombre": "Persona de Google",
        "rol": rol,
        "telefono": "3001234567",
        "localidad": "Chapinero",
        "acepta_terminos": True,
        "acepta_datos": True,
    }
    if rol == Rol.TRABAJADOR:
        datos.update({
            "oficio": "Plomería",
            "anios_experiencia": 3,
            "cuenta_bancaria": "Banco de prueba · Ahorros · 1234567890",
            "tipo_documento": "CC",
            "numero_documento": "1020304050",
        })
    elif rol == Rol.ALIADO_COMERCIAL:
        datos.update({
            "razon_social": "Ferretería de prueba SAS",
            "nit": "9001234566",
            "tipo_aliado": "Ferretería",
            "direccion_negocio": "Calle 1 # 2-3",
        })
    return datos


def _archivos(rol):
    if rol == Rol.TRABAJADOR:
        return {
            "foto_perfil": imagen("perfil.png"),
            "documento": imagen("documento.png"),
            "selfie": imagen("selfie.png"),
        }
    if rol == Rol.ALIADO_COMERCIAL:
        return {"documento_legal": imagen("rut.png")}
    return {}


@override_settings(MEDIA_ROOT=MEDIA_TEMPORAL)
class RegistroSocialTests(TestCase):
    def _guardar(self, correo, rol, verificado=True):
        sociallogin = _sociallogin(correo, verificado=verificado)
        form = SocialSignupForm(
            data=_datos_formulario(correo, rol),
            files=_archivos(rol),
            sociallogin=sociallogin,
        )
        self.assertTrue(form.is_valid(), form.errors)
        return form.save(_request())

    def test_trabajador_nuevo_por_google_queda_pendiente(self):
        usuario = self._guardar("trabajador.google@example.com", Rol.TRABAJADOR)

        self.assertEqual(usuario.rol, Rol.TRABAJADOR)
        self.assertEqual(usuario.estado_verificacion, EstadoVerificacion.PENDIENTE)
        self.assertFalse(usuario.has_usable_password())
        self.assertTrue(
            Verificacion.objects.filter(trabajador=usuario).exists()
        )
        self.assertEqual(
            destino_seguro(usuario), reverse("verificacion:reintentar")
        )

    def test_trabajador_por_google_sin_numero_no_se_crea(self):
        sociallogin = _sociallogin("trabajador.sin.numero@example.com")
        datos = _datos_formulario(
            "trabajador.sin.numero@example.com", Rol.TRABAJADOR
        )
        datos.pop("numero_documento")

        form = SocialSignupForm(
            data=datos,
            files=_archivos(Rol.TRABAJADOR),
            sociallogin=sociallogin,
        )

        self.assertFalse(form.is_valid())
        self.assertIn("numero_documento", form.errors)
        self.assertFalse(
            Usuario.objects.filter(
                correo="trabajador.sin.numero@example.com"
            ).exists()
        )
        self.assertFalse(
            SocialAccount.objects.filter(uid=sociallogin.account.uid).exists()
        )

    @mock.patch("usuarios.verificacion_facial.evaluar_y_registrar")
    def test_trabajador_por_google_con_documento_dispara_la_verificacion(
        self, evaluar
    ):
        sociallogin = _sociallogin("trabajador.verifica@example.com")
        form = SocialSignupForm(
            data=_datos_formulario(
                "trabajador.verifica@example.com", Rol.TRABAJADOR
            ),
            files=_archivos(Rol.TRABAJADOR),
            sociallogin=sociallogin,
        )

        self.assertTrue(form.is_valid(), form.errors)
        usuario = form.save(_request())

        evaluar.assert_called_once_with(usuario)
        self.assertEqual(usuario.rol, Rol.TRABAJADOR)
        self.assertEqual(usuario.estado_verificacion, EstadoVerificacion.PENDIENTE)

    def test_cliente_por_google_pide_sus_campos_obligatorios(self):
        sociallogin = _sociallogin("cliente.incompleto@example.com")
        datos = _datos_formulario("cliente.incompleto@example.com", Rol.CLIENTE)
        datos.pop("telefono")
        datos.pop("localidad")

        form = SocialSignupForm(data=datos, sociallogin=sociallogin)

        self.assertFalse(form.is_valid())
        self.assertIn("telefono", form.errors)
        self.assertIn("localidad", form.errors)
        self.assertFalse(
            Usuario.objects.filter(
                correo="cliente.incompleto@example.com"
            ).exists()
        )

    def test_aliado_por_google_pide_sus_campos_obligatorios(self):
        sociallogin = _sociallogin("aliado.incompleto@example.com")
        datos = _datos_formulario(
            "aliado.incompleto@example.com", Rol.ALIADO_COMERCIAL
        )
        for campo in (
            "razon_social",
            "nit",
            "tipo_aliado",
            "direccion_negocio",
        ):
            datos.pop(campo)

        form = SocialSignupForm(data=datos, sociallogin=sociallogin)

        self.assertFalse(form.is_valid())
        for campo in (
            "razon_social",
            "nit",
            "tipo_aliado",
            "direccion_negocio",
            "documento_legal",
        ):
            self.assertIn(campo, form.errors)
        self.assertFalse(
            Usuario.objects.filter(
                correo="aliado.incompleto@example.com"
            ).exists()
        )

    def test_cliente_nuevo_por_google_queda_aprobado(self):
        usuario = self._guardar("cliente.google@example.com", Rol.CLIENTE)

        self.assertEqual(usuario.rol, Rol.CLIENTE)
        self.assertEqual(usuario.estado_verificacion, EstadoVerificacion.APROBADO)
        self.assertFalse(usuario.has_usable_password())
        self.assertEqual(destino_seguro(usuario), reverse("solicitudes:nueva"))

    def test_aliado_nuevo_por_google_queda_aprobado_igual_que_el_registro_normal(self):
        usuario = self._guardar("aliado.google@example.com", Rol.ALIADO_COMERCIAL)

        self.assertEqual(usuario.rol, Rol.ALIADO_COMERCIAL)
        self.assertEqual(usuario.estado_verificacion, EstadoVerificacion.APROBADO)
        self.assertFalse(usuario.has_usable_password())
        self.assertEqual(destino_seguro(usuario), reverse("anuncios:mios"))

    def test_administrador_no_se_puede_elegir_por_google(self):
        sociallogin = _sociallogin("admin.google@example.com")
        form = SocialSignupForm(sociallogin=sociallogin)
        valores = {valor for valor, _ in form.fields["rol"].choices}
        self.assertNotIn(Rol.ADMINISTRADOR.value, valores)

        form = SocialSignupForm(
            data=_datos_formulario("admin.google@example.com", Rol.ADMINISTRADOR),
            sociallogin=sociallogin,
        )

        self.assertFalse(form.is_valid())
        self.assertIn("rol", form.errors)
        self.assertFalse(
            Usuario.objects.filter(correo="admin.google@example.com").exists()
        )

    def test_google_sin_correo_verificado_no_crea_cuenta(self):
        sociallogin = _sociallogin("sin.verificar@example.com", verificado=False)
        form = SocialSignupForm(
            data=_datos_formulario("sin.verificar@example.com", Rol.CLIENTE),
            sociallogin=sociallogin,
        )

        self.assertFalse(form.is_valid())
        self.assertFalse(
            Usuario.objects.filter(correo="sin.verificar@example.com").exists()
        )


@override_settings(MEDIA_ROOT=MEDIA_TEMPORAL)
class CuentaGoogleIncompletaTests(TestCase):
    def _cuenta_incompleta(self):
        usuario = Usuario.objects.create_user(
            "google.viejo@example.com",
            None,
            nombre="Cuenta Google Antigua",
            rol=Rol.TRABAJADOR,
        )
        SocialAccount.objects.create(
            user=usuario, provider="google", uid="google-viejo"
        )
        return usuario

    def test_cuenta_google_incompleta_se_redirige_a_completar_datos(self):
        usuario = self._cuenta_incompleta()
        self.client.force_login(usuario)

        respuesta = self.client.get(reverse("usuarios:panel"))

        self.assertRedirects(respuesta, reverse("usuarios:completar_registro"))

    def test_completar_datos_conserva_la_contrasena_local_vinculada(self):
        usuario = Usuario.objects.create_user(
            "cuenta.mixta@example.com",
            PASSWORD,
            nombre="Cuenta Mixta",
            rol=Rol.CLIENTE,
        )
        SocialAccount.objects.create(
            user=usuario, provider="google", uid="google-mixto"
        )
        self.client.force_login(usuario)

        respuesta = self.client.post(
            reverse("usuarios:completar_registro"),
            {
                "correo": "cuenta.mixta@example.com",
                "nombre": "Cuenta Mixta",
                "rol": Rol.CLIENTE.value,
                "telefono": "3009998888",
                "localidad": "Chapinero",
                "acepta_terminos": True,
                "acepta_datos": True,
            },
        )

        self.assertEqual(respuesta.status_code, 302)
        usuario.refresh_from_db()
        self.assertTrue(usuario.has_usable_password())
        self.assertTrue(usuario.check_password(PASSWORD))

    def test_completar_datos_actualiza_la_misma_cuenta_sin_duplicarla(self):
        usuario = self._cuenta_incompleta()
        self.client.force_login(usuario)

        respuesta = self.client.post(
            reverse("usuarios:completar_registro"),
            {
                **_datos_formulario(
                    "google.viejo@example.com", Rol.TRABAJADOR
                ),
                "correo": "google.viejo@example.com",
                **_archivos(Rol.TRABAJADOR),
            },
        )

        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(
            Usuario.objects.filter(correo="google.viejo@example.com").count(), 1
        )
        usuario.refresh_from_db()
        self.assertEqual(usuario.numero_documento, "1020304050")
        self.assertEqual(usuario.rol, Rol.TRABAJADOR)
        self.assertEqual(usuario.estado_verificacion, EstadoVerificacion.PENDIENTE)


class VinculacionGoogleTests(TestCase):
    def setUp(self):
        self.adaptador = AdaptadorSocial()

    def test_correo_existente_se_vincula_sin_duplicar_y_conserva_password(self):
        existente = Usuario.objects.create_user(
            "existente@example.com",
            PASSWORD,
            nombre="Cuenta Existente",
            rol=Rol.CLIENTE,
        )
        sociallogin = _sociallogin("existente@example.com", uid="google-existente")

        self.adaptador.pre_social_login(_request(), sociallogin)
        existente.refresh_from_db()

        self.assertEqual(
            Usuario.objects.filter(correo__iexact="existente@example.com").count(), 1
        )
        self.assertEqual(sociallogin.user, existente)
        cuenta = SocialAccount.objects.get(provider="google", uid="google-existente")
        self.assertEqual(cuenta.user, existente)
        # El vínculo manual no debe borrar la contraseña local (wipe_password).
        self.assertTrue(existente.has_usable_password())

    def test_correo_existente_no_verificado_no_se_vincula(self):
        Usuario.objects.create_user(
            "no.verificado@example.com",
            PASSWORD,
            nombre="Cuenta Existente",
            rol=Rol.CLIENTE,
        )
        sociallogin = _sociallogin("no.verificado@example.com", verificado=False)

        with self.assertRaises(ImmediateHttpResponse):
            self.adaptador.pre_social_login(_request(), sociallogin)

        self.assertFalse(
            SocialAccount.objects.filter(provider="google", uid="google-123").exists()
        )

    def test_cuenta_administradora_no_se_vincula_por_google(self):
        Usuario.objects.create_superuser(
            "admin@example.com", PASSWORD, nombre="Administrador"
        )
        sociallogin = _sociallogin("admin@example.com")

        with self.assertRaises(ImmediateHttpResponse):
            self.adaptador.pre_social_login(_request(), sociallogin)

        self.assertFalse(
            SocialAccount.objects.filter(provider="google", uid="google-123").exists()
        )

    def test_cuenta_bloqueada_no_entra_por_google(self):
        Usuario.objects.create_user(
            "bloqueada@example.com",
            PASSWORD,
            nombre="Cuenta Bloqueada",
            rol=Rol.CLIENTE,
            bloqueado=True,
        )
        sociallogin = _sociallogin("bloqueada@example.com")

        with self.assertRaises(ImmediateHttpResponse):
            self.adaptador.pre_social_login(_request(), sociallogin)

        self.assertFalse(
            SocialAccount.objects.filter(provider="google", uid="google-123").exists()
        )

    def test_cuenta_con_bloqueo_temporal_no_entra_por_google(self):
        from datetime import timedelta

        from django.utils import timezone

        Usuario.objects.create_user(
            "temporal@example.com",
            PASSWORD,
            nombre="Cuenta Bloqueada Temporalmente",
            rol=Rol.CLIENTE,
            bloqueado_hasta=timezone.now() + timedelta(minutes=10),
        )
        sociallogin = _sociallogin("temporal@example.com")

        with self.assertRaises(ImmediateHttpResponse):
            self.adaptador.pre_social_login(_request(), sociallogin)

        self.assertFalse(
            SocialAccount.objects.filter(provider="google", uid="google-123").exists()
        )


class BotonGoogleTests(TestCase):
    @override_settings(GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET="")
    def test_sin_credenciales_no_se_muestra_el_boton(self):
        for nombre in ("usuarios:login", "usuarios:registro"):
            with self.subTest(vista=nombre):
                respuesta = self.client.get(reverse(nombre))
                self.assertNotContains(respuesta, "Continuar con Google")

    @override_settings(GOOGLE_CLIENT_ID="id-de-prueba", GOOGLE_CLIENT_SECRET="secreto")
    def test_con_credenciales_se_muestra_el_boton_en_login_y_registro(self):
        for nombre in ("usuarios:login", "usuarios:registro"):
            with self.subTest(vista=nombre):
                respuesta = self.client.get(reverse(nombre))
                self.assertContains(respuesta, "Continuar con Google")
                self.assertContains(respuesta, reverse("google_login"))

    def test_url_de_callback_configurada(self):
        self.assertEqual(
            reverse("google_callback"), "/accounts/google/login/callback/"
        )


class TrabajadorNoAprobadoTests(TestCase):
    def setUp(self):
        self.cliente = Usuario.objects.create_user(
            "cliente.gate@example.com",
            PASSWORD,
            nombre="Cliente",
            rol=Rol.CLIENTE,
            estado_verificacion=EstadoVerificacion.APROBADO,
        )
        self.pendiente = Usuario.objects.create_user(
            "pendiente.gate@example.com",
            PASSWORD,
            nombre="Trabajador Pendiente",
            rol=Rol.TRABAJADOR,
            estado_verificacion=EstadoVerificacion.PENDIENTE,
        )
        self.solicitud = Solicitud.objects.create(
            cliente=self.cliente,
            descripcion="Servicio para probar el bloqueo",
            categoria=CategoriaServicio.PLOMERIA,
            localidad="Chapinero",
            barrio="Marly",
            precio_ofertado=50000,
            estado=EstadoSolicitud.PENDIENTE,
            codigo_finalizacion="ABC234",
        )

    def test_no_ve_solicitudes_y_se_le_pide_verificarse(self):
        self.client.force_login(self.pendiente)

        respuesta = self.client.get(reverse("solicitudes:disponibles"))

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Completa tu verificación de identidad")
        self.assertNotContains(respuesta, "Servicio para probar el bloqueo")

    def test_todas_las_pantallas_de_trabajador_quedan_bloqueadas(self):
        self.client.force_login(self.pendiente)

        for nombre in (
            "solicitudes:disponibles",
            "solicitudes:mis_trabajos",
            "solicitudes:historial_trabajos",
            "usuarios:cobertura",
            "pagos:ingresos",
            "pagos:suscripcion",
        ):
            with self.subTest(vista=nombre):
                respuesta = self.client.get(reverse(nombre))
                self.assertEqual(respuesta.status_code, 200)
                self.assertContains(
                    respuesta, "Completa tu verificación de identidad"
                )

    def test_no_puede_aceptar_una_solicitud(self):
        self.client.force_login(self.pendiente)

        respuesta = self.client.post(
            reverse("solicitudes:aceptar", args=[self.solicitud.id])
        )

        self.assertRedirects(respuesta, reverse("verificacion:reintentar"))
        self.solicitud.refresh_from_db()
        self.assertEqual(self.solicitud.estado, EstadoSolicitud.PENDIENTE)
        self.assertIsNone(self.solicitud.trabajador)

    def test_servicios_de_trabajador_rechazan_cuenta_pendiente(self):
        self.solicitud.estado = EstadoSolicitud.ACEPTADA
        self.solicitud.trabajador = self.pendiente
        self.solicitud.save(update_fields=["estado", "trabajador"])

        with self.assertRaisesMessage(ErrorSolicitud, "verificación APROBADA"):
            liberar(self.solicitud.id, self.pendiente)

        with self.assertRaisesMessage(ErrorSolicitud, "verificación APROBADA"):
            finalizar_trabajo(
                self.solicitud.id, self.pendiente, "ABC234", evidencia=None
            )

        with self.assertRaisesMessage(ErrorPago, "verificación APROBADA"):
            suscripcion.contratar(self.pendiente)
