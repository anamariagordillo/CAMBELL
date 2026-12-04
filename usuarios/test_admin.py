"""Pruebas del panel de administración de usuarios."""
from django.contrib.admin.sites import site
from django.test import RequestFactory, TestCase

from .admin import UsuarioAdmin, UsuarioChangeForm
from .models import Rol, Usuario


class FormularioAdminTests(TestCase):
    def test_no_usa_todos_los_campos_del_modelo(self):
        # `fields = "__all__"` dejaba enviar campos internos de seguridad.
        self.assertNotEqual(UsuarioChangeForm.Meta.fields, "__all__")
        self.assertIn("correo", UsuarioChangeForm.Meta.fields)
        self.assertNotIn("intentos_fallidos", UsuarioChangeForm.Meta.fields)
        self.assertNotIn("bloqueado_hasta", UsuarioChangeForm.Meta.fields)

    def test_solo_un_superusuario_puede_cambiar_privilegios(self):
        admin = UsuarioAdmin(Usuario, site)
        peticion = RequestFactory().get("/admin/usuarios/usuario/1/change/")
        peticion.user = Usuario(rol=Rol.ADMINISTRADOR, is_superuser=False)

        campos = admin.get_readonly_fields(peticion)
        for campo in ("rol", "is_superuser", "groups", "user_permissions"):
            self.assertIn(campo, campos)

        peticion.user.is_superuser = True
        self.assertNotIn("is_superuser", admin.get_readonly_fields(peticion))
        self.assertNotIn("rol", admin.get_readonly_fields(peticion))
