"""Pruebas de la Fase 1C: reintento y actualización de documentos."""
import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Archivo, EstadoVerificacion, Rol, Usuario, Verificacion

PASSWORD = "Clave1234"
MEDIA_TEMPORAL = tempfile.mkdtemp()


# PNG real de 1x1: la validación revisa el contenido, no solo la extensión.
PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010802000000907753de"
    "0000000c49444154789c63f8ffff3f0005fe02fe0def46b80000000049454e44ae426082"
)


def imagen(nombre="foto.png"):
    return SimpleUploadedFile(nombre, PNG, content_type="image/png")


def crear_usuario(correo, rol, **extra):
    return Usuario.objects.create_user(
        correo, PASSWORD, nombre=correo.split("@")[0], rol=rol,
        estado_verificacion=EstadoVerificacion.APROBADO, **extra,
    )


@override_settings(MEDIA_ROOT=MEDIA_TEMPORAL)
class VerificacionTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_TEMPORAL, ignore_errors=True)

    def setUp(self):
        self.trabajador = crear_usuario(
            "trabajador@example.com",
            Rol.TRABAJADOR,
            telefono="3005550001",
            numero_documento="1020304050",
        )
        self.trabajador.estado_verificacion = EstadoVerificacion.RECHAZADO
        self.trabajador.save(update_fields=["estado_verificacion"])
        self.cliente = crear_usuario(
            "cliente@example.com", Rol.CLIENTE, telefono="3005550002"
        )

    def test_get_muestra_el_formulario_de_reintento(self):
        self.client.force_login(self.trabajador)
        r = self.client.get(reverse("verificacion:reintentar"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Reintentar verificación")

    # Esta prueba describe el camino manual: aunque el equipo tenga credenciales
    # reales de Face++ en el .env, aquí se fuerza la estrategia manual.
    @override_settings(FACEPP_API_KEY="", FACEPP_API_SECRET="", ANTECEDENTES_API_URL="")
    def test_reintento_guarda_archivos_y_deja_pendiente(self):
        self.client.force_login(self.trabajador)
        r = self.client.post(
            reverse("verificacion:reintentar"),
            {"documento": imagen("documento.png"), "selfie": imagen("selfie.png")},
        )
        self.assertRedirects(r, reverse("solicitudes:disponibles"))

        self.trabajador.refresh_from_db()
        self.assertEqual(
            self.trabajador.estado_verificacion, EstadoVerificacion.PENDIENTE
        )
        self.assertTrue(self.trabajador.documento.name.startswith("documentos/"))
        self.assertTrue(self.trabajador.selfie.name.startswith("selfies/"))

        verificacion = Verificacion.objects.get(trabajador=self.trabajador)
        self.assertEqual(verificacion.estado, Verificacion.Estado.PENDIENTE)
        self.assertEqual(verificacion.origen, Verificacion.Origen.MANUAL)
        self.assertIsNotNone(verificacion.documento)
        self.assertIsNotNone(verificacion.selfie)

        self.assertEqual(
            Archivo.objects.filter(propietario=self.trabajador).count(), 2
        )

    def test_reintento_sin_numero_de_documento_vuelve_a_pedirlo(self):
        self.trabajador.numero_documento = None
        self.trabajador.save(update_fields=["numero_documento"])
        self.client.force_login(self.trabajador)

        r = self.client.post(
            reverse("verificacion:reintentar"),
            {"documento": imagen("documento.png"), "selfie": imagen("selfie.png")},
        )

        self.assertRedirects(r, reverse("verificacion:reintentar"))
        self.trabajador.refresh_from_db()
        self.assertIsNone(self.trabajador.numero_documento)
        self.assertFalse(Verificacion.objects.exists())

    @override_settings(FACEPP_API_KEY="", FACEPP_API_SECRET="", ANTECEDENTES_API_URL="")
    def test_reintento_guarda_numero_de_documento_cuando_faltaba(self):
        self.trabajador.numero_documento = None
        self.trabajador.save(update_fields=["numero_documento"])
        self.client.force_login(self.trabajador)

        r = self.client.post(
            reverse("verificacion:reintentar"),
            {
                "tipo_documento": "CC",
                "numero_documento": "1098765432",
                "documento": imagen("documento.png"),
                "selfie": imagen("selfie.png"),
            },
        )

        self.assertRedirects(r, reverse("solicitudes:disponibles"))
        self.trabajador.refresh_from_db()
        self.assertEqual(self.trabajador.numero_documento, "1098765432")
        self.assertEqual(self.trabajador.tipo_documento, "CC")

    def test_reintento_sin_archivos_no_cambia_el_estado(self):
        self.client.force_login(self.trabajador)
        self.client.post(reverse("verificacion:reintentar"), {})
        self.trabajador.refresh_from_db()
        self.assertEqual(
            self.trabajador.estado_verificacion, EstadoVerificacion.RECHAZADO
        )
        self.assertFalse(Verificacion.objects.exists())

    def test_actualizar_documento_deja_pendiente(self):
        self.trabajador.estado_verificacion = EstadoVerificacion.APROBADO
        self.trabajador.save(update_fields=["estado_verificacion"])

        self.client.force_login(self.trabajador)
        r = self.client.post(
            reverse("verificacion:actualizar_documento"),
            {"documento": imagen("renovado.png")},
        )
        self.assertRedirects(r, reverse("solicitudes:mis_trabajos"))

        self.trabajador.refresh_from_db()
        self.assertEqual(
            self.trabajador.estado_verificacion, EstadoVerificacion.PENDIENTE
        )
        self.assertEqual(
            Verificacion.objects.filter(trabajador=self.trabajador).count(), 1
        )
        self.assertEqual(
            Archivo.objects.filter(
                propietario=self.trabajador, tipo=Archivo.Tipo.DOCUMENTO
            ).count(),
            1,
        )

    def test_actualizar_documento_sin_archivo_no_hace_nada(self):
        self.trabajador.estado_verificacion = EstadoVerificacion.APROBADO
        self.trabajador.save(update_fields=["estado_verificacion"])

        self.client.force_login(self.trabajador)
        self.client.post(reverse("verificacion:actualizar_documento"), {})
        self.trabajador.refresh_from_db()
        self.assertEqual(
            self.trabajador.estado_verificacion, EstadoVerificacion.APROBADO
        )
        self.assertFalse(Verificacion.objects.exists())

    def test_solo_un_trabajador_puede_reintentar(self):
        self.client.force_login(self.cliente)
        self.assertEqual(
            self.client.get(reverse("verificacion:reintentar")).status_code, 403
        )
