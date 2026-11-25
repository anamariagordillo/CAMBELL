"""Errores visibles y confirmación de contraseña en el registro (bloque 1)."""
from pathlib import Path

from django.conf import settings
from django.test import TestCase
from django.urls import reverse

PASSWORD = "Admin1234!"


class RegistroErroresVisiblesTests(TestCase):
    def datos(self, **extra):
        datos = {
            "nombre": "Ana Perez", "correo": "ana@example.com", "rol": "CLIENTE",
            "password": PASSWORD, "confirm_password": PASSWORD,
            "acepta_terminos": "true", "acepta_datos": "true",
            "telefono": "3001234567", "localidad": "Chapinero",
        }
        datos.update(extra)
        return datos

    def test_confirmacion_vacia_pide_confirmarla_no_dice_que_no_coincide(self):
        respuesta = self.client.post(
            reverse("usuarios:registro"), self.datos(confirm_password="")
        )
        errores = " ".join(respuesta.context["form"].errors["confirm_password"])
        self.assertIn("Debes confirmar la contraseña", errores)
        self.assertNotIn("no coinciden", errores)

    def test_confirmacion_distinta_si_dice_que_no_coincide(self):
        respuesta = self.client.post(
            reverse("usuarios:registro"), self.datos(confirm_password="Otra12345!")
        )
        errores = " ".join(respuesta.context["form"].errors["confirm_password"])
        self.assertIn("no coinciden", errores)

    def test_el_formulario_tiene_aviso_visible_y_envio_con_errores_de_red(self):
        respuesta = self.client.get(reverse("usuarios:registro"))
        self.assertContains(respuesta, 'id="formRegistro"')
        self.assertContains(respuesta, 'data-ajax novalidate')
        self.assertContains(respuesta, 'id="errorPaso"')
        self.assertContains(respuesta, "No pudimos conectar con Cambell")
        self.assertContains(respuesta, "Enviando…")
        self.assertContains(respuesta, "No pudimos continuar")

    def test_la_validacion_no_marca_no_coincide_si_una_clave_esta_vacia(self):
        base = Path(settings.STATICFILES_DIRS[0])
        javascript = (base / "js" / "validacion.js").read_text()
        self.assertIn("otro && valor && otro.value && valor !== otro.value", javascript)
        self.assertIn("data-ajax", javascript)
        self.assertIn("cambell:enviar", javascript)
        self.assertIn("['Mala', 'Débil', 'Segura', 'Excelente']", javascript)
