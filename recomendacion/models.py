"""Resultados del motor de recomendación (Fase 2).

Cada vez que se analiza una solicitud se guardan las mejores coincidencias en
`RecomendacionIA`. Así el cliente puede volver a ver la recomendación sin que el
cálculo se repita y queda un registro para auditar por qué se eligió a cada
trabajador.
"""
from django.conf import settings
from django.db import models
from django.utils import timezone


class RecomendacionIA(models.Model):
    solicitud = models.ForeignKey(
        "solicitudes.Solicitud",
        on_delete=models.CASCADE,
        related_name="recomendaciones",
    )
    trabajador = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="recomendaciones_recibidas",
    )
    # Puntaje final de 0 a 100 (suma ponderada de los criterios).
    puntuacion = models.FloatField(default=0.0)
    # 1 = mejor recomendación, 2 = segunda, 3 = tercera...
    posicion = models.PositiveSmallIntegerField(default=1)
    distancia_km = models.FloatField(null=True, blank=True)
    # Lista de textos cortos que explican el puntaje ("Misma especialidad", ...).
    motivos = models.JSONField(default=list, blank=True)
    fecha = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "recomendaciones_ia"
        ordering = ["posicion", "-puntuacion"]
        constraints = [
            models.UniqueConstraint(
                fields=["solicitud", "trabajador"],
                name="recomendacion_unica_por_solicitud",
            )
        ]
        indexes = [
            models.Index(fields=["solicitud", "posicion"]),
        ]

    def __str__(self):
        return (
            f"Solicitud #{self.solicitud_id}: {self.trabajador.nombre} "
            f"({self.puntuacion:.0f} puntos)"
        )
