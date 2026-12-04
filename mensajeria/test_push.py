"""Pruebas de las notificaciones push (FCM) y sus endpoints."""
import sys
import types
from unittest import mock

from django.test import TestCase, override_settings
from django.urls import reverse

from .models import DispositivoNotificacion, Notificacion
from usuarios.models import Rol, Usuario
from .push import (
    contar_dispositivos,
    eliminar_tokens,
    enviar_push,
    registrar_token,
    web_configurada,
)
from .servicios import crear_notificacion

PASSWORD = "Clave1234"
# Ruta simbólica: las pruebas reemplazan `_aplicacion`, así que nunca se lee.
CREDENCIALES_FALSAS = "credenciales-falsas.json"


def crear_usuario(correo="cliente@example.com", rol=Rol.CLIENTE):
    return Usuario.objects.create_user(
        correo, PASSWORD, nombre=correo.split("@")[0], rol=rol
    )


class MensajeriaFalsa:
    """Imita el módulo firebase_admin.messaging sin llamar a internet."""

    def __init__(self):
        self.enviados = []

    def Message(self, **datos):
        return datos

    def Notification(self, **datos):
        return datos

    def send(self, mensaje):
        self.enviados.append(mensaje)


class TokensTests(TestCase):
    def setUp(self):
        self.usuario = crear_usuario()

    def test_registrar_token_lo_guarda_una_sola_vez(self):
        self.assertEqual(registrar_token(self.usuario, "token-1"), 1)
        self.assertEqual(registrar_token(self.usuario, "token-1"), 1)
        self.assertEqual(DispositivoNotificacion.objects.count(), 1)

    def test_token_vacio_no_crea_registro(self):
        self.assertEqual(registrar_token(self.usuario, "   "), 0)
        self.assertFalse(DispositivoNotificacion.objects.exists())

    def test_eliminar_tokens_los_borra_todos(self):
        registrar_token(self.usuario, "token-1")
        registrar_token(self.usuario, "token-2")
        self.assertEqual(contar_dispositivos(self.usuario), 2)
        self.assertEqual(eliminar_tokens(self.usuario), 2)
        self.assertEqual(contar_dispositivos(self.usuario), 0)

    def test_un_token_ajeno_pasa_a_la_cuenta_actual(self):
        """Un token pertenece a un solo dispositivo: no debe quedar en dos cuentas."""
        otro = crear_usuario("otro@example.com")
        registrar_token(otro, "token-compartido")

        registrar_token(self.usuario, "token-compartido")

        self.assertFalse(
            DispositivoNotificacion.objects.filter(
                usuario=otro, fcm_token="token-compartido"
            ).exists()
        )
        self.assertTrue(
            DispositivoNotificacion.objects.filter(
                usuario=self.usuario, fcm_token="token-compartido"
            ).exists()
        )

    def test_token_con_caracteres_raros_no_se_guarda(self):
        self.assertEqual(registrar_token(self.usuario, "token con espacios"), 0)
        self.assertEqual(registrar_token(self.usuario, "x" * 501), 0)
        self.assertFalse(DispositivoNotificacion.objects.exists())

    @override_settings(MAX_TOKENS_PUSH_POR_USUARIO=2)
    def test_se_respeta_el_maximo_de_tokens_por_cuenta(self):
        registrar_token(self.usuario, "token-1")
        registrar_token(self.usuario, "token-2")

        total = registrar_token(self.usuario, "token-3")

        self.assertEqual(total, 2)
        tokens = set(
            DispositivoNotificacion.objects.filter(usuario=self.usuario)
            .values_list("fcm_token", flat=True)
        )
        # Se descarta el más viejo y se conserva el dispositivo nuevo.
        self.assertEqual(tokens, {"token-2", "token-3"})


class EnvioPushTests(TestCase):
    def setUp(self):
        self.usuario = crear_usuario()
        self.notificacion = Notificacion.objects.create(
            usuario=self.usuario, tipo="MENSAJE", mensaje="Hola"
        )

    def test_apagado_por_defecto_no_envia_nada(self):
        registrar_token(self.usuario, "token-1")
        with override_settings(FCM_HABILITADO=False):
            self.assertEqual(enviar_push(self.usuario, self.notificacion), 0)

    @override_settings(FCM_HABILITADO=True, FCM_CREDENCIALES=CREDENCIALES_FALSAS)
    def test_envia_a_cada_dispositivo_registrado(self):
        registrar_token(self.usuario, "token-1")
        registrar_token(self.usuario, "token-2")
        mensajeria = MensajeriaFalsa()
        modulo = types.ModuleType("firebase_admin")
        modulo.messaging = mensajeria

        with mock.patch.dict(sys.modules, {"firebase_admin": modulo}), \
                mock.patch("mensajeria.push._aplicacion", return_value=object()):
            enviados = enviar_push(self.usuario, self.notificacion)

        self.assertEqual(enviados, 2)
        self.assertEqual(len(mensajeria.enviados), 2)
        self.assertEqual(mensajeria.enviados[0]["data"]["bandeja"], "abrir")

    @override_settings(FCM_HABILITADO=True, FCM_CREDENCIALES=CREDENCIALES_FALSAS)
    def test_un_token_vencido_no_se_escribe_en_el_log(self):
        registrar_token(self.usuario, "token-secreto-123")
        mensajeria = MensajeriaFalsa()
        mensajeria.send = mock.Mock(side_effect=RuntimeError("token inválido"))
        modulo = types.ModuleType("firebase_admin")
        modulo.messaging = mensajeria

        with mock.patch.dict(sys.modules, {"firebase_admin": modulo}), \
                mock.patch("mensajeria.push._aplicacion", return_value=object()), \
                self.assertLogs("mensajeria.push", level="WARNING") as registro:
            enviados = enviar_push(self.usuario, self.notificacion)

        self.assertEqual(enviados, 0)
        texto = "\n".join(registro.output)
        self.assertNotIn("token-secreto", texto)
        self.assertIn("dispositivo", texto)

    @override_settings(FCM_HABILITADO=True, FCM_CREDENCIALES=CREDENCIALES_FALSAS)
    def test_un_fallo_de_fcm_no_rompe_la_notificacion(self):
        registrar_token(self.usuario, "token-1")
        with mock.patch("mensajeria.push._aplicacion", return_value=None):
            self.assertEqual(enviar_push(self.usuario, self.notificacion), 0)

    def test_crear_notificacion_llama_al_push_opcional(self):
        with mock.patch("mensajeria.push.enviar_push") as enviar:
            notificacion = crear_notificacion(self.usuario, "MENSAJE", "Hola")
        enviar.assert_called_once()
        self.assertEqual(enviar.call_args.args[1].id, notificacion.id)


