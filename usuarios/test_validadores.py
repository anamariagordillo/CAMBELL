"""Pruebas de la validación real de archivos subidos.

No basta con cambiarle el nombre a un archivo: aquí se comprueba que la
aplicación mire el contenido (firma y tipo real) y no solo la extensión.
"""
import io

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from PIL import Image

from .validadores import validar_archivo, validar_foto_perfil

PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010802000000907753de"
    "0000000c49444154789c63f8ffff3f0005fe02fe0def46b80000000049454e44ae426082"
)


def archivo(nombre, contenido, tipo="image/png"):
    return SimpleUploadedFile(nombre, contenido, content_type=tipo)


class ValidarArchivoTests(SimpleTestCase):
    def test_png_real_se_acepta(self):
        validar_archivo(archivo("foto.png", PNG))

    def test_pdf_con_firma_real_se_acepta(self):
        validar_archivo(archivo("documento.pdf", b"%PDF-1.4\ncontenido", "application/pdf"))

    def test_contenido_html_renombrado_como_png_se_rechaza(self):
        with self.assertRaisesMessage(ValidationError, "no es una imagen o un PDF válido"):
            validar_archivo(
                archivo("foto.png", b"<html><script>alert(1)</script></html>")
            )

    def test_contenido_no_coincide_con_la_extension(self):
        salida = io.BytesIO()
        Image.new("RGB", (2, 2), "white").save(salida, format="JPEG")

        with self.assertRaisesMessage(ValidationError, "no coincide con su extensión"):
            validar_archivo(archivo("foto.png", salida.getvalue()))

    def test_extension_no_permitida(self):
        with self.assertRaises(ValidationError):
            validar_archivo(archivo("virus.exe", b"MZ", "application/octet-stream"))

    def test_mime_declarado_invalido(self):
        with self.assertRaises(ValidationError):
            validar_archivo(archivo("foto.png", PNG, "text/html"))

    def test_tamano_maximo(self):
        grande = PNG + b"0" * (5 * 1024 * 1024)

        with self.assertRaisesMessage(ValidationError, "5 MB"):
            validar_archivo(archivo("foto.png", grande))

    def test_imagen_con_dimensiones_desproporcionadas(self):
        salida = io.BytesIO()
        Image.new("L", (13_000, 1)).save(salida, format="PNG")

        with self.assertRaisesMessage(ValidationError, "demasiado grande"):
            validar_archivo(archivo("ancha.png", salida.getvalue()))

    def test_archivo_inexistente(self):
        with self.assertRaises(ValidationError):
            validar_archivo(None)


class ValidarFotoPerfilTests(SimpleTestCase):
    def imagen(self, nombre, formato, mime):
        salida = io.BytesIO()
        Image.new("RGB", (8, 8), "white").save(salida, format=formato)
        return archivo(nombre, salida.getvalue(), mime)

    def test_acepta_jpg_png_y_webp(self):
        for nombre, formato, mime in (
            ("foto.jpg", "JPEG", "image/jpeg"),
            ("foto.png", "PNG", "image/png"),
            ("foto.webp", "WEBP", "image/webp"),
        ):
            with self.subTest(formato=formato):
                validar_foto_perfil(self.imagen(nombre, formato, mime))

    def test_rechaza_gif_pdf_y_heic(self):
        gif = self.imagen("foto.gif", "GIF", "image/gif")
        pdf = archivo("foto.pdf", b"%PDF-1.4\ncontenido", "application/pdf")
        heic = archivo(
            "foto.heic", b"\x00\x00\x00\x18ftypheic\x00\x00\x00\x00heicmif1", "image/heic"
        )
        for arch in (gif, pdf, heic):
            with self.subTest(nombre=arch.name):
                with self.assertRaises(ValidationError):
                    validar_foto_perfil(arch)

    def test_rechaza_mas_de_cinco_mb(self):
        grande = self.imagen("foto.jpg", "JPEG", "image/jpeg")
        grande.size = 6 * 1024 * 1024
        with self.assertRaisesMessage(ValidationError, "5 MB"):
            validar_foto_perfil(grande)

    def test_la_validacion_de_documentos_sigue_aceptando_pdf(self):
        validar_archivo(archivo("documento.pdf", b"%PDF-1.4\ncontenido", "application/pdf"))
