"""Pruebas de inyección de fórmulas en el Excel de estadísticas."""
import io
from decimal import Decimal

from django.test import TestCase
from openpyxl import load_workbook

from solicitudes.models import CategoriaServicio, EstadoSolicitud, Solicitud
from usuarios.models import Rol, Usuario

from . import estadisticas


class ExcelSinFormulasTests(TestCase):
    def test_neutraliza_descripcion_y_nombres(self):
        cliente = Usuario.objects.create_user(
            "cliente@example.com", "Clave1234", nombre="@cliente", rol=Rol.CLIENTE
        )
        trabajador = Usuario.objects.create_user(
            "trabajador@example.com", "Clave1234", nombre="+trabajador", rol=Rol.TRABAJADOR
        )
        Solicitud.objects.create(
            cliente=cliente,
            trabajador=trabajador,
            estado=EstadoSolicitud.COMPLETADA,
            descripcion='=CMD|"/C calc"!A0',
            categoria=CategoriaServicio.PLOMERIA,
            zona="-zona",
            localidad="Chapinero",
            barrio="Marly",
            precio_ofertado=Decimal("100000.00"),
        )

        libro = load_workbook(io.BytesIO(estadisticas.generar_excel(estadisticas.armar_reporte())))
        hoja = libro["Detalle solicitudes"]

        self.assertTrue(hoja.cell(row=5, column=3).value.startswith("'="))
        self.assertTrue(hoja.cell(row=5, column=4).value.startswith("'-"))
        self.assertTrue(hoja.cell(row=5, column=7).value.startswith("'@"))
        self.assertTrue(hoja.cell(row=5, column=8).value.startswith("'+"))
