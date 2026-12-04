"""Solicitudes de servicio.

Nota de diseno: en este proyecto no existe un modelo `Trabajo` aparte. Un
"trabajo" es una `Solicitud` que ya tiene trabajador asignado y que avanza por
los estados ACEPTADA, COMPLETADA o NO_ATENDIDA. El historial laboral de un
trabajador se consulta filtrando `Solicitud` por `trabajador`, estado y fechas.
Asi se evita duplicar la misma informacion en dos tablas.
"""
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from config.validadores import (
    DESCRIPCION_MINIMA,
    MONTO_MAX,
    TEXTO_MAX,
    limpiar_direccion,
    limpiar_monto,
    limpiar_texto,
    validar_coordenadas,
    validar_descripcion_solicitud,
)


class CategoriaServicio(models.TextChoices):
    PLOMERIA = "PLOMERIA", "Plomería"
    ELECTRICIDAD = "ELECTRICIDAD", "Electricidad"
    CERRAJERIA = "CERRAJERIA", "Cerrajería"
    ELECTRODOMESTICOS = "ELECTRODOMESTICOS", "Electrodomésticos"
    AIRE_ACONDICIONADO = "AIRE_ACONDICIONADO", "Aire acondicionado / Refrigeración"
    CARPINTERIA = "CARPINTERIA", "Carpintería"


class PrecioCategoria(models.Model):
    """Precios configurables por categoría (HU-C15 / HU-A12).

    El administrador puede cambiarlos desde el panel sin tocar el código. Si
    una categoría no tiene fila activa, el formulario usa el mínimo general por
    seguridad, pero no ofrece un rango sugerido inventado.
    """

    categoria = models.CharField(
        max_length=30, choices=CategoriaServicio.choices, unique=True
    )
    precio_minimo = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01")), MaxValueValidator(MONTO_MAX)],
    )
    sugerido_desde = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01")), MaxValueValidator(MONTO_MAX)],
    )
    sugerido_hasta = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01")), MaxValueValidator(MONTO_MAX)],
    )
    activo = models.BooleanField(default=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "precios_categoria"
        ordering = ["categoria"]
        verbose_name = "Precio por categoría"
        verbose_name_plural = "Precios por categoría"

    def __str__(self):
        return f"{self.get_categoria_display()} · mínimo {self.precio_minimo}"

    def clean(self):
        """El rango sugerido siempre empieza en el mínimo y no se invierte."""
        super().clean()
        errores = {}
        if self.sugerido_desde is not None and self.precio_minimo is not None:
            if self.sugerido_desde < self.precio_minimo:
                errores["sugerido_desde"] = [
                    "El rango sugerido no puede empezar por debajo del precio mínimo."
                ]
        if (
            self.sugerido_desde is not None
            and self.sugerido_hasta is not None
            and self.sugerido_hasta < self.sugerido_desde
        ):
            errores["sugerido_hasta"] = [
                "El final del rango sugerido no puede ser menor que su inicio."
            ]
        if errores:
            raise ValidationError(errores)


class EstadoSolicitud(models.TextChoices):
    PENDIENTE = "PENDIENTE", "Pendiente"
    ACEPTADA = "ACEPTADA", "Aceptada"
    RECHAZADA = "RECHAZADA", "Rechazada"
    COMPLETADA = "COMPLETADA", "Completada"
    CANCELADA = "CANCELADA", "Cancelada"
    NO_ATENDIDA = "NO_ATENDIDA", "No atendida"


class Urgencia(models.TextChoices):
    BAJA = "BAJA", "Baja"
    MEDIA = "MEDIA", "Media"
    ALTA = "ALTA", "Alta"


# Límite de la descripción. Se aplica en el modelo/formulario y, por si el
# texto llega por otra vía (importación, API), también al clasificarlo.
MAX_DESCRIPCION = TEXTO_MAX


class Solicitud(models.Model):
    descripcion = models.TextField(
        max_length=MAX_DESCRIPCION,
        validators=[validar_descripcion_solicitud],
    )
    zona = models.CharField(max_length=200, blank=True)
    localidad = models.CharField(max_length=100, blank=True)
    barrio = models.CharField(max_length=100, blank=True)
    categoria = models.CharField(max_length=30, choices=CategoriaServicio.choices)
    precio_ofertado = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(MONTO_MAX)],
    )
    latitud = models.FloatField(null=True, blank=True)
    longitud = models.FloatField(null=True, blank=True)
    estado = models.CharField(
        max_length=20, choices=EstadoSolicitud.choices, default=EstadoSolicitud.PENDIENTE
    )

    cliente = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="solicitudes_como_cliente"
    )
    trabajador = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="solicitudes_como_trabajador",
    )

    calificacion = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    comentario = models.CharField(max_length=500, blank=True)
    evidencia = models.FileField(upload_to="evidencias/", null=True, blank=True)
    codigo_finalizacion = models.CharField(max_length=10, blank=True)
    motivo_rechazo = models.CharField(max_length=500, blank=True)
    metodo_pago = models.ForeignKey(
        "pagos.MetodoPago", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="solicitudes",
    )
    direccion_especifica = models.CharField(
        max_length=120,
        blank=True,
        validators=[limpiar_direccion],
    )

    # Campos que alimenta la IA de recomendacion (fases siguientes)
    urgencia = models.CharField(max_length=10, choices=Urgencia.choices, default=Urgencia.MEDIA)
    resumen_ia = models.TextField(blank=True)
    confianza_ia = models.FloatField(null=True, blank=True)

    fecha_creacion = models.DateTimeField(default=timezone.now)
    fecha_finalizacion = models.DateTimeField(null=True, blank=True)
    fecha_ultima_reasignacion = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "solicitudes"
        ordering = ["-fecha_creacion"]

    def __str__(self):
        return f"Solicitud #{self.pk} ({self.get_categoria_display()})"

    def clean(self):
        """Normaliza textos y revisa ubicación, monto y calificación."""
        super().clean()
        errores = {}

        if self.descripcion:
            try:
                self.descripcion = limpiar_texto(
                    self.descripcion, maximo=MAX_DESCRIPCION, minimo=DESCRIPCION_MINIMA
                )
            except ValidationError as error:
                errores["descripcion"] = error.messages

        if self.direccion_especifica:
            try:
                self.direccion_especifica = limpiar_direccion(self.direccion_especifica)
            except ValidationError as error:
                errores["direccion_especifica"] = error.messages

        if self.precio_ofertado is not None:
            try:
                self.precio_ofertado = limpiar_monto(
                    self.precio_ofertado, maximo=MONTO_MAX, positivo=True
                )
            except ValidationError as error:
                errores["precio_ofertado"] = error.messages

        if self.latitud is not None or self.longitud is not None:
            try:
                validar_coordenadas(self.latitud, self.longitud)
            except ValidationError as error:
                errores["latitud"] = error.messages

        if self.calificacion is not None and not (1 <= self.calificacion <= 5):
            errores["calificacion"] = ["La calificación debe estar entre 1 y 5."]

        for campo, maximo in (("comentario", 500), ("motivo_rechazo", 500), ("zona", 200)):
            valor = getattr(self, campo)
            if valor:
                try:
                    setattr(self, campo, limpiar_texto(valor, maximo=maximo))
                except ValidationError as error:
                    errores[campo] = error.messages

        if errores:
            raise ValidationError(errores)


class Calificacion(models.Model):
    solicitud = models.OneToOneField(
        Solicitud, on_delete=models.CASCADE, related_name="calificacion_detalle"
    )
    puntuacion = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comentario = models.CharField(max_length=500, blank=True)

    class Meta:
        db_table = "calificaciones"
