"""Bloque 4: formatos de la foto de perfil y fortaleza de la contraseña."""
import io
from pathlib import Path

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from PIL import Image

from .forms import PerfilForm
from .models import Rol, Usuario


def imagen(nombre, formato, mime):
    salida = io.BytesIO()
    Image.new("RGB", (16, 16), "white").save(salida, format=formato)
    return SimpleUploadedFile(nombre, salida.getvalue(), content_type=mime)


class FormatoFotoPerfilTests(TestCase):
    def form(self, archivo):
        return PerfilForm(
            data={"nombre": "Ana Perez", "correo": "ana@example.com"},
            files={"foto_perfil": archivo},
            instance=Usuario(nombre="Ana Perez", correo="ana@example.com", rol=Rol.CLIENTE),
        )

    def test_acepta_jpg_png_y_webp(self):
        for nombre, formato, mime in (
            ("foto.jpg", "JPEG", "image/jpeg"),
            ("foto.png", "PNG", "image/png"),
            ("foto.webp", "WEBP", "image/webp"),
        ):
            with self.subTest(formato=formato):
                self.assertNotIn("foto_perfil", self.form(imagen(nombre, formato, mime)).errors)

    def test_rechaza_gif_pdf_y_heic_con_mensaje_claro(self):
        archivos = [
            imagen("foto.gif", "GIF", "image/gif"),
            SimpleUploadedFile(
                "foto.pdf", b"%PDF-1.4\ncontenido", content_type="application/pdf"
            ),
            SimpleUploadedFile(
                "foto.heic", b"\x00\x00\x00\x18ftypheic\x00\x00\x00\x00heicmif1",
                content_type="image/heic",
            ),
        ]
        for archivo in archivos:
            with self.subTest(nombre=archivo.name):
                errores = self.form(archivo).errors.get("foto_perfil", [])
                self.assertTrue(errores)
                # El mensaje de Django enumera las extensiones permitidas y el
                # validador propio dice "JPG, PNG o WebP": ambos son claros.
                self.assertTrue(
                    any(
                        all(ext in str(error).lower() for ext in ("jpg", "png", "webp"))
                        for error in errores
                    ),
                    msg=str(errores),
                )


class InterfazFotoTests(TestCase):
    def test_las_plantillas_piden_solo_jpg_png_webp_y_muestran_vista_previa(self):
        aceptados = 'accept="image/jpeg,image/png,image/webp"'
        respuesta = self.client.get(reverse("usuarios:registro"))
        self.assertContains(respuesta, aceptados)
        self.assertContains(respuesta, "data-foto-perfil")
        self.assertContains(respuesta, "JPG, PNG o WebP · máximo 5 MB")

        usuario = Usuario.objects.create_user(
            "foto@example.com", "Cliente1234!", nombre="Ana", rol=Rol.CLIENTE
        )
        self.client.force_login(usuario)
        respuesta = self.client.get(reverse("usuarios:editar_perfil"))
        self.assertContains(respuesta, aceptados)
        self.assertContains(respuesta, 'id="previewFotoPerfil"')
        self.assertContains(respuesta, "JPG, PNG o WebP · máximo 5 MB")

    def test_el_javascript_recorta_en_canvas_y_valida_tipos_y_tamano(self):
        js = (Path(settings.STATICFILES_DIRS[0]) / "js" / "foto_perfil.js").read_text()
        self.assertIn("TIPOS_PERMITIDOS = ['image/jpeg', 'image/png', 'image/webp']", js)
        self.assertIn("MAX_BYTES = 5 * 1024 * 1024", js)
        self.assertIn("canvas.toBlob", js)
        self.assertIn("new DataTransfer()", js)
        self.assertIn("aria-invalid", js)


class FortalezaTests(TestCase):
    def test_los_cuatro_niveles_y_los_requisitos_pendientes_estan_en_el_js(self):
        js = (Path(settings.STATICFILES_DIRS[0]) / "js" / "validacion.js").read_text()
        for etiqueta in ("Mala", "Débil", "Segura", "Excelente"):
            with self.subTest(etiqueta=etiqueta):
                self.assertIn("'" + etiqueta + "'", js)
        for pendiente in (
            "entre 10 y 64 caracteres", "una mayúscula y una minúscula", "un número",
            "un símbolo y ningún espacio",
        ):
            with self.subTest(pendiente=pendiente):
                self.assertIn("'" + pendiente + "'", js)
        self.assertIn("'. Falta: '", js)
        self.assertIn("window.cambellFortaleza", js)

    def test_registro_y_cambio_de_clave_muestran_la_fortaleza_en_vivo(self):
        respuesta = self.client.get(reverse("usuarios:registro"))
        self.assertContains(respuesta, 'data-fortaleza="fortalezaPassword"')
        self.assertContains(respuesta, 'id="fortalezaPassword-texto"')
        self.assertContains(respuesta, "Mínimo 10 caracteres")

        usuario = Usuario.objects.create_user(
            "fortaleza@example.com", "Cliente1234!", nombre="Ana", rol=Rol.CLIENTE
        )
        self.client.force_login(usuario)
        respuesta = self.client.get(reverse("usuarios:cambiar_password"))
        self.assertContains(respuesta, 'data-fortaleza="fortalezaCambio"')
