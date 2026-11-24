"""Pruebas de exportación PDF de los historiales (HU-C17 y HU-T21)."""
from datetime import timedelta

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from usuarios.models import EstadoVerificacion, Rol, Usuario

from .models import CategoriaServicio, EstadoSolicitud, Solicitud

PASSWORD = "Admin1234!"


def crear_usuario(correo, rol, **extra):
    return Usuario.objects.create_user(
        correo, PASSWORD, nombre=correo.split("@")[0], rol=rol,
        estado_verificacion=EstadoVerificacion.APROBADO, **extra,
    )


@override_settings(EXPORTACIONES_POR_MINUTO=10)
class HistorialPdfTests(TestCase):
    def setUp(self):
        cache.clear()
        self.cliente = crear_usuario("cliente@example.com", Rol.CLIENTE)
        self.trabajador = crear_usuario("trabajador@example.com", Rol.TRABAJADOR)
        self.ajeno = crear_usuario("ajeno@example.com", Rol.TRABAJADOR)
        ahora = timezone.now()
        self.solicitud = Solicitud.objects.create(
            descripcion="Reparar la fuga de agua del baño principal",
            categoria=CategoriaServicio.PLOMERIA,
            cliente=self.cliente,
            trabajador=self.trabajador,
            estado=EstadoSolicitud.COMPLETADA,
            precio_ofertado=75000,
            calificacion=5,
            fecha_creacion=ahora,
            fecha_finalizacion=ahora,
        )
        self.url_cliente = reverse("solicitudes:historial_cliente_pdf")
        self.url_trabajador = reverse("solicitudes:historial_trabajos_pdf")

    def test_el_cliente_descarga_su_historial_en_pdf(self):
        self.client.force_login(self.cliente)
        respuesta = self.client.get(self.url_cliente)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta["Content-Type"], "application/pdf")
        self.assertTrue(respuesta.content.startswith(b"%PDF"))
        self.assertIn("historial_servicios", respuesta["Content-Disposition"])
        self.assertIn("no-store", respuesta["Cache-Control"])

    def test_el_trabajador_descarga_su_historial_en_pdf(self):
        self.client.force_login(self.trabajador)
        respuesta = self.client.get(self.url_trabajador)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta["Content-Type"], "application/pdf")
        self.assertTrue(respuesta.content.startswith(b"%PDF"))
        self.assertIn("historial_trabajos", respuesta["Content-Disposition"])

    def test_cada_historial_solo_lo_descarga_su_dueno(self):
        self.client.force_login(self.cliente)
        self.assertEqual(self.client.get(self.url_trabajador).status_code, 403)
        self.client.force_login(self.trabajador)
        self.assertEqual(self.client.get(self.url_cliente).status_code, 403)

    def test_las_pantallas_de_historial_muestran_el_boton_y_los_filtros(self):
        self.client.force_login(self.cliente)
        cliente = self.client.get(reverse("solicitudes:historial_cliente"))
        self.assertContains(cliente, "Descargar PDF")
        self.assertContains(cliente, self.url_cliente)
        self.assertContains(cliente, 'name="estado"')

        self.client.force_login(self.trabajador)
        trabajador = self.client.get(reverse("solicitudes:historial_trabajos"))
        self.assertContains(trabajador, "Descargar PDF")
        self.assertContains(trabajador, self.url_trabajador)
        self.assertContains(trabajador, 'name="desde"')

    def test_los_filtros_de_estado_y_fecha_se_aplican_al_historial(self):
        self.client.force_login(self.cliente)
        url = reverse("solicitudes:historial_cliente")
        completadas = self.client.get(url, {"estado": EstadoSolicitud.COMPLETADA})
        self.assertContains(completadas, "Reparar la fuga de agua del baño principal")

        canceladas = self.client.get(url, {"estado": EstadoSolicitud.CANCELADA})
        self.assertNotContains(canceladas, "Reparar la fuga de agua del baño principal")

        futuro = (timezone.localdate() + timedelta(days=1)).isoformat()
        por_fecha = self.client.get(url, {"desde": futuro})
        self.assertNotContains(por_fecha, "Reparar la fuga de agua del baño principal")

    def test_el_filtro_se_conserva_en_el_enlace_del_pdf(self):
        self.client.force_login(self.cliente)
        respuesta = self.client.get(
            reverse("solicitudes:historial_cliente"),
            {"estado": EstadoSolicitud.COMPLETADA},
        )
        self.assertContains(respuesta, self.url_cliente + "?estado=COMPLETADA")

    @override_settings(EXPORTACIONES_POR_MINUTO=1)
    def test_hay_un_limite_de_descargas_consecutivas(self):
        self.client.force_login(self.cliente)
        primera = self.client.get(self.url_cliente)
        self.assertEqual(primera.status_code, 200)
        segunda = self.client.get(self.url_cliente)
        self.assertRedirects(segunda, reverse("solicitudes:historial_cliente"))
