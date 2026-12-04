"""Pruebas del cifrado AES-GCM de documentos y selfies."""
import base64
import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from .cifrado import cifrar, descifrar
from .models import Archivo, Rol, Usuario
from .verificacion_facial import registrar_archivo

PASSWORD = "Clave1234"
MEDIA_TEMPORAL = tempfile.mkdtemp()
CONTENIDO = b"\x89PNG\r\n\x1a\n" + b"contenido-secreto" * 20


def crear_usuario(correo, rol=Rol.CLIENTE):
    return Usuario.objects.create_user(
        correo, PASSWORD, nombre=correo.split("@")[0], rol=rol
    )


def crear_trabajador_con_documento(correo="trabajador@example.com"):
    trabajador = Usuario.objects.create_user(
        correo, PASSWORD,
        nombre="Trabajador",
        rol=Rol.TRABAJADOR,
        numero_documento="1020304050",
    )
    trabajador.documento = SimpleUploadedFile(
        "documento.png", CONTENIDO, content_type="image/png"
    )
    trabajador.save(update_fields=["documento"])
    return trabajador


@override_settings(MEDIA_ROOT=MEDIA_TEMPORAL, CLAVE_CIFRADO="clave-de-prueba")
class CifradoTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_TEMPORAL, ignore_errors=True)

    def test_cifrar_y_descifrar_conserva_los_bytes(self):
        cifrado = cifrar(CONTENIDO)
        self.assertIsInstance(cifrado, str)
        self.assertNotIn("contenido-secreto", cifrado)
        self.assertEqual(descifrar(cifrado), CONTENIDO)

    def test_dos_cifrados_del_mismo_contenido_son_distintos(self):
        # El IV es aleatorio: nunca se repite el mismo texto cifrado.
        self.assertNotEqual(cifrar(CONTENIDO), cifrar(CONTENIDO))

    def test_detecta_un_archivo_alterado(self):
        completo = bytearray(base64.b64decode(cifrar(CONTENIDO)))
        completo[-1] ^= 1
        alterado = base64.b64encode(bytes(completo)).decode("ascii")
        with self.assertRaises(Exception):
            descifrar(alterado)

    def test_con_otra_clave_no_se_puede_descifrar(self):
        cifrado = cifrar(CONTENIDO)
        with override_settings(CLAVE_CIFRADO="otra-clave"):
            with self.assertRaises(Exception):
                descifrar(cifrado)

    def test_registrar_archivo_guarda_una_copia_cifrada(self):
        trabajador = crear_trabajador_con_documento()
        archivo = registrar_archivo(
            trabajador, Archivo.Tipo.DOCUMENTO, trabajador.documento.name
        )

        self.assertTrue(archivo.cifrado)
        self.assertTrue(archivo.archivo.name.endswith(".enc"))
        # El nombre puede llevar el sufijo aleatorio que agrega Django al repetir
        # el mismo archivo en las pruebas.
        self.assertTrue(archivo.nombre_original.endswith(".png"))
        self.assertEqual(archivo.contenido_descifrado(), CONTENIDO)

        # El original del perfil sigue intacto (lo necesita la verificación facial).
        with trabajador.documento.open("rb") as original:
            self.assertEqual(original.read(), CONTENIDO)

    def test_archivo_sin_cifrar_devuelve_el_contenido_tal_cual(self):
        trabajador = crear_trabajador_con_documento()
        archivo = Archivo.objects.create(
            propietario=trabajador,
            tipo=Archivo.Tipo.DOCUMENTO,
            archivo=trabajador.documento.name,
            cifrado=False,
        )
        self.assertEqual(archivo.contenido_descifrado(), CONTENIDO)

    def test_comando_cifra_los_registros_antiguos(self):
        trabajador = crear_trabajador_con_documento()
        archivo = Archivo.objects.create(
            propietario=trabajador,
            tipo=Archivo.Tipo.DOCUMENTO,
            archivo=trabajador.documento.name,
            cifrado=False,
        )
        call_command("cifrar_archivos", verbosity=0)

        archivo.refresh_from_db()
        self.assertTrue(archivo.cifrado)
        self.assertEqual(archivo.contenido_descifrado(), CONTENIDO)


@override_settings(MEDIA_ROOT=MEDIA_TEMPORAL, CLAVE_CIFRADO="clave-de-prueba")
class DescargaArchivoTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_TEMPORAL, ignore_errors=True)

    def setUp(self):
        self.trabajador = crear_trabajador_con_documento()
        self.archivo = registrar_archivo(
            self.trabajador, Archivo.Tipo.DOCUMENTO, self.trabajador.documento.name
        )

    def test_el_dueno_puede_descargar_su_archivo_descifrado(self):
        self.client.force_login(self.trabajador)
        respuesta = self.client.get(reverse("usuarios:archivo", args=[self.archivo.id]))
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.content, CONTENIDO)
        self.assertEqual(respuesta["Cache-Control"], "private, no-store")

    def test_la_descarga_es_un_adjunto(self):
        """Un archivo subido no debe abrirse dentro del sitio (evita XSS con SVG/HTML)."""
        self.client.force_login(self.trabajador)
        respuesta = self.client.get(reverse("usuarios:archivo", args=[self.archivo.id]))
        self.assertTrue(respuesta["Content-Disposition"].startswith("attachment;"))

    def test_un_nombre_con_comillas_o_saltos_no_rompe_la_cabecera(self):
        self.archivo.nombre_original = 'mal"nombre\r\nX-Inyectado: si.png'
        self.archivo.save(update_fields=["nombre_original"])

        self.client.force_login(self.trabajador)
        respuesta = self.client.get(reverse("usuarios:archivo", args=[self.archivo.id]))

        self.assertEqual(respuesta.status_code, 200)
        cabecera = respuesta["Content-Disposition"]
        self.assertNotIn("\n", cabecera)
        self.assertNotIn("\r", cabecera)
        self.assertNotIn('"', cabecera)
        # El texto raro queda codificado, no como parte literal de la cabecera.
        self.assertNotIn("X-Inyectado:", cabecera)

    def test_otro_usuario_no_puede_verlo(self):
        otro = crear_usuario("otro@example.com", Rol.CLIENTE)
        self.client.force_login(otro)
        respuesta = self.client.get(reverse("usuarios:archivo", args=[self.archivo.id]))
        self.assertEqual(respuesta.status_code, 403)

    def test_el_administrador_puede_verlo(self):
        admin = crear_usuario("admin@example.com", Rol.ADMINISTRADOR)
        self.client.force_login(admin)
        respuesta = self.client.get(reverse("usuarios:archivo", args=[self.archivo.id]))
        self.assertEqual(respuesta.status_code, 200)

    def test_sin_sesion_redirige_al_login(self):
        respuesta = self.client.get(reverse("usuarios:archivo", args=[self.archivo.id]))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("usuarios:login"), respuesta.url)

    def test_un_archivo_danado_devuelve_404(self):
        # Se altera la copia cifrada: el dueño debe ver "no disponible", no un error 500.
        with open(self.archivo.archivo.path, "w", encoding="ascii") as manejador:
            manejador.write("contenido-invalido")

        self.client.force_login(self.trabajador)
        respuesta = self.client.get(reverse("usuarios:archivo", args=[self.archivo.id]))
        self.assertEqual(respuesta.status_code, 404)