class EndpointsPushTests(TestCase):
    def setUp(self):
        self.usuario = crear_usuario()
        self.client.force_login(self.usuario)

    def test_registrar_devuelve_json_con_el_total(self):
        respuesta = self.client.post(
            reverse("mensajeria:registrar_push"), {"token": "token-web"}
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.json(), {"ok": True, "dispositivos": 1})

    def test_registrar_sin_token_devuelve_error_400(self):
        respuesta = self.client.post(reverse("mensajeria:registrar_push"), {"token": ""})
        self.assertEqual(respuesta.status_code, 400)
        self.assertFalse(respuesta.json()["ok"])

    def test_registrar_token_invalido_devuelve_error_400(self):
        respuesta = self.client.post(
            reverse("mensajeria:registrar_push"), {"token": "no vale con espacios"}
        )
        self.assertEqual(respuesta.status_code, 400)
        self.assertFalse(DispositivoNotificacion.objects.exists())

    def test_desactivar_borra_los_tokens_y_redirige(self):
        registrar_token(self.usuario, "token-web")
        respuesta = self.client.post(reverse("mensajeria:desactivar_push"))
        self.assertRedirects(respuesta, reverse("mensajeria:notificaciones"))
        self.assertEqual(contar_dispositivos(self.usuario), 0)

    def test_los_endpoints_requieren_sesion(self):
        self.client.logout()
        respuesta = self.client.post(
            reverse("mensajeria:registrar_push"), {"token": "x"}
        )
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("usuarios:login"), respuesta.url)

    def test_la_bandeja_muestra_el_estado_del_push(self):
        respuesta = self.client.get(reverse("mensajeria:notificaciones"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("push_habilitado", respuesta.context)


CONFIGURACION_WEB = {
    "apiKey": "api-key-publica",
    "authDomain": "cambell.firebaseapp.com",
    "projectId": "cambell-demo",
    "storageBucket": "cambell.appspot.com",
    "messagingSenderId": "123456789",
    "appId": "1:123456789:web:abc",
}


class ConfiguracionWebTests(TestCase):
    def setUp(self):
        self.usuario = crear_usuario()
        self.client.force_login(self.usuario)

    @override_settings(FCM_VAPID_PUBLIC_KEY="vapid", FIREBASE_WEB_CONFIG=CONFIGURACION_WEB)
    def test_configuracion_web_completa(self):
        self.assertTrue(web_configurada())

    @override_settings(FCM_VAPID_PUBLIC_KEY="", FIREBASE_WEB_CONFIG=CONFIGURACION_WEB)
    def test_configuracion_web_sin_vapid_no_esta_completa(self):
        self.assertFalse(web_configurada())

    @override_settings(FCM_VAPID_PUBLIC_KEY="vapid", FIREBASE_WEB_CONFIG={})
    def test_configuracion_web_incompleta(self):
        self.assertFalse(web_configurada())

    @override_settings(FIREBASE_WEB_CONFIG=CONFIGURACION_WEB)
    def test_el_service_worker_se_sirve_en_la_raiz(self):
        respuesta = self.client.get("/firebase-messaging-sw.js")
        self.assertEqual(respuesta.status_code, 200)
        self.assertTrue(respuesta["Content-Type"].startswith("application/javascript"))
        self.assertEqual(respuesta["Service-Worker-Allowed"], "/")
        self.assertIn("firebase.initializeApp", respuesta.content.decode())
        self.assertIn("cambell-demo", respuesta.content.decode())

    @override_settings(
        FCM_HABILITADO=True,
        FCM_CREDENCIALES=CREDENCIALES_FALSAS,
        FCM_VAPID_PUBLIC_KEY="vapid",
        FIREBASE_WEB_CONFIG=CONFIGURACION_WEB,
    )
    def test_la_bandeja_muestra_el_boton_para_activar_push(self):
        respuesta = self.client.get(reverse("mensajeria:notificaciones"))
        self.assertContains(respuesta, "Activar notificaciones")
        self.assertContains(respuesta, "firebase-messaging-sw.js")

    @override_settings(
        FCM_HABILITADO=True,
        FCM_CREDENCIALES=CREDENCIALES_FALSAS,
        FCM_VAPID_PUBLIC_KEY="",
        FIREBASE_WEB_CONFIG=CONFIGURACION_WEB,
    )
    def test_sin_vapid_no_se_muestra_el_boton(self):
        respuesta = self.client.get(reverse("mensajeria:notificaciones"))
        self.assertNotContains(respuesta, "Activar notificaciones")
        self.assertContains(respuesta, "deshabilitadas por configuración")
