"""Pruebas de la Fase 2: clasificación de urgencia y motor de recomendación."""
import shutil
import tempfile
from datetime import datetime, time, timedelta
from pathlib import Path
from unittest import mock

from django.core.management import call_command
from django.contrib.messages import get_messages
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from pagos.models import Suscripcion
from solicitudes.models import EstadoSolicitud, MAX_DESCRIPCION, Solicitud, Urgencia
from solicitudes.servicios import crear_solicitud
from usuarios.cobertura import distancia_km
from usuarios.models import (
    CoberturaTrabajador,
    EstadoVerificacion,
    Horario,
    Rol,
    Usuario,
)

from . import clasificador, motor
from .models import RecomendacionIA

PASSWORD = "Clave1234"
MODELOS_TEMPORAL = tempfile.mkdtemp()
RUTA_MODELO = Path(MODELOS_TEMPORAL) / "clasificador.joblib"


def crear_usuario(correo, rol, **extra):
    return Usuario.objects.create_user(
        correo, PASSWORD, nombre=correo.split("@")[0], rol=rol, **extra
    )


def crear_trabajador(correo, documento, **extra):
    datos = {
        "nombre": extra.pop("nombre", correo.split("@")[0]),
        "rol": Rol.TRABAJADOR,
        "numero_documento": documento,
        "estado_verificacion": EstadoVerificacion.APROBADO,
        "anios_experiencia": 5,
    }
    datos.update(extra)
    return Usuario.objects.create_user(correo, PASSWORD, **datos)


def dar_cobertura(trabajador, localidades=("Chapinero",), categorias=("PLOMERIA",),
                  radio_km=10, disponible=True):
    return CoberturaTrabajador.objects.create(
        trabajador=trabajador,
        localidades=list(localidades),
        categorias=list(categorias),
        radio_km=radio_km,
        disponible=disponible,
        hora_inicio=time(0, 0),
        hora_fin=time(23, 59),
    )


class BaseRecomendacionTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MODELOS_TEMPORAL, ignore_errors=True)

    def setUp(self):
        self.cliente = crear_usuario(
            "cliente@example.com", Rol.CLIENTE,
            localidad="Chapinero", barrio="Chicó",
        )
        self.trabajador = crear_trabajador("plomero@example.com", "900000001")
        dar_cobertura(self.trabajador)

    def solicitud(self, **extra):
        datos = {
            "descripcion": "Hay una fuga de agua en la cocina",
            "categoria": "PLOMERIA",
            "localidad": "Chapinero",
            "barrio": "Chicó",
            "latitud": 4.6760,
            "longitud": -74.0470,
            "precio_ofertado": 100000,
        }
        datos.update(extra)
        return crear_solicitud(self.cliente, **datos)


class ClasificadorTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MODELOS_TEMPORAL, ignore_errors=True)

    def test_sin_modelo_usa_reglas_por_palabras(self):
        with override_settings(RECOMENDACION_RUTA_MODELO=RUTA_MODELO / "no-existe.joblib"):
            urgencia, confianza = clasificador.clasificar("Esto es urgente, hay una fuga")
        self.assertEqual(urgencia, Urgencia.ALTA)
        self.assertEqual(confianza, 60.0)

    def test_reglas_reconocen_trabajo_sin_afan(self):
        urgencia, _ = clasificador._clasificar_por_reglas(
            "Quiero una cotización cuando puedan, sin urgencia"
        )
        self.assertEqual(urgencia, Urgencia.BAJA)

    def test_texto_vacio_queda_en_media(self):
        self.assertEqual(clasificador.clasificar("")[0], Urgencia.MEDIA)

    @override_settings(RECOMENDACION_RUTA_MODELO=RUTA_MODELO)
    def test_entrenar_y_clasificar(self):
        resultado = clasificador.entrenar(usar_base_de_datos=False)
        self.assertTrue(Path(resultado["ruta"]).exists())
        self.assertEqual(set(resultado["clases"]), set(Urgencia.values))

        urgencia, confianza = clasificador.clasificar("Emergencia, se inunda la casa")
        self.assertIn(urgencia, Urgencia.values)
        self.assertGreaterEqual(confianza, 0)
        self.assertLessEqual(confianza, 100)

    @override_settings(RECOMENDACION_RUTA_MODELO=RUTA_MODELO)
    def test_el_modelo_usa_las_solicitudes_guardadas(self):
        cliente = crear_usuario("c@example.com", Rol.CLIENTE)
        Solicitud.objects.create(
            cliente=cliente, descripcion="Trabajo programado sin afán",
            categoria="PLOMERIA", urgencia=Urgencia.BAJA,
        )
        resultado = clasificador.entrenar()
        self.assertGreaterEqual(resultado["ejemplos_bd"], 1)

    def test_resumen_recorta_textos_largos(self):
        resumen = clasificador.resumir("palabra " * 60, "Plomería")
        self.assertTrue(resumen.startswith("Plomería: "))
        self.assertLessEqual(len(resumen), 175)
        self.assertTrue(resumen.endswith("…"))

    def test_texto_gigante_se_recorta_antes_de_clasificar(self):
        modelo = mock.Mock()
        modelo.classes_ = ["BAJA", "MEDIA", "ALTA"]
        modelo.predict_proba.return_value = [[0.1, 0.2, 0.7]]

        with mock.patch.object(clasificador, "_modelo_en_memoria", return_value=modelo):
            clasificador.clasificar("a" * (MAX_DESCRIPCION + 500))

        texto_clasificado = modelo.predict_proba.call_args[0][0][0]
        self.assertEqual(len(texto_clasificado), MAX_DESCRIPCION)

    @override_settings(RECOMENDACION_RUTA_MODELO=RUTA_MODELO)
    def test_comando_entrenar_clasificador(self):
        call_command("entrenar_clasificador", "--sin-base-de-datos", verbosity=0)
        self.assertTrue(RUTA_MODELO.exists())

    @override_settings(RECOMENDACION_RUTA_MODELO=RUTA_MODELO)
    def test_un_modelo_manipulado_no_se_carga(self):
        """El archivo del modelo usa pickle: si cambia sin actualizar la firma, se ignora."""
        clasificador.entrenar(usar_base_de_datos=False)
        clasificador._CACHE.update({"ruta": None, "modelo": None})

        # Se reemplaza el contenido del modelo sin tocar su archivo de firma.
        RUTA_MODELO.write_bytes(b"contenido alterado")
        clasificador._CACHE.update({"ruta": None, "modelo": None})

        urgencia, confianza = clasificador.clasificar("Emergencia, hay una fuga")

        # Sin modelo confiable se responde con las reglas por palabras.
        self.assertEqual(urgencia, Urgencia.ALTA)
        self.assertEqual(confianza, 60.0)

    @override_settings(RECOMENDACION_RUTA_MODELO=RUTA_MODELO)
    def test_un_modelo_sin_firma_no_se_carga(self):
        clasificador.entrenar(usar_base_de_datos=False)
        clasificador._CACHE.update({"ruta": None, "modelo": None})

        # Un modelo viejo (sin `.sha256`) ya no se considera confiable.
        Path(str(RUTA_MODELO) + ".sha256").unlink()
        clasificador._CACHE.update({"ruta": None, "modelo": None})

        urgencia, confianza = clasificador.clasificar("Quiero una cotización")

        self.assertEqual(urgencia, Urgencia.BAJA)
        self.assertEqual(confianza, 60.0)


