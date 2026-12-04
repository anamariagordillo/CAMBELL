"""Cifra los registros de `Archivo` que todavía están en texto plano.

Uso:
    python manage.py cifrar_archivos

El archivo original se conserva porque puede ser el mismo que usa el perfil del
usuario. Se crea una copia `.enc` y `Archivo.archivo` pasa a apuntar a la copia.
"""
import hashlib

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand

from usuarios.cifrado import cifrar
from usuarios.models import Archivo


class Command(BaseCommand):
    help = "Cifra con AES-GCM los archivos registrados que estén en texto plano."

    def handle(self, *args, **options):
        cifrados = 0
        fallidos = 0

        for archivo in Archivo.objects.filter(cifrado=False).iterator():
            nombre = archivo.archivo.name
            if not nombre:
                fallidos += 1
                continue

            try:
                with default_storage.open(nombre, "rb") as original:
                    contenido = original.read()
            except OSError as error:
                self.stderr.write(f"No se pudo leer {nombre}: {error}")
                fallidos += 1
                continue

            archivo.hash_sha256 = hashlib.sha256(contenido).hexdigest()
            archivo.tamano_bytes = len(contenido)
            archivo.archivo.save(
                f"{(archivo.nombre_original or 'archivo')}.enc",
                ContentFile(cifrar(contenido).encode("ascii")),
                save=False,
            )
            archivo.cifrado = True
            archivo.save(update_fields=[
                "archivo", "cifrado", "hash_sha256", "tamano_bytes",
            ])
            cifrados += 1

        self.stdout.write(
            self.style.SUCCESS(f"Archivos cifrados: {cifrados}")
        )
        if fallidos:
            self.stdout.write(
                self.style.WARNING(f"Archivos que no se pudieron cifrar: {fallidos}")
            )
