"""Pruebas del diagnóstico de APIs y del simulador de antecedentes."""
import threading
from http.server import ThreadingHTTPServer
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.test import SimpleTestCase, override_settings

from usuarios.antecedentes import consultar_api
from usuarios.management.commands.simular_antecedentes import ManejadorAntecedentes


class ProbarApisTests(SimpleTestCase):
    @override_settings(
        FACEPP_API_KEY="",
        FACEPP_API_SECRET="",
        ANTECEDENTES_API_URL="",
        FCM_HABILITADO=False,
    )
    def test_sin_configuracion_avisa_sin_llamar_a_nadie(self):
        salida = StringIO()
        call_command("probar_apis", stdout=salida)
        texto = salida.getvalue()

        self.assertIn("Sin credenciales", texto)
        self.assertIn("Sin URL configurada", texto)
        self.assertIn("Deshabilitado", texto)

    @override_settings(
        FACEPP_API_KEY="clave",
        FACEPP_API_SECRET="secreto",
        ANTECEDENTES_API_URL="",
        FCM_HABILITADO=False,
    )
    @mock.patch(
        "usuarios.estrategias_verificacion.VerificacionFacePlusPlus._comparar",
        return_value={"confidence": 88.5},
    )
    def test_facepp_con_imagenes_muestra_la_confianza(self, _comparar):
        salida = StringIO()
        call_command(
            "probar_apis",
            "--documento", "documento.jpg",
            "--selfie", "selfie.jpg",
            stdout=salida,
        )
        self.assertIn("88.50", salida.getvalue())

    @override_settings(
        FACEPP_API_KEY="clave",
        FACEPP_API_SECRET="secreto",
        ANTECEDENTES_API_URL="",
        FCM_HABILITADO=False,
    )
    @mock.patch(
        "usuarios.estrategias_verificacion.VerificacionFacePlusPlus._comparar",
        return_value={"faces1": [], "faces2": []},
    )
    def test_facepp_sin_rostros_lo_avisa(self, _comparar):
        salida = StringIO()
        call_command(
            "probar_apis",
            "--documento", "documento.jpg",
            "--selfie", "selfie.jpg",
            stdout=salida,
        )
        self.assertIn("no detectó un rostro", salida.getvalue())

    @override_settings(
        FACEPP_API_KEY="",
        FACEPP_API_SECRET="",
        ANTECEDENTES_API_URL="https://antecedentes.example.com/consulta",
        FCM_HABILITADO=False,
    )
    @mock.patch(
        "usuarios.antecedentes.consultar_api",
        return_value='{"estado": "LIMPIO"}',
    )
    def test_antecedentes_muestra_la_respuesta(self, _consultar):
        salida = StringIO()
        call_command("probar_apis", stdout=salida)
        self.assertIn("Respuesta recibida", salida.getvalue())
        self.assertIn("LIMPIO", salida.getvalue())


class SimuladorAntecedentesTests(SimpleTestCase):
    def test_el_simulador_responde_la_consulta(self):
        servidor = ThreadingHTTPServer(("127.0.0.1", 0), ManejadorAntecedentes)
        hilo = threading.Thread(target=servidor.serve_forever, daemon=True)
        hilo.start()
        try:
            url = (
                f"http://127.0.0.1:{servidor.server_address[1]}"
                "/antecedentes/api/consulta"
            )
            with override_settings(ANTECEDENTES_API_URL=url):
                respuesta = consultar_api("1234567890", "Prueba Cambell")
        finally:
            servidor.shutdown()
            servidor.server_close()
            hilo.join(timeout=5)

        self.assertIn("LIMPIO", respuesta)
        self.assertIn("1234567890", respuesta)
