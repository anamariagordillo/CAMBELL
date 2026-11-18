"""Crea usuarios de ejemplo para probar Cambell sin registrarlos a mano.

Uso:
    python manage.py seed

Crea una cuenta por rol (todas con la misma estructura de correo y contraseña).
Es solo para desarrollo: no lo ejecutes en producción.
"""
from datetime import time

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from usuarios.models import (
    CoberturaTrabajador,
    EstadoVerificacion,
    Horario,
    Rol,
    Usuario,
    Verificacion,
)

# (correo, contraseña, nombre, rol, datos extra)
USUARIOS_DEMO = [
    {
        "correo": "admin@cambell.com",
        "password": "Admin1234!",
        "nombre": "Administrador Cambell",
        "rol": Rol.ADMINISTRADOR,
        "es_superuser": True,
        "telefono": "3000000001",
    },
    {
        "correo": "cliente@cambell.com",
        "password": "Cliente1234!",
        "nombre": "Cliente de Prueba",
        "rol": Rol.CLIENTE,
        "telefono": "3000000002",
        "localidad": "Chapinero",
        "barrio": "Marly",
    },
    {
        "correo": "trabajador@cambell.com",
        "password": "Trabajador1234!",
        "nombre": "Trabajador de Prueba",
        "rol": Rol.TRABAJADOR,
        "telefono": "3000000003",
        "localidad": "Suba",
        "barrio": "Niza",
        "oficio": "Plomería",
        "anios_experiencia": 5,
        "tarifa_hora": 25000,
        "cuenta_bancaria": "Banco Demo - Ahorros 000111",
        "tipo_documento": "CC",
        "numero_documento": "1000000001",
    },
    {
        "correo": "electricista@cambell.com",
        "password": "Trabajador1234!",
        "nombre": "Electricista de Prueba",
        "rol": Rol.TRABAJADOR,
        "telefono": "3000000004",
        "localidad": "Chapinero",
        "barrio": "Chicó",
        "oficio": "Electricidad",
        "anios_experiencia": 8,
        "tarifa_hora": 30000,
        "cuenta_bancaria": "Banco Demo - Ahorros 000222",
        "tipo_documento": "CC",
        "numero_documento": "1000000002",
    },
    {
        "correo": "carpintero@cambell.com",
        "password": "Trabajador1234!",
        "nombre": "Carpintero de Prueba",
        "rol": Rol.TRABAJADOR,
        "telefono": "3000000005",
        "localidad": "Usaquén",
        "barrio": "Cedritos",
        "oficio": "Carpintería",
        "anios_experiencia": 3,
        "tarifa_hora": 22000,
        "cuenta_bancaria": "Banco Demo - Ahorros 000333",
        "tipo_documento": "CC",
        "numero_documento": "1000000003",
    },
    {
        "correo": "aliado@cambell.com",
        "password": "Aliado1234!",
        "nombre": "Aliado de Prueba",
        "rol": Rol.ALIADO_COMERCIAL,
        "telefono": "3000000006",
        "localidad": "Chapinero",
        "barrio": "Centro",
        "razon_social": "Ferretería Demo SAS",
        "nit": "9009990016",
        "tipo_aliado": "Ferretería",
        "direccion_negocio": "Calle 10 # 20-30",
    },
]

# Cobertura de los trabajadores demo (localidades y especialidades).
COBERTURAS = {
    "trabajador@cambell.com": {
        "localidades": ["Suba", "Engativá"],
        "categorias": ["PLOMERIA"],
        "radio_km": 10,
    },
    "electricista@cambell.com": {
        "localidades": ["Chapinero", "Usaquén"],
        "categorias": ["ELECTRICIDAD"],
        "radio_km": 8,
    },
    "carpintero@cambell.com": {
        "localidades": ["Usaquén", "Suba"],
        "categorias": ["CARPINTERIA"],
        "radio_km": 12,
    },
}


class Command(BaseCommand):
    help = "Crea usuarios de ejemplo (admin, cliente, trabajadores y aliado)."

    def handle(self, *args, **options):
        # Este comando crea cuentas con contraseñas conocidas. Solo puede
        # ejecutarse en desarrollo: en producción sería una puerta trasera.
        if not settings.DEBUG:
            raise CommandError(
                "El comando seed solo está disponible con DEBUG=True. "
                "No se ejecutó ningún cambio."
            )

        for datos in USUARIOS_DEMO:
            datos = datos.copy()
            correo = datos["correo"]
            password = datos.pop("password")
            es_superuser = datos.pop("es_superuser", False)

            # get_or_create y NO update_or_create: si la cuenta ya existe no se
            # toca su contraseña, su rol, su bloqueo ni su verificación.
            usuario, creado = Usuario.objects.get_or_create(
                correo=correo,
                defaults={
                    **datos,
                    "estado_verificacion": EstadoVerificacion.APROBADO,
                    "debe_cambiar_password": False,
                    "bloqueado": False,
                    "is_superuser": es_superuser,
                },
            )

            if not creado:
                # Se respeta cualquier cambio hecho por la persona o por un
                # administrador después de la primera ejecución.
                self.stdout.write(f"ya existe (sin cambios): {correo}")
                continue

            # La contraseña se guarda siempre cifrada (nunca en texto plano).
            usuario.set_password(password)
            usuario.save(update_fields=["password"])

            if usuario.rol == Rol.TRABAJADOR:
                cobertura = COBERTURAS.get(correo, {})
                CoberturaTrabajador.objects.update_or_create(
                    trabajador=usuario,
                    defaults={
                        "radio_km": cobertura.get("radio_km", 10),
                        "localidades": cobertura.get("localidades", []),
                        "categorias": cobertura.get("categorias", []),
                        "disponible": True,
                    },
                )

                # Disponibilidad de ejemplo: lunes a viernes, 8:00 a 18:00.
                for dia in range(5):
                    Horario.objects.update_or_create(
                        trabajador=usuario,
                        dia_semana=dia,
                        hora_inicio=time(8, 0),
                        hora_fin=time(18, 0),
                        defaults={"activo": True},
                    )

                # Expediente de verificacion aprobado para poder probar el perfil.
                Verificacion.objects.get_or_create(
                    trabajador=usuario,
                    origen=Verificacion.Origen.MANUAL,
                    defaults={
                        "estado": Verificacion.Estado.APROBADA,
                        "motivo": "Verificación de ejemplo para desarrollo.",
                        "fecha_decision": timezone.now(),
                    },
                )

            self.stdout.write(self.style.SUCCESS(f"creado: {correo} ({usuario.rol})"))

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("Cuentas de ejemplo de desarrollo listas:"))
        for datos in USUARIOS_DEMO:
            self.stdout.write(f"  {datos['correo']}")
        # Las contraseñas no se imprimen en la salida: pueden quedar en logs o en
        # la consola compartida. Están definidas arriba, solo para desarrollo.
        self.stdout.write(
            self.style.WARNING(
                "Las contraseñas demo están definidas en este comando y solo "
                "sirven con DEBUG=True."
            )
        )
