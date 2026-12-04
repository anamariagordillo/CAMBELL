"""Pruebas de los requisitos nuevos HU-U06 a HU-U10."""
import shutil
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from solicitudes import servicios as servicios_solicitud
from solicitudes.models import CategoriaServicio

from .models import EstadoVerificacion, Rol, Usuario

PASSWORD = "Admin1234!"
PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010802000000907753de"
    "0000000c49444154789c63f8ffff3f0005fe02fe0def46b80000000049454e44ae426082"
)
MEDIA_TEMPORAL = tempfile.mkdtemp(prefix="cambell-u10-")


def foto(nombre="perfil.png"):
    return SimpleUploadedFile(nombre, PNG, content_type="image/png")


def crear_usuario(correo, rol, **extra):
    return Usuario.objects.create_user(
        correo, PASSWORD, nombre=correo.split("@")[0], rol=rol,
        estado_verificacion=EstadoVerificacion.APROBADO, **extra,
    )


@override_settings(MEDIA_ROOT=MEDIA_TEMPORAL)
class RequisitosInterfazTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_TEMPORAL, ignore_errors=True)

    def test_base_incluye_salto_al_contenido_y_asistente(self):
        respuesta = self.client.get(reverse("usuarios:inicio"))
        self.assertContains(respuesta, "Saltar al contenido principal")
        self.assertContains(respuesta, 'id="contenido-principal"')
        self.assertContains(respuesta, 'id="btnAyuda"')
        self.assertContains(respuesta, "Hablar con soporte")

    def test_formulario_cambiar_clave_muestra_fortaleza(self):
        usuario = crear_usuario("clave@example.com", Rol.CLIENTE)
        self.client.force_login(usuario)
        respuesta = self.client.get(reverse("usuarios:cambiar_password"))
        self.assertContains(respuesta, "fortalezaCambio")
        self.assertContains(respuesta, "data-fortaleza")

    def test_archivos_de_validacion_y_ayuda_estan_disponibles(self):
        base = Path(settings.STATICFILES_DIRS[0])
        validacion = (base / "js" / "validacion.js").read_text()
        ayuda = (base / "js" / "ayuda.js").read_text()
        foto_js = (base / "js" / "foto_perfil.js").read_text()
        self.assertIn("aria-invalid", validacion)
        self.assertIn("Mensajes.requerido", validacion)
        self.assertIn("Excelente", validacion)
        self.assertIn("panelAyuda", ayuda)
        self.assertIn("canvas", foto_js)


@override_settings(MEDIA_ROOT=MEDIA_TEMPORAL)
class RegistroFotoTests(TestCase):
    def datos_trabajador(self, **extra):
        datos = {
            "nombre": "Luis Gomez", "correo": "luis@example.com", "rol": "TRABAJADOR",
            "password": PASSWORD, "confirm_password": PASSWORD,
            "acepta_terminos": "true", "acepta_datos": "true",
            "telefono": "3109876543", "localidad": "Suba", "oficio": "Plomería",
            "anios_experiencia": "5", "cuenta_bancaria": "Banco Demo Ahorros 000111",
            "numero_documento": "1012345678",
            "documento": foto("doc.png"), "selfie": foto("selfie.png"),
        }
        datos.update(extra)
        return datos

    def test_trabajador_sin_foto_de_perfil_no_se_registra(self):
        respuesta = self.client.post(reverse("usuarios:registro"), self.datos_trabajador())
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("foto_perfil", respuesta.context["form"].errors)
        self.assertFalse(Usuario.objects.filter(correo="luis@example.com").exists())

    def test_trabajador_con_foto_de_perfil_se_registra(self):
        respuesta = self.client.post(
            reverse("usuarios:registro"),
            self.datos_trabajador(foto_perfil=foto("perfil.png")),
        )
        self.assertRedirects(respuesta, reverse("usuarios:login"))
        self.assertTrue(Usuario.objects.get(correo="luis@example.com").foto_perfil.name)

    def test_cliente_no_necesita_foto(self):
        datos = {
            "nombre": "Ana Perez", "correo": "ana@example.com", "rol": "CLIENTE",
            "password": PASSWORD, "confirm_password": PASSWORD,
            "acepta_terminos": "true", "acepta_datos": "true",
            "telefono": "3001234567", "localidad": "Chapinero",
        }
        respuesta = self.client.post(reverse("usuarios:registro"), datos)
        self.assertRedirects(respuesta, reverse("usuarios:login"))