class PuntajeTests(BaseRecomendacionTests):
    def test_especialidad_aporta_el_mayor_peso(self):
        solicitud = self.solicitud()
        otro = crear_trabajador("electricista@example.com", "900000002")
        dar_cobertura(otro, categorias=("ELECTRICIDAD",))

        puntaje_ok, _, _ = motor.calcular_puntaje(
            solicitud, self.trabajador, self.trabajador.cobertura
        )
        puntaje_otro, _, _ = motor.calcular_puntaje(
            solicitud, otro, otro.cobertura
        )
        self.assertGreater(puntaje_ok, puntaje_otro)

    def test_calificacion_y_experiencia_suben_el_puntaje(self):
        solicitud = self.solicitud()
        base, _, _ = motor.calcular_puntaje(
            solicitud, self.trabajador, self.trabajador.cobertura
        )

        self.trabajador.calificacion_promedio = 5.0
        self.trabajador.total_calificaciones = 10
        self.trabajador.anios_experiencia = 10
        self.trabajador.save()
        mejor, _, _ = motor.calcular_puntaje(
            solicitud, self.trabajador, self.trabajador.cobertura
        )
        self.assertGreater(mejor, base)

    def test_premium_suma_puntos(self):
        solicitud = self.solicitud()
        antes, _, _ = motor.calcular_puntaje(
            solicitud, self.trabajador, self.trabajador.cobertura
        )
        Suscripcion.objects.create(
            trabajador=self.trabajador,
            activa=True,
            fecha_vencimiento=timezone.now() + timedelta(days=30),
        )
        despues, _, _ = motor.calcular_puntaje(
            solicitud, self.trabajador, self.trabajador.cobertura
        )
        self.assertGreater(despues, antes)

    def test_distancia_haversine(self):
        # Dos puntos conocidos de Bogotá: el resultado debe ser razonable.
        kilometros = distancia_km(4.6760, -74.0470, 4.7589, -74.0490)
        self.assertGreater(kilometros, 5)
        self.assertLess(kilometros, 15)

    def test_urgencia_alta_premia_el_horario_que_cubre(self):
        solicitud = self.solicitud()
        solicitud.urgencia = Urgencia.ALTA
        solicitud.save(update_fields=["urgencia"])
        momento = timezone.make_aware(datetime(2026, 5, 4, 10, 0))  # lunes 10:00

        # El bloque de este trabajador no cubre el momento; el otro sí.
        Horario.objects.create(
            trabajador=self.trabajador, dia_semana=0,
            hora_inicio=time(12, 0), hora_fin=time(14, 0),
        )
        otro = crear_trabajador("otro@example.com", "900000003")
        dar_cobertura(otro)
        Horario.objects.create(
            trabajador=otro, dia_semana=0,
            hora_inicio=time(9, 0), hora_fin=time(11, 0),
        )

        puntaje_otro, _, _ = motor.calcular_puntaje(solicitud, otro, otro.cobertura, momento)
        puntaje_este, _, _ = motor.calcular_puntaje(
            solicitud, self.trabajador, self.trabajador.cobertura, momento
        )
        self.assertGreater(puntaje_otro, puntaje_este)

    def test_una_solicitud_sin_cobertura_no_rompe(self):
        solicitud = self.solicitud()
        sin_cobertura = crear_trabajador("sin@example.com", "900000004")
        puntaje, distancia, motivos = motor.calcular_puntaje(solicitud, sin_cobertura)
        self.assertEqual(puntaje, 0.0)
        self.assertIsNone(distancia)
        self.assertIn("cobertura", motivos[0])

    @override_settings(RECOMENDACION_PESOS={
        "categoria": 0, "distancia": 0, "calificacion": 0,
        "experiencia": 0, "disponibilidad": 0, "premium": 0,
    })
    def test_los_pesos_se_leen_de_settings(self):
        solicitud = self.solicitud()
        puntaje, _, _ = motor.calcular_puntaje(
            solicitud, self.trabajador, self.trabajador.cobertura
        )
        self.assertEqual(puntaje, 0.0)


class RecomendacionTests(BaseRecomendacionTests):
    def test_crear_solicitud_clasifica_urgencia_y_resumen(self):
        solicitud = self.solicitud(
            descripcion="Emergencia: se está inundando la cocina, vengan ya"
        )
        self.assertEqual(solicitud.urgencia, Urgencia.ALTA)
        self.assertIsNotNone(solicitud.confianza_ia)
        self.assertIn("Plomería", solicitud.resumen_ia)

    def test_guarda_como_maximo_tres_recomendaciones(self):
        for i in range(4):
            trabajador = crear_trabajador(f"t{i}@example.com", f"91000000{i}")
            dar_cobertura(trabajador)
            trabajador.calificacion_promedio = i + 1
            trabajador.total_calificaciones = 2
            trabajador.save()

        solicitud = self.solicitud()
        recomendaciones = list(RecomendacionIA.objects.filter(solicitud=solicitud))
        self.assertEqual(len(recomendaciones), 3)
        self.assertEqual([r.posicion for r in recomendaciones], [1, 2, 3])

    def test_ordena_de_mayor_a_menor_puntaje(self):
        otro = crear_trabajador("mejor@example.com", "920000001")
        dar_cobertura(otro)
        otro.calificacion_promedio = 5
        otro.total_calificaciones = 10
        otro.save()

        solicitud = self.solicitud()
        recomendaciones = list(motor.listar(solicitud))
        puntajes = [r.puntuacion for r in recomendaciones]
        self.assertEqual(puntajes, sorted(puntajes, reverse=True))
        self.assertEqual(recomendaciones[0].trabajador, otro)

    def test_no_recomienda_trabajadores_no_aprobados(self):
        pendiente = crear_trabajador(
            "pendiente@example.com", "930000001",
            estado_verificacion=EstadoVerificacion.PENDIENTE,
        )
        dar_cobertura(pendiente)
        solicitud = self.solicitud()
        ids = set(motor.listar(solicitud).values_list("trabajador_id", flat=True))
        self.assertNotIn(pendiente.id, ids)

    def test_sin_candidatos_devuelve_lista_vacia(self):
        self.trabajador.cobertura.disponible = False
        self.trabajador.cobertura.save()
        solicitud = self.solicitud()
        self.assertEqual(motor.recomendar(solicitud), [])

    def test_regenerar_reemplaza_y_no_duplica(self):
        solicitud = self.solicitud()
        self.assertEqual(motor.listar(solicitud).count(), 1)
        motor.recomendar(solicitud)
        self.assertEqual(motor.listar(solicitud).count(), 1)

    def test_puede_ver_solo_el_cliente_o_el_trabajador_asignado(self):
        solicitud = self.solicitud()
        otro_cliente = crear_usuario("otro@example.com", Rol.CLIENTE)
        self.assertTrue(motor.puede_ver(solicitud, self.cliente))
        self.assertFalse(motor.puede_ver(solicitud, otro_cliente))

        solicitud.trabajador = self.trabajador
        self.assertTrue(motor.puede_ver(solicitud, self.trabajador))


