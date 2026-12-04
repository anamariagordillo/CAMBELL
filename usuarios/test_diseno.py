"""Fases 4 y 5: diseño unificado y accesibilidad básica en las plantillas."""
import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase


class DisenoUnificadoTests(SimpleTestCase):
    def contenido(self, *ruta):
        return (Path(settings.BASE_DIR) / Path(*ruta)).read_text(encoding="utf-8")

    def test_no_quedan_estilos_inline_ni_colores_fijos_en_plantillas(self):
        patron = re.compile(r'style="[^"]*"|#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)')
        for ruta in sorted((Path(settings.BASE_DIR) / "templates").rglob("*.html")):
            with self.subTest(plantilla=ruta.name):
                self.assertIsNone(patron.search(ruta.read_text(encoding="utf-8")))

    def test_las_vistas_internas_usan_la_cabecera_compartida(self):
        plantillas = [
            ("usuarios", "panel.html"),
            ("solicitudes", "disponibles.html"),
            ("solicitudes", "mis_solicitudes.html"),
            ("pagos", "ingresos_trabajador.html"),
            ("anuncios", "mis_anuncios.html"),
            ("panel_admin", "usuarios.html"),
            ("panel_admin", "estadisticas.html"),
            ("mensajeria", "notificaciones.html"),
        ]
        for ruta in plantillas:
            with self.subTest(plantilla=ruta):
                self.assertIn('class="page-cabecera"', self.contenido("templates", *ruta))

    def test_las_tablas_de_datos_tienen_envoltorio_responsive(self):
        for nombre in (
            "panel_admin/usuarios.html",
            "panel_admin/historial.html",
            "panel_admin/estadisticas.html",
            "solicitudes/historial_cliente.html",
        ):
            with self.subTest(plantilla=nombre):
                html = self.contenido("templates", *nombre.split("/"))
                self.assertIn('<div class="tabla-scroll">', html)

    def test_las_graficas_leen_los_tokens_del_tema(self):
        html = self.contenido("templates", "panel_admin", "estadisticas.html")
        self.assertIn('token("--grafica-1")', html)
        self.assertIn('token("--grafica-texto")', html)
        css = self.contenido("static", "css", "estilos.css")
        self.assertIn("--grafica-1:", css)
        self.assertIn("--grafica-texto:", css)
        self.assertIn("@media print", css)


class Fase5AccesibilidadTests(SimpleTestCase):
    def contenido(self, *ruta):
        return (Path(settings.BASE_DIR) / Path(*ruta)).read_text(encoding="utf-8")

    def test_toasts_disponibles_en_todas_las_paginas(self):
        base = self.contenido("templates", "base.html")
        self.assertIn('id="toasts"', base)
        self.assertIn('aria-live="polite"', base)
        self.assertIn("js/toasts.js", base)
        js = self.contenido("static", "js", "toasts.js")
        self.assertIn("window.cambellToast", js)
        self.assertIn("cambell:toast", js)

    def test_mensajes_de_django_reenviados_a_toasts(self):
        html = self.contenido("templates", "_mensajes.html")
        self.assertIn('class="mensajes"', html)
        self.assertIn('data-toast="', html)
        self.assertIn('aria-live="polite"', html)

    def test_esqueletos_de_graficas_retirados_tras_dibujar(self):
        html = self.contenido("templates", "panel_admin", "estadisticas.html")
        self.assertIn('data-skeleton', html)
        self.assertIn("function terminarCarga()", html)
        css = self.contenido("static", "css", "estilos.css")
        self.assertIn(".skeleton--grafica", css)
        self.assertIn("prefers-reduced-motion", css)

    def test_tablas_tienen_cabeceras_con_scope(self):
        for nombre in (
            "panel_admin/usuarios.html",
            "panel_admin/historial.html",
            "panel_admin/estadisticas.html",
            "solicitudes/historial_cliente.html",
        ):
            with self.subTest(plantilla=nombre):
                html = self.contenido("templates", *nombre.split("/"))
                self.assertNotIn("<th>", html)
                self.assertIn('<th scope="col">', html)

    def test_paginas_de_error_usan_estado_vacio_y_boton(self):
        for nombre in ("403.html", "404.html", "500.html"):
            with self.subTest(plantilla=nombre):
                html = self.contenido("templates", nombre)
                self.assertIn('class="vacio', html)
                self.assertIn('class="btn"', html)

    def test_campos_sueltos_tienen_nombre_accesible(self):
        html = self.contenido("templates", "usuarios", "registro.html")
        for texto in (
            'aria-label="Nombre completo"',
            'aria-label="Correo"',
            'aria-label="Contraseña"',
            'aria-label="Documento de identidad"',
        ):
            with self.subTest(texto=texto):
                self.assertIn(texto, html)
        filtros = self.contenido("templates", "solicitudes", "disponibles.html")
        self.assertTrue(
            'aria-label="Precio mínimo"' in filtros or 'for="fPrecioMin"' in filtros,
            "El campo de precio mínimo debe tener nombre accesible.",
        )
        self.assertTrue(
            'aria-label="Precio máximo"' in filtros or 'for="fPrecioMax"' in filtros,
            "El campo de precio máximo debe tener nombre accesible.",
        )
