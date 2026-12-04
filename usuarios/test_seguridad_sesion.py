"""Pruebas de las correcciones de seguridad de cuenta y sesión.

Cubre:
  - Las pantallas de cuenta de allauth quedan cerradas (solo sigue Google).
  - El login avisa cuando ya hay una sesión abierta y no cambia de cuenta.
  - Las respuestas de usuarios autenticados llevan ``Cache-Control: no-store``.
  - Un bloqueo temporal también impide entrar por Google.
"""
from datetime import timedelta

from django.contrib.messages.storage.fallback import FallbackStorage
from django.contrib.sessions.backends.db import SessionStore
from django.test import RequestFactory, TestCase, override_settings
from django.urls import resolve, reverse
from django.utils import timezone

from allauth.account.models import EmailAddress
from allauth.core.exceptions import ImmediateHttpResponse
from allauth.socialaccount.models import SocialAccount, SocialLogin

from .adaptadores import AdaptadorSocial
from .models import EstadoVerificacion, Rol, Usuario

PASSWORD = "Clave1234!"


def crear_usuario(correo, rol=Rol.CLIENTE, **extra):
    extra.setdefault("estado_verificacion", EstadoVerificacion.APROBADO)
    return Usuario.objects.create_user(
        correo, PASSWORD, nombre="Persona de Prueba", rol=rol, **extra
    )


class RutasAllauthCerradasTests(TestCase):
    def test_login_de_allauth_redirige_al_login_propio(self):
        respuesta = self.client.get("/accounts/login/")

        self.assertRedirects(
            respuesta,
            reverse("usuarios:login"),
            fetch_redirect_response=False,
        )

    def test_signup_de_allauth_redirige_al_registro_propio(self):
        respuesta = self.client.get("/accounts/signup/")

        self.assertRedirects(
            respuesta,
            reverse("usuarios:registro"),
            fetch_redirect_response=False,
        )

    def test_reset_de_allauth_redirige_al_recuperar_propio(self):
        respuesta = self.client.get("/accounts/password/reset/")

        self.assertRedirects(
            respuesta,
            reverse("usuarios:recuperar_password"),
            fetch_redirect_response=False,
        )

    def test_conserva_el_parametro_next(self):
        respuesta = self.client.get("/accounts/login/", {"next": "/perfil"})

        self.assertRedirects(
            respuesta,
            f"{reverse('usuarios:login')}?next=/perfil",
            fetch_redirect_response=False,
        )

    def test_no_se_puede_iniciar_por_codigo_sin_iniciar_el_flujo(self):
        crear_usuario("codigo@example.test")

        self.client.post(
            "/accounts/login/code/confirm/", {"code": "AAAA-BBBB"}
        )

        self.assertNotIn("_auth_user_id", self.client.session)

    def test_el_callback_de_google_sigue_resolviendo(self):
        self.assertEqual(
            resolve("/accounts/google/login/").url_name, "google_login"
        )
        self.assertEqual(
            resolve("/accounts/google/login/callback/").url_name,
            "google_callback",
        )

    @override_settings(
        GOOGLE_CLIENT_ID="id-de-prueba", GOOGLE_CLIENT_SECRET="secreto"
    )
    def test_el_boton_de_google_apunta_al_proveedor(self):
        respuesta = self.client.get(reverse("usuarios:login"))

        self.assertContains(respuesta, reverse("google_login"))
        self.assertEqual(
            resolve(reverse("google_login")).url_name, "google_login"
        )

    @override_settings(
        GOOGLE_CLIENT_ID="id-de-prueba", GOOGLE_CLIENT_SECRET="secreto"
    )
    def test_el_post_de_google_redirige_al_proveedor(self):
        respuesta = self.client.post(reverse("google_login"))

        self.assertEqual(respuesta.status_code, 302)
        self.assertIn("accounts.google.com", respuesta["Location"])


class AvisoSesionAbiertaTests(TestCase):
    def test_intentar_entrar_con_otra_cuenta_avisa_y_no_cambia(self):
        persona_a = crear_usuario("a@example.test")
        persona_b = crear_usuario("b@example.test")
        self.client.force_login(persona_a)

        respuesta = self.client.post(
            reverse("usuarios:login"),
            {"username": persona_b.correo, "password": PASSWORD},
            follow=True,
        )

        self.assertContains(respuesta, "Ya tienes una sesión abierta como")
        self.assertContains(respuesta, persona_a.nombre)
        self.assertEqual(int(self.client.session["_auth_user_id"]), persona_a.id)

    def test_login_normal_sigue_funcionando(self):
        persona = crear_usuario("normal@example.test")

        respuesta = self.client.post(
            reverse("usuarios:login"),
            {"username": persona.correo, "password": PASSWORD},
        )

        self.assertRedirects(
            respuesta,
            reverse("solicitudes:nueva"),
            fetch_redirect_response=False,
        )
        self.assertEqual(int(self.client.session["_auth_user_id"]), persona.id)


class CacheNoStoreTests(TestCase):
    def test_las_paginas_autenticadas_no_se_cachean(self):
        persona = crear_usuario("cache@example.test")
        self.client.force_login(persona)

        for nombre in (
            "usuarios:perfil",
            "usuarios:panel",
            "solicitudes:mis_solicitudes",
        ):
            with self.subTest(vista=nombre):
                respuesta = self.client.get(reverse(nombre))
                self.assertEqual(respuesta.status_code, 200)
                self.assertIn("no-store", respuesta["Cache-Control"])

    def test_la_pagina_publica_conserva_su_cache(self):
        respuesta = self.client.get(reverse("usuarios:inicio"))

        self.assertNotIn("no-store", respuesta.get("Cache-Control", ""))


class BloqueoTemporalGoogleTests(TestCase):
    def _request(self):
        request = RequestFactory().get("/")
        request.session = SessionStore()
        request._messages = FallbackStorage(request)
        return request

    def _sociallogin(self, usuario):
        sociallogin = SocialLogin(
            account=SocialAccount(
                provider="google", uid="google-temporal", extra_data={}
            ),
            email_addresses=[
                EmailAddress(
                    email=usuario.correo, verified=True, primary=True
                )
            ],
        )
        sociallogin.user = usuario
        return sociallogin

    def test_cuenta_vinculada_con_bloqueo_temporal_no_entra_por_google(self):
        persona = crear_usuario(
            "temporal@example.test",
            bloqueado_hasta=timezone.now() + timedelta(minutes=10),
        )

        with self.assertRaises(ImmediateHttpResponse):
            AdaptadorSocial().pre_social_login(
                self._request(), self._sociallogin(persona)
            )
