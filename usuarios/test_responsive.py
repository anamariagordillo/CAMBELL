"""Interfaz adaptable desde 320 px y estados visibles (bloque 2)."""
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase


class ResponsiveTests(SimpleTestCase):
    def contenido(self, *ruta):
        return (Path(settings.BASE_DIR) / Path(*ruta)).read_text(encoding="utf-8")

    def test_los_formularios_guiados_muestran_progreso_y_estado_de_carga(self):
        registro = self.contenido("templates", "usuarios", "registro.html")
        solicitud = self.contenido("templates", "solicitudes", "nueva.html")
        for html in (registro, solicitud):
            self.assertIn('id="barraProgreso"', html)
            self.assertIn('id="etiquetaPaso"', html)
            self.assertIn("actualizarProgreso(", html)
        self.assertIn("data-ajax novalidate", solicitud)
        self.assertIn("Enviando solicitud…", solicitud)
        self.assertIn("data-ajax novalidate", registro)

    def test_el_chat_tiene_estado_vacio_y_de_carga(self):
        chat = self.contenido("templates", "mensajeria", "chat.html")
        self.assertIn("Aún no hay mensajes", chat)
        self.assertIn('id="formMensaje"', chat)
        self.assertIn('id="btnEnviarMensaje"', chat)
        self.assertIn("Enviando…", chat)

    def test_el_css_cubre_pantallas_de_320px_y_objetivos_tactiles(self):
        css = self.contenido("static", "css", "estilos.css")
        self.assertIn("-webkit-text-size-adjust: 100%", css)
        self.assertIn("max-width: 100%", css)
        self.assertIn("min-height: 44px", css)
        self.assertIn("font-size: 16px", css)
        self.assertIn("@media (max-width: 360px)", css)
        self.assertIn("overflow-x: hidden", css)
        self.assertIn("@media (min-width: 1400px)", css)
