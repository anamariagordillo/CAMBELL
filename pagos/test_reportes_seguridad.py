"""Pruebas de inyección de fórmulas en los reportes de ingresos."""
import io
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone
from openpyxl import load_workbook

from solicitudes.models import CategoriaServicio, EstadoSolicitud, Solicitud
from usuarios.models import Rol, Usuario

from .models import Pago
from .reportes import generar_csv, generar_excel


class ReportesSinFormulasTests(TestCase):
    def setUp(self):
        self.cliente = Usuario.objects.create_user(
            "cliente@example.com", "Clave1234", nombre="@cliente malicioso", rol=Rol.CLIENTE
        )
        self.trabajador = Usuario.objects.create_user(
            "trabajador@example.com", "Clave1234", nombre="=trabajador", rol=Rol.TRABAJADOR
        )
        self.solicitud = Solicitud.objects.create(
            cliente=self.cliente,
            trabajador=self.trabajador,
            estado=EstadoSolicitud.COMPLETADA,
            descripcion='=HYPERLINK("http://malo.example")',
            categoria=CategoriaServicio.PLOMERIA,
            localidad="Chapinero",
            barrio="Marly",
            precio_ofertado=Decimal("100000.00"),
        )
        self.pago = Pago.objects.create(
            solicitud=self.solicitud,
            cliente=self.cliente,
            trabajador=self.trabajador,
            monto_total=Decimal("100000.00"),
            comision=Decimal("3000.00"),
            neto_trabajador=Decimal("97000.00"),
            estado=Pago.Estado.COMPLETADO,
            fecha_pago=timezone.now(),
        )

    def test_csv_neutraliza_las_formulas(self):
        contenido = generar_csv(
            [self.pago], self.trabajador, None, None
        ).decode("utf-8-sig")

        self.assertIn("'=HYPERLINK", contenido)
        self.assertIn("'@cliente malicioso", contenido)
        self.assertNotIn('"=HYPERLINK', contenido)

    def test_excel_neutraliza_las_formulas(self):
        libro = load_workbook(
            io.BytesIO(generar_excel([self.pago], self.trabajador, None, None))
        )
        hoja = libro["Reporte de ingresos"]

        self.assertIn("'=trabajador", hoja.cell(row=3, column=1).value)
        self.assertTrue(hoja.cell(row=6, column=2).value.startswith("'="))
        self.assertTrue(hoja.cell(row=6, column=3).value.startswith("'@"))
