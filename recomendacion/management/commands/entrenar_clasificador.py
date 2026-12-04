"""Entrena el clasificador de urgencia que usa el motor de recomendación.

Uso:
    python manage.py entrenar_clasificador
    python manage.py entrenar_clasificador --sin-base-de-datos
    python manage.py entrenar_clasificador --probar

El modelo se guarda en `RECOMENDACION_RUTA_MODELO` (por defecto
`recomendacion/modelos/clasificador.joblib`).
"""
from django.core.management.base import BaseCommand

from recomendacion import clasificador


class Command(BaseCommand):
    help = "Entrena el clasificador de urgencia (TF-IDF + regresión logística)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--sin-base-de-datos",
            action="store_true",
            help="Entrena solo con el corpus inicial, sin usar las solicitudes guardadas.",
        )
        parser.add_argument(
            "--probar",
            action="store_true",
            help="Clasifica tres textos de ejemplo al terminar.",
        )

    def handle(self, *args, **options):
        resultado = clasificador.entrenar(
            usar_base_de_datos=not options["sin_base_de_datos"]
        )

        self.stdout.write(self.style.SUCCESS("Clasificador entrenado."))
        self.stdout.write(f"  Modelo: {resultado['ruta']}")
        self.stdout.write(f"  Clases: {', '.join(resultado['clases'])}")
        self.stdout.write(f"  Ejemplos usados: {resultado['ejemplos']}")
        self.stdout.write(f"  Ejemplos tomados de la base de datos: {resultado['ejemplos_bd']}")

        if options["probar"]:
            self.stdout.write("")
            self.stdout.write("Pruebas rápidas:")
            ejemplos = [
                "Se está inundando la cocina, vengan ya",
                "Quiero una cotización para cambiar el grifo",
                "La puerta no cierra bien desde ayer",
            ]
            for texto in ejemplos:
                urgencia, confianza = clasificador.clasificar(texto)
                self.stdout.write(
                    f"  [{urgencia} {confianza:.1f}%] {texto}"
                )
