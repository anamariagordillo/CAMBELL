"""Pruebas de seguridad del comando de datos de ejemplo."""
from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from .models import Usuario


class SeedTests(TestCase):
    @override_settings(DEBUG=True)
    def test_segunda_ejecucion_no_resetea_password_ni_desbloquea(self):
        call_command("seed", stdout=StringIO())
        admin = Usuario.objects.get(correo="admin@cambell.com")

        # El administrador cambió su contraseña y quedó bloqueado.
        admin.set_password("NuevaClave123")
        admin.bloqueado = True
        admin.save()
        admin.refresh_from_db()

        call_command("seed", stdout=StringIO())
        admin.refresh_from_db()

        self.assertTrue(admin.check_password("NuevaClave123"))
        self.assertFalse(admin.check_password("Admin1234"))
        self.assertTrue(admin.bloqueado)

    @override_settings(DEBUG=False)
    def test_no_se_ejecuta_en_produccion(self):
        with self.assertRaises(CommandError):
            call_command("seed", stdout=StringIO())

        self.assertFalse(Usuario.objects.exists())
