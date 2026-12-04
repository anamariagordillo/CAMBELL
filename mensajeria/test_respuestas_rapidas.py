"""Pruebas de las respuestas rápidas del chat (HU-C16 y HU-T20)."""
from django.test import TestCase
from django.urls import reverse

from solicitudes.models import CategoriaServicio, EstadoSolicitud, Solicitud
from usuarios.models import EstadoVerificacion, Rol, Usuario

from . import respuestas
from .models import Mensaje

PASSWORD = "Admin1234!"


def crear_usuario(correo, rol, **extra):
    return Usuario.objects.create_user(
        correo, PASSWORD, nombre=correo.split("@")[0], rol=rol,
        estado_verificacion=EstadoVerificacion.APROBADO, **extra,
    )


class RespuestasRapidasTests(TestCase):
    def setUp(self):
        self.cliente = crear_usuario("cliente@example.com", Rol.CLIENTE)
        self.trabajador = crear_usuario("trabajador@example.com", Rol.TRABAJADOR)
        self.solicitud = Solicitud.objects.create(
            descripcion="Reparar una fuga de agua en la cocina",
            categoria=CategoriaServicio.PLOMERIA,
            cliente=self.cliente,
            trabajador=self.trabajador,
            estado=EstadoSolicitud.ACEPTADA,
        )
        self.url = reverse("mensajeria:chat", args=[self.solicitud.id])

    def test_el_cliente_ve_sus_respuestas_rapidas(self):
        self.client.force_login(self.cliente)
        respuesta = self.client.get(self.url)
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Respuestas rápidas")
        self.assertContains(respuesta, "¿A qué hora llegas?")
        self.assertContains(respuesta, "¿Puedes enviar una foto del problema?")
        self.assertContains(respuesta, "Confirmado")
        self.assertNotContains(respuesta, "Ya estoy en camino")

    def test_el_trabajador_ve_sus_respuestas_rapidas(self):
        self.client.force_login(self.trabajador)
        respuesta = self.client.get(self.url)
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Ya estoy en camino")
        self.assertContains(respuesta, "¿Puedes enviar una foto del problema?")
        self.assertContains(respuesta, "Confirmado")
        self.assertNotContains(respuesta, "¿A qué hora llegas?")

    def test_las_opciones_llenan_el_campo_desde_el_navegador(self):
        self.client.force_login(self.cliente)
        respuesta = self.client.get(self.url)
        self.assertContains(respuesta, "data-respuesta-rapida")
        self.assertContains(respuesta, "boton.dataset.texto")
        self.assertContains(respuesta, 'id="contenidoMensaje"')

    def test_una_respuesta_rapida_se_envia_y_valida_como_cualquier_mensaje(self):
        texto = respuestas.para(self.cliente)[0]["texto"]
        self.client.force_login(self.cliente)
        respuesta = self.client.post(self.url, {"contenido": texto})
        self.assertRedirects(respuesta, self.url)
        self.assertEqual(Mensaje.objects.get().contenido, texto)

    def test_estan_las_cuatro_frases_pedidas(self):
        textos = {
            opcion["texto"]
            for opcion in respuestas.para(self.cliente) + respuestas.para(self.trabajador)
        }
        self.assertTrue({
            "¿A qué hora llegas?",
            "Ya estoy en camino",
            "¿Puedes enviar una foto del problema?",
            "Confirmado",
        }.issubset(textos))

    def test_un_rol_sin_respuestas_rapidas_no_muestra_el_bloque(self):
        self.assertEqual(respuestas.para(crear_usuario("admin@example.com", Rol.ADMINISTRADOR)), [])
