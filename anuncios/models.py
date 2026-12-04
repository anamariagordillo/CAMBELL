from functools import partial

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.utils import timezone

from config.validadores import validar_texto_libre


class Anuncio(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "PENDIENTE", "Pendiente"
        PUBLICADO = "PUBLICADO", "Publicado"
        RECHAZADO = "RECHAZADO", "Rechazado"

    titulo = models.CharField(
        max_length=200,
        validators=[partial(validar_texto_libre, maximo=200, minimo=2)],
    )
    descripcion = models.TextField(
        max_length=1000,
        validators=[partial(validar_texto_libre, maximo=1000, minimo=2)],
    )
    imagen = models.FileField(
        upload_to="anuncios/", null=True, blank=True,
        validators=[FileExtensionValidator(["jpg", "jpeg", "png", "webp"])],
    )
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.PENDIENTE)
    motivo_rechazo = models.CharField(
        max_length=500,
        blank=True,
        validators=[partial(validar_texto_libre, maximo=500)],
    )
    aliado = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="anuncios"
    )
    fecha_creacion = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "anuncios"
        ordering = ["-fecha_creacion"]
