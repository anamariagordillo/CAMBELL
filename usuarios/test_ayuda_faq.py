"""Bloque 5: asistente flotante accesible con FAQ y soporte."""
from pathlib import Path

from django.conf import settings
from django.test import TestCase
from django.urls import reverse


class AyudaFAQTests(TestCase):
    def test_el_asistente_aparece_en_paginas_publicas_y_privadas(self):
        for url in (reverse("usuarios:inicio"), reverse("usuarios:registro")):
            with self.subTest(url=url):
                respuesta = self.client.get(url)
                self.assertContains(respuesta, 'id="btnAyuda"')
                self.assertContains(respuesta, 'id="panelAyuda"')
                self.assertContains(respuesta, "Hablar con soporte")

    def test_la_faq_cubre_los_temas_pedidos_y_la_recuperacion(self):
        respuesta = self.client.get(reverse("usuarios:inicio"))
        for pregunta in (
            "¿Cómo solicito un servicio?",
            "¿Cómo verifico mi identidad?",
            "¿Cómo funcionan los pagos?",
            "¿Olvidé mi contraseña?",
            "¿Qué hago si algo falla?",
        ):
            with self.subTest(pregunta=pregunta):
                self.assertContains(respuesta, pregunta)
        self.assertContains(respuesta, reverse("usuarios:recuperar_password"))
        self.assertContains(respuesta, "Recuperar contraseña")
        self.assertContains(respuesta, "ubicación aproximada del barrio")

    def test_el_panel_se_abre_cierra_y_es_accesible_con_teclado(self):
        respuesta = self.client.get(reverse("usuarios:inicio"))
        self.assertContains(respuesta, 'aria-expanded="false"')
        self.assertContains(respuesta, 'aria-controls="panelAyuda"')
        self.assertContains(respuesta, "Abrir ayuda de Cambell")
        js = (Path(settings.STATICFILES_DIRS[0]) / "js" / "ayuda.js").read_text()
        self.assertIn("Escape", js)
        self.assertIn("aria-expanded", js)
