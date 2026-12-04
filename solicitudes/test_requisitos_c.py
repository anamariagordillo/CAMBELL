"""Pruebas de los requisitos nuevos HU-C02, HU-C14, HU-C15, HU-A12 y HU-S24."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from usuarios.cobertura import coordenadas_de_barrio
from usuarios.models import EstadoVerificacion, Rol, Usuario

from .models import CategoriaServicio, EstadoSolicitud, PrecioCategoria, Solicitud
from .precios import formato_pesos, precios_para_formulario

PASSWORD = "Admin1234!"
DESCRIPCION = "Arreglar la fuga del lavaplatos de la cocina y revisar la tubería principal."


def crear_usuario(correo, rol, **extra):
    return Usuario.objects.create_user(
        correo, PASSWORD, nombre=correo.split("@")[0], rol=rol,
        estado_verificacion=EstadoVerificacion.APROBADO, **extra,
    )


class RequisitosSolicitudTests(TestCase):
    def setUp(self):
        self.cliente = crear_usuario("cliente@example.com", Rol.CLIENTE)
        self.client.force_login(self.cliente)

    def datos(self, **extra):
        datos = {
            "descripcion": DESCRIPCION,
            "categoria": CategoriaServicio.PLOMERIA,
            "localidad": "Chapinero",
            "barrio": "Marly",
            "latitud": "4.6455",
            "longitud": "-74.0594",
            "direccion_especifica": "Cra 15 # 45-32, Marly",
            "precio_ofertado": "50000",
        }
        datos.update(extra)
        return datos

    def test_descripcion_corta_se_rechaza_y_la_de_40_caracteres_se_acepta(self):
        corta = self.client.post(reverse("solicitudes:nueva"), self.datos(descripcion="a" * 39))
        self.assertEqual(corta.status_code, 200)
        self.assertIn("descripcion", corta.context["form"].errors)
        self.assertFalse(Solicitud.objects.exists())

        larga = self.client.post(reverse("solicitudes:nueva"), self.datos(descripcion="b" * 40))
        self.assertRedirects(larga, reverse("solicitudes:mis_solicitudes"))
        self.assertEqual(Solicitud.objects.get().descripcion, "b" * 40)

    def test_formulario_muestra_pasos_guiados(self):
        respuesta = self.client.get(reverse("solicitudes:nueva"))
        self.assertContains(respuesta, "Paso 1 de 3")
        self.assertContains(respuesta, 'data-paso="2"')
        self.assertContains(respuesta, 'data-paso="3"')
        self.assertContains(respuesta, "data-avanzar")
        self.assertContains(respuesta, "data-retroceder")

    def test_el_precio_minimo_sale_de_la_configuracion_de_la_categoria(self):
        configuracion = PrecioCategoria.objects.get(categoria=CategoriaServicio.PLOMERIA)
        configuracion.precio_minimo = Decimal("30000.00")
        configuracion.sugerido_desde = Decimal("30000.00")
        configuracion.save()

        respuesta = self.client.post(
            reverse("solicitudes:nueva"), self.datos(precio_ofertado="20000")
        )
        errores = respuesta.context["form"].errors
        self.assertIn("precio_ofertado", errores)
        self.assertIn(formato_pesos("30000.00"), " ".join(errores["precio_ofertado"]))
        self.assertIn("Plomería", " ".join(errores["precio_ofertado"]))

        aceptada = self.client.post(
            reverse("solicitudes:nueva"), self.datos(precio_ofertado="30000")
        )
        self.assertRedirects(aceptada, reverse("solicitudes:mis_solicitudes"))

    def test_el_rango_sugerido_viene_de_la_base_y_llega_al_html(self):
        precios = precios_para_formulario()
        plomeria = next(p for p in precios if p["categoria"] == CategoriaServicio.PLOMERIA)
        self.assertEqual(plomeria["minimo"], "15000.00")
        self.assertEqual(plomeria["desde"], "50000.00")
        self.assertEqual(plomeria["hasta"], "150000.00")

        respuesta = self.client.get(reverse("solicitudes:nueva"))
        self.assertContains(respuesta, 'id="datos-precios"')
        self.assertContains(respuesta, "150000.00")
        self.assertContains(respuesta, "textoPrecioSugerido")

    def test_el_autocompletado_de_direccion_usa_los_barrios_del_catalogo(self):
        respuesta = self.client.get(reverse("solicitudes:nueva"))
        self.assertContains(respuesta, 'id="datos-localidades"')
        self.assertContains(respuesta, "Chapinero")
        self.assertContains(respuesta, "Marly")
        self.assertContains(respuesta, 'id="sugerenciasDireccion"')
        self.assertContains(respuesta, 'id="selectBarrio"')

    def test_el_marcador_es_arrastrable_y_hay_alternativa_si_falla_el_mapa(self):
        respuesta = self.client.get(reverse("solicitudes:nueva"))
        self.assertContains(respuesta, "draggable: true")
        self.assertContains(respuesta, "dragend")
        self.assertContains(respuesta, "tileerror")
        self.assertContains(respuesta, 'id="avisoMapa"')
        self.assertContains(respuesta, 'id="btnUbicacionAproximada"')
        self.assertContains(respuesta, "El mapa no cargó")

    def test_un_punto_lejano_del_barrio_se_rechaza(self):
        respuesta = self.client.post(
            reverse("solicitudes:nueva"), self.datos(latitud="4.1000", longitud="-74.0000")
        )
        errores = respuesta.context["form"].errors
        self.assertIn("latitud", errores)
        self.assertIn("lejos de Marly", " ".join(errores["latitud"]))
        self.assertFalse(Solicitud.objects.exists())

    def test_la_ubicacion_aproximada_del_catalogo_es_valida(self):
        lat, lon = coordenadas_de_barrio("Chapinero", "Marly")
        respuesta = self.client.post(
            reverse("solicitudes:nueva"),
            self.datos(latitud=str(lat), longitud=str(lon)),
        )
        self.assertRedirects(respuesta, reverse("solicitudes:mis_solicitudes"))
        solicitud = Solicitud.objects.get()
        self.assertEqual(solicitud.estado, EstadoSolicitud.PENDIENTE)
        self.assertEqual(solicitud.zona, "Marly, Chapinero, Bogotá")

    def test_la_configuracion_rechaza_un_rango_incoherente(self):
        configuracion = PrecioCategoria(
            categoria=CategoriaServicio.CERRAJERIA,
            precio_minimo=Decimal("50000.00"),
            sugerido_desde=Decimal("20000.00"),
            sugerido_hasta=Decimal("80000.00"),
        )
        with self.assertRaises(ValidationError) as error:
            configuracion.full_clean()
        self.assertIn("sugerido_desde", error.exception.message_dict)


class AdministracionPreciosTests(TestCase):
    def setUp(self):
        self.admin = Usuario.objects.create_superuser(
            "admin@example.com", PASSWORD, nombre="Administrador"
        )
        self.client.force_login(self.admin)

    def test_el_administrador_puede_cambiar_el_precio_de_una_categoria(self):
        configuracion = PrecioCategoria.objects.get(categoria=CategoriaServicio.PLOMERIA)
        url = reverse("admin:solicitudes_preciocategoria_change", args=[configuracion.pk])
        respuesta = self.client.get(url)
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "precio_minimo")

        respuesta = self.client.post(url, {
            "categoria": CategoriaServicio.PLOMERIA,
            "precio_minimo": "22000.00",
            "sugerido_desde": "45000.00",
            "sugerido_hasta": "160000.00",
            "activo": "on",
            "_save": "Guardar",
        })
        self.assertEqual(respuesta.status_code, 302)
        configuracion.refresh_from_db()
        self.assertEqual(configuracion.precio_minimo, Decimal("22000.00"))
        self.assertEqual(configuracion.sugerido_hasta, Decimal("160000.00"))
