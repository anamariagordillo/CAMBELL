"""Comprueba la configuración y la conexión de las APIs externas.

Uso:
    python manage.py probar_apis

    # Probar también la comparación facial con dos imágenes:
    python manage.py probar_apis --documento ruta/documento.jpg --selfie ruta/selfie.jpg

Comprueba Face++, la API de antecedentes y Firebase Cloud Messaging. No muestra
las claves ni los secretos: solo indica si están configurados y si responden.
"""
import json

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Comprueba Face++, la API de antecedentes y las credenciales de FCM."

    def add_arguments(self, parser):
        parser.add_argument(
            "--documento",
            help="Imagen del documento para probar Face++ (opcional).",
        )
        parser.add_argument(
            "--selfie",
            help="Selfie para probar Face++ (opcional).",
        )

    def handle(self, *args, **options):
        self._facepp(options.get("documento"), options.get("selfie"))
        self._antecedentes()
        self._fcm()

    # ------------------------------------------------------------------ Face++
    def _facepp(self, documento, selfie):
        self.stdout.write(self.style.MIGRATE_HEADING("Face++"))
        if not (settings.FACEPP_API_KEY and settings.FACEPP_API_SECRET):
            self.stdout.write(self.style.WARNING(
                "  Sin credenciales. Se usa la revisión manual."
            ))
            return

        self.stdout.write("  Credenciales configuradas.")
        if not (documento and selfie):
            self.stdout.write(
                "  Para comparar dos imágenes usa: --documento <ruta> --selfie <ruta>"
            )
            return

        from usuarios.estrategias_verificacion import VerificacionFacePlusPlus

        estrategia = VerificacionFacePlusPlus(
            settings.FACEPP_API_KEY,
            settings.FACEPP_API_SECRET,
            settings.FACEPP_API_URL,
        )
        try:
            respuesta = estrategia._comparar(documento, selfie)
        except Exception as error:
            self.stdout.write(self.style.ERROR(f"  Error de conexión: {error}"))
            return

        confianza = respuesta.get("confidence")
        if isinstance(confianza, (int, float)):
            self.stdout.write(self.style.SUCCESS(
                f"  Comparación correcta. Confianza: {confianza:.2f} %"
            ))
            return

        if not respuesta.get("faces1") or not respuesta.get("faces2"):
            self.stdout.write(self.style.WARNING(
                "  La API respondió, pero no detectó un rostro en una de las imágenes."
            ))
            return

        error = respuesta.get("error_message") or respuesta
        self.stdout.write(self.style.ERROR(f"  La API respondió: {error}"))

    # ------------------------------------------------------------------ Antecedentes
    def _antecedentes(self):
        self.stdout.write(self.style.MIGRATE_HEADING("Antecedentes"))
        url = (settings.ANTECEDENTES_API_URL or "").strip()
        if not url:
            self.stdout.write(self.style.WARNING(
                "  Sin URL configurada. Las consultas quedan en PENDIENTE."
            ))
            return

        self.stdout.write(f"  URL: {url}")
        from usuarios.antecedentes import consultar_api

        try:
            respuesta = consultar_api("1234567890", "Prueba Cambell")
        except Exception as error:
            self.stdout.write(self.style.ERROR(
                f"  No respondió: {error}. Las consultas quedarán en PENDIENTE."
            ))
            return

        self.stdout.write(self.style.SUCCESS(
            f"  Respuesta recibida: {respuesta[:200]}"
        ))

    # ------------------------------------------------------------------ FCM
    def _fcm(self):
        self.stdout.write(self.style.MIGRATE_HEADING("Firebase Cloud Messaging"))
        if not settings.FCM_HABILITADO:
            self.stdout.write(self.style.WARNING(
                "  Deshabilitado con FCM_HABILITADO=False."
            ))
            return
        if not settings.FCM_CREDENCIALES:
            self.stdout.write(self.style.ERROR(
                "  Falta FCM_CREDENCIALES (JSON de la cuenta de servicio)."
            ))
            return

        from mensajeria import push

        if push._aplicacion() is None:
            self.stdout.write(self.style.ERROR(
                "  No se pudo inicializar Firebase. Revisa el JSON y el paquete firebase-admin."
            ))
            return

        # Se valida la cuenta de servicio contra Google sin enviar ningún push.
        try:
            from google.auth.transport.requests import Request
            from google.oauth2 import service_account

            credenciales = service_account.Credentials.from_service_account_file(
                settings.FCM_CREDENCIALES,
                scopes=["https://www.googleapis.com/auth/firebase.messaging"],
            )
            credenciales.refresh(Request())
        except Exception as error:
            self.stdout.write(self.style.ERROR(
                f"  Credenciales cargadas, pero Google rechazó la autenticación: {error}"
            ))
            return

        try:
            with open(settings.FCM_CREDENCIALES, encoding="utf-8") as archivo:
                proyecto = json.load(archivo).get("project_id", "desconocido")
        except (OSError, ValueError):
            proyecto = "desconocido"

        self.stdout.write(self.style.SUCCESS(
            f"  Credenciales válidas. Proyecto: {proyecto}"
        ))
        if push.web_configurada():
            self.stdout.write("  Configuración Web del navegador: completa.")
        else:
            self.stdout.write(self.style.WARNING(
                "  Falta la configuración Web (FIREBASE_* o VAPID) para el navegador."
            ))
