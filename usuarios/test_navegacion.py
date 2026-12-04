"""Navegación por rol: menú único, premium solo para trabajadores y rutas bloqueadas."""
from django.test import TestCase
from django.urls import reverse

from .models import EstadoVerificacion, Rol, Usuario

_telefono = [3000000000]


def crear_usuario(correo, rol):
    _telefono[0] += 1
    return Usuario.objects.create_user(
        correo,
        "Clave1234",
        nombre="Usuario de Prueba",
        rol=rol,
        telefono=str(_telefono[0]),
        estado_verificacion=EstadoVerificacion.APROBADO,
    )


class NavegacionPorRolTests(TestCase):
    def test_el_menu_del_cliente_no_ofrece_premium(self):
        cliente = crear_usuario("cliente@example.com", Rol.CLIENTE)
        self.client.force_login(cliente)

        respuesta = self.client.get(reverse("usuarios:panel"))

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Ver perfil")
        self.assertNotContains(respuesta, "Hazte premium")
        self.assertNotContains(respuesta, reverse("pagos:suscripcion"))

    def test_mis_solicitudes_no_muestra_el_banner_premium(self):
        cliente = crear_usuario("cliente2@example.com", Rol.CLIENTE)
        self.client.force_login(cliente)

        respuesta = self.client.get(reverse("solicitudes:mis_solicitudes"))

        self.assertEqual(respuesta.status_code, 200)
        self.assertNotContains(respuesta, "Hazte Premium")
        self.assertNotContains(respuesta, "Ver planes premium")

    def test_el_cliente_tiene_un_unico_boton_naranja_de_nueva_solicitud(self):
        cliente = crear_usuario("cliente3@example.com", Rol.CLIENTE)
        self.client.force_login(cliente)

        respuesta = self.client.get(reverse("usuarios:panel"))

        self.assertContains(respuesta, 'class="btn-nav btn-nav--solicitud">Nueva solicitud</a>')
        self.assertEqual(
            respuesta.content.decode().count('class="btn-nav btn-nav--solicitud"'), 1
        )
        etiquetas = [item["etiqueta"] for item in respuesta.context["nav_principal"]]
        self.assertNotIn("Nueva solicitud", etiquetas)

    def test_el_trabajador_conserva_su_suscripcion(self):
        trabajador = crear_usuario("trabajador@example.com", Rol.TRABAJADOR)
        self.client.force_login(trabajador)

        respuesta = self.client.get(reverse("usuarios:panel"))

        self.assertContains(respuesta, "Mi suscripción")
        self.assertContains(respuesta, "Hazte premium")
        self.assertContains(respuesta, reverse("pagos:suscripcion"))

    def test_el_menu_del_trabajador_tiene_seccion_aparte(self):
        trabajador = crear_usuario("trabajador2@example.com", Rol.TRABAJADOR)
        self.client.force_login(trabajador)

        respuesta = self.client.get(reverse("usuarios:panel"))
        contenido = respuesta.content.decode()

        self.assertIn("Mi actividad", contenido)
        self.assertIn("Premium", contenido)
        self.assertLess(contenido.index("Hazte premium"), contenido.index("Mi actividad"))
        self.assertLess(contenido.index("Mi actividad"), contenido.index("Cerrar sesión"))

    def test_barra_superior_del_trabajador_muestra_solo_sus_enlaces(self):
        trabajador = crear_usuario("trabajador3@example.com", Rol.TRABAJADOR)
        self.client.force_login(trabajador)

        respuesta = self.client.get(reverse("usuarios:panel"))

        etiquetas = [item["etiqueta"] for item in respuesta.context["nav_principal"]]
        self.assertEqual(
            etiquetas, ["Disponibles", "Mis trabajos", "Historial", "Notificaciones"]
        )
        self.assertEqual(
            [item["etiqueta"] for item in respuesta.context["menu_trabajador_items"]],
            ["Mis ingresos", "Mi cobertura", "Mi suscripción"],
        )
        self.assertContains(respuesta, 'class="nav-inferior"')

    def test_el_aliado_ve_solo_anuncios_y_notificaciones(self):
        aliado = crear_usuario("aliado@example.com", Rol.ALIADO_COMERCIAL)
        self.client.force_login(aliado)

        respuesta = self.client.get(reverse("usuarios:panel"))

        etiquetas = [item["etiqueta"] for item in respuesta.context["nav_principal"]]
        self.assertEqual(etiquetas, ["Mis anuncios", "Notificaciones"])
        self.assertNotContains(respuesta, "Hazte premium")

    def test_el_administrador_tiene_barra_lateral_con_gestion(self):
        administrador = crear_usuario("admin@example.com", Rol.ADMINISTRADOR)
        self.client.force_login(administrador)

        respuesta = self.client.get(reverse("usuarios:panel"))

        etiquetas = [item["etiqueta"] for item in respuesta.context["admin_nav_items"]]
        self.assertEqual(
            etiquetas,
            [
                "Verificaciones", "Usuarios", "Reportes", "Reembolsos",
                "Anuncios", "Estadísticas", "Gestión",
            ],
        )
        self.assertContains(respuesta, 'class="admin-sidebar"')
        self.assertNotContains(respuesta, "Hazte premium")

    def test_no_hay_cerrar_sesion_suelto_en_la_barra(self):
        for correo, rol in [
            ("cliente4@example.com", Rol.CLIENTE),
            ("trabajador4@example.com", Rol.TRABAJADOR),
            ("aliado4@example.com", Rol.ALIADO_COMERCIAL),
            ("admin4@example.com", Rol.ADMINISTRADOR),
        ]:
            with self.subTest(rol=rol):
                self.client.force_login(crear_usuario(correo, rol))
                respuesta = self.client.get(reverse("usuarios:panel"))
                self.assertNotContains(respuesta, 'class="btn-logout"')
                self.assertContains(respuesta, 'class="menu-cerrar"')


class CuentaPorRolTests(TestCase):
    def test_perfil_datos_y_contrasena_existen_para_los_cuatro_roles(self):
        roles = [
            Rol.CLIENTE,
            Rol.TRABAJADOR,
            Rol.ALIADO_COMERCIAL,
            Rol.ADMINISTRADOR,
        ]
        for indice, rol in enumerate(roles):
            self.client.force_login(crear_usuario(f"cuenta{indice}@example.com", rol))
            for nombre in ("perfil", "editar_perfil", "cambiar_password"):
                with self.subTest(rol=rol, vista=nombre):
                    respuesta = self.client.get(reverse(f"usuarios:{nombre}"))
                    self.assertEqual(respuesta.status_code, 200)


class SuscripcionBloqueadaTests(TestCase):
    def test_rutas_de_suscripcion_estan_bloqueadas_para_otros_roles(self):
        roles = [Rol.CLIENTE, Rol.ALIADO_COMERCIAL, Rol.ADMINISTRADOR]
        for indice, rol in enumerate(roles):
            self.client.force_login(crear_usuario(f"subs{indice}@example.com", rol))
            for nombre, metodo in [
                ("pagos:suscripcion", "get"),
                ("pagos:contratar_suscripcion", "post"),
                ("pagos:cancelar_suscripcion", "post"),
            ]:
                with self.subTest(rol=rol, vista=nombre):
                    respuesta = getattr(self.client, metodo)(reverse(nombre))
                    self.assertEqual(respuesta.status_code, 403)
                    self.assertNotIn("Suscripción premium", respuesta.content.decode())
