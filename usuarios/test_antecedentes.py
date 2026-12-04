"""Pruebas de la consulta de antecedentes (AntecedentesService.java)."""
import json
import shutil
import tempfile
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .antecedentes import consultar_api, consultar_y_registrar
from .models import Rol, Usuario

PASSWORD = "Clave1234"
MEDIA_TEMPORAL = tempfile.mkdtemp()


def crear_trabajador(correo="trabajador@example.com", documento="1010101010"):
    return Usuario.objects.create_user(
        correo, PASSWORD,
        nombre="Trabajador de Prueba",
        rol=Rol.TRABAJADOR,
        numero_documento=documento,
    )


# PNG real de 1x1: la validación revisa el contenido, no solo la extensión.
PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010802000000907753de"
    "0000000c49444154789c63f8ffff3f0005fe02fe0def46b80000000049454e44ae426082"
)


def imagen(nombre="foto.png"):
    return SimpleUploadedFile(nombre, PNG, content_type="image/png")


class ConsultaAntecedentesTests(TestCase):
    @override_settings(ANTECEDENTES_API_URL="file:///etc/passwd")
    def test_rechaza_esquemas_que_no_sean_http(self):
        with mock.patch("urllib.request.urlopen") as abrir:
            with self.assertRaises(ValueError):
                consultar_api("1234567890", "Prueba Cambell")
        abrir.assert_not_called()

    def test_sin_url_no_llama_a_internet(self):
        trabajador = crear_trabajador()
        with override_settings(ANTECEDENTES_API_URL=""):
            resultado = consultar_y_registrar(trabajador)

        datos = json.loads(resultado)
        self.assertEqual(datos["estado"], "PENDIENTE")
        self.assertIn("no configurada", datos["detalle"])
        trabajador.refresh_from_db()
        self.assertEqual(trabajador.antecedentes, resultado)
        self.assertIsNotNone(trabajador.fecha_consulta_antecedentes)

    @override_settings(
        ANTECEDENTES_API_URL="https://antecedentes.example.com/consulta",
        ANTECEDENTES_TIEMPO_LIMITE_MS=3000,
    )
    @mock.patch("usuarios.antecedentes.urllib.request.urlopen")
    def test_guarda_la_respuesta_del_servicio(self, urlopen):
        respuesta = mock.MagicMock()
        respuesta.read.return_value = b'{"estado":"LIMPIO","detalle":"sin anotaciones"}'
        urlopen.return_value.__enter__.return_value = respuesta

        trabajador = crear_trabajador()
        resultado = consultar_y_registrar(trabajador)

        self.assertIn("LIMPIO", resultado)
        trabajador.refresh_from_db()
        self.assertIn("LIMPIO", trabajador.antecedentes)
        self.assertIsNotNone(trabajador.fecha_consulta_antecedentes)

    @override_settings(ANTECEDENTES_API_URL="https://antecedentes.example.com/consulta")
    @mock.patch(
        "usuarios.antecedentes.urllib.request.urlopen",
        side_effect=OSError("sin conexión"),
    )
    def test_si_el_servicio_falla_queda_pendiente(self, _urlopen):
        trabajador = crear_trabajador()
        resultado = consultar_y_registrar(trabajador)

        datos = json.loads(resultado)
        self.assertEqual(datos["estado"], "PENDIENTE")
        self.assertIn("sin conexión", datos["error"])

    def test_recorta_respuestas_demasiado_largas(self):
        trabajador = crear_trabajador()
        with mock.patch(
            "usuarios.antecedentes.consultar_api",
            return_value="x" * 5000,
        ), override_settings(ANTECEDENTES_API_URL="https://x"):
            consultar_y_registrar(trabajador)

        trabajador.refresh_from_db()
        self.assertEqual(len(trabajador.antecedentes), 2000)

    @override_settings(ANTECEDENTES_API_URL="")
    def test_consultar_api_sin_url_falla(self):
        with self.assertRaises(RuntimeError):
            consultar_api("123", "Nombre")


@override_settings(MEDIA_ROOT=MEDIA_TEMPORAL)
class ReintentoConAntecedentesTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_TEMPORAL, ignore_errors=True)

    @mock.patch("usuarios.views_verificacion.consultar_y_registrar")
    def test_el_reintento_consulta_antecedentes(self, consultar):
        trabajador = crear_trabajador()
        trabajador.set_password(PASSWORD)
        trabajador.save()
        self.client.force_login(trabajador)

        respuesta = self.client.post(reverse("verificacion:reintentar"), {
            "documento": imagen("documento.png"),
            "selfie": imagen("selfie.png"),
        })

        self.assertEqual(respuesta.status_code, 302)
        consultar.assert_called_once()
        self.assertEqual(consultar.call_args.args[0].id, trabajador.id)
