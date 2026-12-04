"""Pruebas de las páginas de error propias (403, 404 y 500)."""
from django.template.loader import render_to_string
from django.test import TestCase
from django.urls import reverse

from .models import Rol, Usuario


class PlantillasDeErrorTests(TestCase):
    def test_404_usa_la_plantilla_propia(self):
        respuesta = self.client.get("/esta-ruta-no-existe/")

        self.assertEqual(respuesta.status_code, 404)
        self.assertTemplateUsed(respuesta, "404.html")
        self.assertContains(respuesta, "Página no encontrada", status_code=404)

    def test_403_usa_la_plantilla_propia(self):
        cliente = Usuario.objects.create_user(
            "cli@example.com", "Clave1234", nombre="Cliente", rol=Rol.CLIENTE
        )
        self.client.force_login(cliente)

        respuesta = self.client.get(reverse("panel_admin:verificaciones"))

        self.assertEqual(respuesta.status_code, 403)
        self.assertTemplateUsed(respuesta, "403.html")
        self.assertContains(respuesta, "Acceso denegado", status_code=403)

    def test_500_se_puede_renderizar(self):
        html = render_to_string("500.html")

        self.assertIn("Algo salió mal", html)
        self.assertIn("Volver al inicio", html)