class VistaRecomendacionTests(BaseRecomendacionTests):
    def setUp(self):
        super().setUp()
        cache.clear()

    def test_el_cliente_ve_sus_recomendaciones(self):
        solicitud = self.solicitud()
        self.client.force_login(self.cliente)
        respuesta = self.client.get(reverse("recomendacion:ver", args=[solicitud.id]))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, self.trabajador.nombre)

    def test_otro_cliente_recibe_403(self):
        solicitud = self.solicitud()
        intruso = crear_usuario("intruso@example.com", Rol.CLIENTE)
        self.client.force_login(intruso)
        respuesta = self.client.get(reverse("recomendacion:ver", args=[solicitud.id]))
        self.assertEqual(respuesta.status_code, 403)

    def test_visitante_va_al_login(self):
        solicitud = self.solicitud()
        respuesta = self.client.get(reverse("recomendacion:ver", args=[solicitud.id]))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("usuarios:login"), respuesta.url)

    def test_el_administrador_puede_verlas(self):
        solicitud = self.solicitud()
        admin = crear_usuario("admin@example.com", Rol.ADMINISTRADOR)
        self.client.force_login(admin)
        respuesta = self.client.get(reverse("recomendacion:ver", args=[solicitud.id]))
        self.assertEqual(respuesta.status_code, 200)

    def test_regenerar_solo_por_post_y_solo_pendientes(self):
        solicitud = self.solicitud()
        self.client.force_login(self.cliente)

        self.assertEqual(
            self.client.get(reverse("recomendacion:regenerar", args=[solicitud.id])).status_code,
            405,
        )
        respuesta = self.client.post(reverse("recomendacion:regenerar", args=[solicitud.id]))
        self.assertRedirects(
            respuesta, reverse("recomendacion:ver", args=[solicitud.id])
        )

        solicitud.estado = EstadoSolicitud.CANCELADA
        solicitud.save(update_fields=["estado"])
        respuesta = self.client.post(reverse("recomendacion:regenerar", args=[solicitud.id]))
        self.assertRedirects(
            respuesta, reverse("recomendacion:ver", args=[solicitud.id])
        )

    @override_settings(RECOMENDACION_REGENERACIONES_POR_MINUTO=2)
    def test_regenerar_tiene_limite_por_usuario(self):
        solicitud = self.solicitud()
        self.client.force_login(self.cliente)
        for _ in range(2):
            self.client.post(reverse("recomendacion:regenerar", args=[solicitud.id]))

        respuesta = self.client.post(
            reverse("recomendacion:regenerar", args=[solicitud.id])
        )

        mensajes = [str(m) for m in get_messages(respuesta.wsgi_request)]
        self.assertTrue(any("Espera un minuto" in m for m in mensajes))


class SeedRecomendacionesTests(TestCase):
    def test_crea_solicitudes_demo_y_es_idempotente(self):
        crear_usuario("cliente@cambell.com", Rol.CLIENTE)
        trabajador = crear_trabajador("demo@example.com", "940000001")
        # Sin restricciones de zona ni especialidad: cubre las dos solicitudes demo.
        dar_cobertura(trabajador, localidades=(), categorias=())

        call_command("seed_recomendaciones", verbosity=0)
        self.assertEqual(Solicitud.objects.count(), 2)
        self.assertGreater(RecomendacionIA.objects.count(), 0)

        call_command("seed_recomendaciones", verbosity=0)
        self.assertEqual(Solicitud.objects.count(), 2)