@override_settings(MEDIA_ROOT=MEDIA_TEMPORAL)
class FotoPerfilTests(TestCase):
    def setUp(self):
        self.cliente = crear_usuario("cliente@example.com", Rol.CLIENTE)
        self.trabajador = crear_usuario("trabajador@example.com", Rol.TRABAJADOR)
        self.otro = crear_usuario("otro@example.com", Rol.CLIENTE)
        self.admin = crear_usuario("admin@example.com", Rol.ADMINISTRADOR)

    def test_editar_perfil_guarda_la_foto(self):
        self.client.force_login(self.cliente)
        datos = {
            "nombre": "Cliente Nuevo", "correo": self.cliente.correo,
            "telefono": self.cliente.telefono or "", "localidad": "Chapinero",
            "barrio": "Marly", "foto_perfil": foto(),
        }
        respuesta = self.client.post(reverse("usuarios:editar_perfil"), datos)
        self.assertRedirects(respuesta, reverse("usuarios:perfil"))
        self.cliente.refresh_from_db()
        self.assertTrue(self.cliente.foto_perfil.name)

    def test_trabajador_sin_foto_no_puede_guardar_perfil(self):
        self.client.force_login(self.trabajador)
        datos = {
            "nombre": self.trabajador.nombre, "correo": self.trabajador.correo,
            "telefono": self.trabajador.telefono or "", "localidad": "Suba", "barrio": "",
        }
        respuesta = self.client.post(reverse("usuarios:editar_perfil"), datos)
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("foto_perfil", respuesta.context["form"].errors)

    def test_la_foto_se_sirve_protegida_y_sin_cache(self):
        self.cliente.foto_perfil = foto()
        self.cliente.save()
        self.client.force_login(self.cliente)
        url = reverse("usuarios:foto_perfil", args=[self.cliente.id])
        respuesta = self.client.get(url)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta["Content-Type"], "image/png")
        self.assertIn("no-store", respuesta["Cache-Control"])

    def test_otro_usuario_no_ve_la_foto(self):
        self.cliente.foto_perfil = foto()
        self.cliente.save()
        self.client.force_login(self.otro)
        url = reverse("usuarios:foto_perfil", args=[self.cliente.id])
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_admin_y_relacionados_ven_la_foto(self):
        self.trabajador.foto_perfil = foto()
        self.trabajador.save()
        servicios_solicitud.crear_solicitud(
            self.cliente,
            descripcion="Reparar una fuga de agua en el baño principal",
            categoria=CategoriaServicio.PLOMERIA,
            localidad="Chapinero", barrio="Marly", precio_ofertado=50000,
        )
        solicitud = self.cliente.solicitudes_como_cliente.first()
        solicitud.trabajador = self.trabajador
        solicitud.save(update_fields=["trabajador"])

        url = reverse("usuarios:foto_perfil", args=[self.trabajador.id])
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(url).status_code, 200)
        self.client.force_login(self.cliente)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_sin_foto_devuelve_404(self):
        self.client.force_login(self.cliente)
        url = reverse("usuarios:foto_perfil", args=[self.cliente.id])
        self.assertEqual(self.client.get(url).status_code, 404)


@override_settings(MEDIA_ROOT=MEDIA_TEMPORAL)
class FotoDelTrabajadorEnSolicitudYChatTests(TestCase):
    def setUp(self):
        self.cliente = crear_usuario("cliente@example.com", Rol.CLIENTE)
        self.trabajador = crear_usuario("trabajador@example.com", Rol.TRABAJADOR)
        self.trabajador.foto_perfil = foto("trabajador.png")
        self.trabajador.save()
        servicios_solicitud.crear_solicitud(
            self.cliente,
            descripcion="Reparar una fuga de agua en el baño principal",
            categoria=CategoriaServicio.PLOMERIA,
            localidad="Chapinero", barrio="Marly", precio_ofertado=50000,
        )
        self.solicitud = self.cliente.solicitudes_como_cliente.first()
        self.solicitud.trabajador = self.trabajador
        self.solicitud.save(update_fields=["trabajador"])
        self.url_foto = reverse("usuarios:foto_perfil", args=[self.trabajador.id])
        self.client.force_login(self.cliente)

    def test_mis_solicitudes_muestra_la_foto_del_trabajador_asignado(self):
        respuesta = self.client.get(reverse("solicitudes:mis_solicitudes"))
        self.assertContains(respuesta, self.url_foto)
        self.assertContains(respuesta, "Foto de perfil de trabajador")

    def test_el_chat_muestra_la_foto_del_trabajador_asignado(self):
        respuesta = self.client.get(
            reverse("mensajeria:chat", args=[self.solicitud.id])
        )
        self.assertContains(respuesta, self.url_foto)
        self.assertContains(respuesta, "Foto de perfil de trabajador")

    def test_la_foto_mostrada_se_descarga_sin_cache_para_el_cliente(self):
        respuesta = self.client.get(self.url_foto)
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("no-store", respuesta["Cache-Control"])
