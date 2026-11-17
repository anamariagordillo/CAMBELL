"""Pruebas de la configuración de seguridad del proyecto."""
import os
import subprocess
import sys
from pathlib import Path

from django.test import SimpleTestCase

BASE_DIR = Path(__file__).resolve().parent.parent


class DebugPorDefectoTests(SimpleTestCase):
    def test_sin_variable_debug_queda_apagado(self):
        """Si nadie define DEBUG, el proyecto no debe arrancar en modo depuración."""
        codigo = (
            "import os, dotenv\n"
            "os.environ.pop('DEBUG', None)\n"
            "dotenv.load_dotenv = lambda *a, **k: None\n"
            "import config.settings as s\n"
            "print(s.DEBUG)\n"
        )
        entorno = {
            **os.environ,
            "SECRET_KEY": "clave-de-prueba",
            "PYTHONPATH": str(BASE_DIR),
        }
        entorno.pop("DEBUG", None)

        resultado = subprocess.run(
            [sys.executable, "-c", codigo],
            cwd=BASE_DIR,
            env=entorno,
            capture_output=True,
            text=True,
            check=True,
        )

        self.assertEqual(resultado.stdout.strip(), "False")
