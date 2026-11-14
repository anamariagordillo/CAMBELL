"""Genera recomendaciones de ejemplo para poder ver la Fase 2 en pantalla.

Uso:
    python manage.py seed_recomendaciones

Si todavía no hay solicitudes pendientes, crea dos de ejemplo con el cliente
demo y después calcula el top 3 de cada una. Es idempotente: se puede ejecutar
varias veces sin duplicar datos.
"""
import logging
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone

from recomendacion import clasificador, motor
from solicitudes.models import EstadoSolicitud, Solicitud
from solicitudes.servicios import crear_solicitud
from usuarios.models import Rol, Usuario

SOLICITUDES_DEMO = [
    {
        "descripcion": "Se está inundando la cocina por una fuga de agua urgente.",
        "categoria": "PLOMERIA",
        "localidad": "Suba",
        "barrio": "Niza",
        "latitud": 4.7589,
        "longitud": -74.0490,
        "precio_ofertado": Decimal("180000"),
    },
    {
        "descripcion": "Necesito revisar un tomacorriente que hace chispa.",
        "categoria": "ELECTRICIDAD",
        "localidad": "Chapinero",
        "barrio": "Chicó",
        "latitud": 4.6760,
        "longitud": -74.0470,
        "precio_ofertado": Decimal("120000"),
    },
]


class Command(BaseCommand):
    help = "Crea solicitudes demo (si faltan) y calcula sus recomendaciones."

    def add_arguments(self, parser):
        parser.add_argument(
            "--entrenar",
            action="store_true",
            help="Entrena también el clasificador de urgencia antes de recomendar.",
        )

    def handle(self, *args, **options):
        if options["entrenar"]:
            resultado = clasificador.entrenar()
            self.stdout.write(f"Clasificador entrenado con {resultado['ejemplos']} ejemplos.")

        creadas = 0
        cliente = Usuario.objects.filter(correo="cliente@cambell.com", rol=Rol.CLIENTE).first()
        if cliente and not Solicitud.objects.filter(cliente=cliente).exists():
            for datos in SOLICITUDES_DEMO:
                crear_solicitud(cliente, **datos)
                creadas += 1

        if creadas:
            self.stdout.write(self.style.SUCCESS(f"Solicitudes demo creadas: {creadas}"))
        else:
            self.stdout.write("No se crearon solicitudes demo (ya existen datos).")

        pendientes = list(Solicitud.objects.filter(estado=EstadoSolicitud.PENDIENTE))
        total = 0
        momento_demo = None
        for solicitud in pendientes:
            clasificador.analizar(solicitud)
            # Fuera del horario de los trabajadores demo no habría candidatos.
            # Para que la pantalla se pueda mostrar, se simula el próximo día
            # hábil a las 10:00. En uso real manda la hora actual.
            if not motor.candidatos(solicitud):
                momento_demo = momento_demo or _proximo_dia_habil()
            recomendaciones = motor.recomendar(solicitud, momento=momento_demo)
            total += len(recomendaciones)

        if momento_demo is not None:
            self.stdout.write(
                self.style.WARNING(
                    "Ningún trabajador estaba disponible ahora; las recomendaciones "
                    f"demo se calcularon para {momento_demo:%d/%m/%Y %H:%M}."
                )
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Recomendaciones generadas: {total} para {len(pendientes)} solicitud(es)."
            )
        )

        if pendientes:
            self.stdout.write("")
            self.stdout.write("Revisa la pantalla en /recomendaciones/solicitud/<id>:")
            for solicitud in pendientes[:5]:
                self.stdout.write(f"  #{solicitud.pk}  {solicitud.descripcion[:60]}")


def _proximo_dia_habil():
    """Próximo lunes a las 10:00 (momento en que el seed tiene disponibilidad)."""
    ahora = timezone.localtime()
    dias = (7 - ahora.weekday()) % 7 or 7
    return (ahora + timedelta(days=dias)).replace(
        hour=10, minute=0, second=0, microsecond=0
    )
