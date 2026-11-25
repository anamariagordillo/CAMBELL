"""Solicitud guiada: descripción, zona y precio (bloque 3)."""
from pathlib import Path

from django.conf import settings
from django.test import TestCase
from django.urls import reverse

from config.validadores import DESCRIPCION_MINIMA
from usuarios.models import Rol, Usuario

from .models import CategoriaServicio, PrecioCategoria


class SolicitudMejorasTests(TestCase):
    def setUp(self):
        self.cliente = Usuario.objects.create_user(
            correo="cliente-solicitud@example.com",
            password="Cliente1234!",
            nombre="Cliente Solicitud",
            rol=Rol.CLIENTE,
        )
        self.client.force_login(self.cliente)

    def test_el_formulario_muestra_contador_ejemplos_y_ubicacion(self):
        respuesta = self.client.get(reverse("solicitudes:nueva"))
        self.assertContains(respuesta, 'id="contadorDescripcion"')
        self.assertContains(respuesta, 'data-ejemplo="0"')
        self.assertContains(respuesta, 'id="btnMiUbicacion"')
        self.assertContains(respuesta, 'id="sugerenciasDireccion"')
        self.assertContains(respuesta, f"0 / {DESCRIPCION_MINIMA} caracteres mínimos")
        self.assertContains(respuesta, "Usar mi ubicación actual")

    def test_el_javascript_actualiza_el_punto_en_tiempo_real_y_valida_la_zona(self):
        html = (Path(settings.BASE_DIR) / "templates" / "solicitudes" / "nueva.html").read_text()
        self.assertIn("marcador.on('drag'", html)
        self.assertIn("marcador.on('dragend'", html)
        self.assertIn("getCurrentPosition", html)
        self.assertIn("validarPuntoEnZona()", html)
        self.assertIn("barrio + ', ' + localidad", html)
        self.assertIn("referencia.dataset.lat", html)
        self.assertIn("RADIO_ZONA_KM = 10", html)

    def test_los_ejemplos_cumplen_el_minimo_de_descripcion(self):
        html = (Path(settings.BASE_DIR) / "templates" / "solicitudes" / "nueva.html").read_text()
        self.assertIn("nadie envía un texto demasiado corto", html)
        self.assertIn("Necesito revisar una fuga de agua", html)
        self.assertIn("Quiero instalar dos tomacorrientes", html)
        self.assertGreaterEqual(
            len("Necesito revisar una fuga de agua en la cocina y cambiar la tubería principal antes de que siga filtrando."),
            DESCRIPCION_MINIMA,
        )
        self.assertGreaterEqual(
            len("Quiero instalar dos tomacorrientes nuevos en la sala y revisar que la instalación eléctrica esté segura."),
            DESCRIPCION_MINIMA,
        )

    def test_el_precio_minimo_por_categoria_se_edita_en_la_base(self):
        configuracion = PrecioCategoria.objects.get(categoria=CategoriaServicio.PLOMERIA)
        configuracion.precio_minimo = 78000
        configuracion.sugerido_desde = 80000
        configuracion.sugerido_hasta = 150000
        configuracion.save()
        respuesta = self.client.get(reverse("solicitudes:nueva"))
        self.assertContains(respuesta, "78000")
        self.assertContains(respuesta, "80000")
