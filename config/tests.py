"""Pruebas de la configuración de seguridad del proyecto."""
import os
import subprocess
import sys
from pathlib import Path

from django.test import SimpleTestCase

BASE_DIR = Path(__file__).resolve().parent.parent

# Ejecuta la configuración en un proceso aparte y devuelve lo que se imprima.
# Se desactiva load_dotenv para que el .env local no cambie el resultado.
_CODIGO = (
    "import os, dotenv\n"
    "dotenv.load_dotenv = lambda *a, **k: None\n"
    "import config.settings as s\n"
    "{impresion}\n"
)


def leer_settings(impresion, **variables):
    entorno = {**os.environ, "PYTHONPATH": str(BASE_DIR), **variables}
    for nombre in ("DEBUG", "SECRET_KEY"):
        entorno.pop(nombre, None)
    entorno.update(variables)

    resultado = subprocess.run(
        [sys.executable, "-c", _CODIGO.format(impresion=impresion)],
        cwd=BASE_DIR,
        env=entorno,
        capture_output=True,
        text=True,
        check=True,
    )
    return resultado.stdout.strip()


class StaticRootTests(SimpleTestCase):
    def test_static_root_esta_configurado(self):
        from django.conf import settings

        self.assertTrue(settings.STATIC_ROOT)
        self.assertNotIn(settings.STATIC_ROOT, settings.STATICFILES_DIRS)


class EscaparXmlTests(SimpleTestCase):
    def test_escapa_los_caracteres_de_xml(self):
        from config.exportacion import escapar_xml

        self.assertEqual(escapar_xml("A & B < C > D"), "A &amp; B &lt; C &gt; D")
        self.assertEqual(escapar_xml('comillas " y \' intactas'), 'comillas " y \' intactas')


class DebugPorDefectoTests(SimpleTestCase):
    def test_sin_variable_debug_queda_apagado(self):
        """Si nadie define DEBUG, el proyecto no debe arrancar en modo depuración."""
        self.assertEqual(
            leer_settings("print(s.DEBUG)", SECRET_KEY="clave-de-prueba"), "False"
        )


class TransporteSeguroTests(SimpleTestCase):
    def test_produccion_exige_https_y_cookies_seguras(self):
        salida = leer_settings(
            "print(s.SECURE_SSL_REDIRECT, s.SESSION_COOKIE_SECURE, "
            "s.CSRF_COOKIE_SECURE, s.SECURE_HSTS_SECONDS)",
            DEBUG="False",
            SECRET_KEY="clave-de-prueba-suficientemente-larga-para-produccion",
        )
        self.assertEqual(salida, "True True True 31536000")

    def test_desarrollo_no_fuerza_https(self):
        salida = leer_settings(
            "print(s.SECURE_SSL_REDIRECT, s.SESSION_COOKIE_SECURE, "
            "s.CSRF_COOKIE_SECURE, s.SECURE_HSTS_SECONDS)",
            DEBUG="True",
            SECRET_KEY="clave-de-prueba",
        )
        self.assertEqual(salida, "False False False 0")


class ValidadoresPasswordTests(SimpleTestCase):
    def test_las_reglas_de_django_estan_configuradas(self):
        from django.conf import settings

        nombres = [validador["NAME"] for validador in settings.AUTH_PASSWORD_VALIDATORS]

        self.assertTrue(any(n.endswith("MinimumLengthValidator") for n in nombres))
        self.assertTrue(any(n.endswith("CommonPasswordValidator") for n in nombres))
        self.assertTrue(any(n.endswith("NumericPasswordValidator") for n in nombres))
        self.assertTrue(any(n.endswith("UserAttributeSimilarityValidator") for n in nombres))
