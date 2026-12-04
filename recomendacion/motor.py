"""Motor de recomendación: reglas de negocio + puntaje ponderado.

La idea es sencilla y fácil de sustentar:

1. Primero se descartan los trabajadores que no pueden atender la solicitud
   (no están aprobados, no están disponibles o no cubren la zona). Eso ya lo
   hace `usuarios.cobertura`, el mismo filtro que usa la campana de avisos.
2. A los que sí pueden, se les calcula un puntaje de 0 a 100 con seis criterios:
   especialidad, cercanía (Haversine), calificación, experiencia,
   disponibilidad inmediata y suscripción premium.
3. Se ordenan de mayor a menor y se guardan los mejores en `RecomendacionIA`.

Los pesos se cambian desde `.env` sin tocar el código (ver `RECOMENDACION_PESOS`
en `config/settings.py`).
"""
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from solicitudes.models import Urgencia
from usuarios.cobertura import (
    distancia_de_trabajador,
    trabajadores_compatibles_por_cercania,
)
from usuarios.models import Rol

from . import clasificador
from .models import RecomendacionIA


def _pesos():
    return settings.RECOMENDACION_PESOS


# ------------------------------------------------------------------ Criterios
def _especialidad(solicitud, cobertura):
    if not cobertura.categorias:
        return 1.0, "Atiende todas las especialidades"
    if solicitud.categoria in cobertura.categorias:
        return 1.0, "Misma especialidad"
    return 0.0, "Especialidad distinta"


def _distancia(solicitud, trabajador, cobertura):
    """Cercanía normalizada: 1 si está en la localidad, 0 si está en el borde del radio."""
    if solicitud.localidad and solicitud.localidad in (cobertura.localidades or []):
        return 1.0, 0.0, "Cubre la localidad de la solicitud"

    distancia = distancia_de_trabajador(solicitud, trabajador, cobertura)
    radio = float(cobertura.radio_km or 10)
    factor = max(0.0, min(1.0, 1 - (distancia / radio))) if radio else 0.0
    if distancia <= 0:
        return factor, 0.0, "Sin coordenadas para calcular la distancia"
    return factor, distancia, f"A {distancia:.1f} km de la zona"


def _calificacion(trabajador):
    promedio = float(trabajador.calificacion_promedio or 0)
    factor = max(0.0, min(1.0, promedio / 5))
    if trabajador.total_calificaciones:
        return factor, f"Calificación {promedio:.1f}/5"
    return factor, "Todavía no tiene calificaciones"


def _experiencia(trabajador):
    anios = int(trabajador.anios_experiencia or 0)
    factor = max(0.0, min(1.0, anios / 10))
    return factor, f"{anios} año(s) de experiencia"


def _disponibilidad(solicitud, cobertura, momento):
    """Con urgencia alta importa que tenga un bloque de horario que cubra ahora."""
    if solicitud.urgencia != Urgencia.ALTA:
        return 1.0, "Disponible para la fecha solicitada"

    bloques = [h for h in cobertura.trabajador.horarios.all() if h.activo]
    if any(bloque.cubre(momento) for bloque in bloques):
        return 1.0, "Disponible en este momento para una urgencia"
    return 0.2, "Su horario no cubre este momento"


def _premium(trabajador):
    """La suscripción premium activa suma un pequeño plus comercial."""
    from pagos.models import Suscripcion

    activa = Suscripcion.objects.filter(
        trabajador=trabajador,
        activa=True,
        fecha_vencimiento__gt=timezone.now(),
    ).exists()
    return (1.0, "Trabajador premium") if activa else (0.0, "")


# ------------------------------------------------------------------ Puntaje
def calcular_puntaje(solicitud, trabajador, cobertura=None, momento=None):
    """Devuelve (puntuación, distancia_km, motivos) de un trabajador."""
    cobertura = cobertura or getattr(trabajador, "cobertura", None)
    if cobertura is None:
        return 0.0, None, ["No tiene cobertura registrada"]

    momento = momento or timezone.localtime()
    pesos = _pesos()

    factor_distancia, distancia_km, motivo_distancia = _distancia(
        solicitud, trabajador, cobertura
    )
    criterios = [
        ("categoria", *_especialidad(solicitud, cobertura)),
        ("distancia", factor_distancia, motivo_distancia),
        ("calificacion", *_calificacion(trabajador)),
        ("experiencia", *_experiencia(trabajador)),
        ("disponibilidad", *_disponibilidad(solicitud, cobertura, momento)),
        ("premium", *_premium(trabajador)),
    ]

    puntuacion = 0.0
    motivos = []
    for nombre, factor, detalle in criterios:
        puntuacion += float(pesos.get(nombre, 0)) * factor
        if detalle:
            motivos.append(detalle)

    return round(puntuacion, 1), distancia_km, motivos[:5]


def candidatos(solicitud, momento=None):
    """Trabajadores aprobados y compatibles, del más cercano al más lejano."""
    return trabajadores_compatibles_por_cercania(solicitud, momento)


# ------------------------------------------------------------------ Persistencia
@transaction.atomic
def recomendar(solicitud, limite=None, reemplazar=True, momento=None):
    """Calcula y guarda el top de trabajadores recomendados para una solicitud.

    `momento` permite simular otra fecha/hora (lo usa el comando de datos demo);
    en producción siempre se usa la hora actual de Bogotá.
    """
    limite = limite or int(settings.RECOMENDACION_TOP)
    momento = momento or timezone.localtime()

    resultados = []
    for trabajador in candidatos(solicitud, momento):
        cobertura = getattr(trabajador, "cobertura", None)
        puntuacion, distancia_km, motivos = calcular_puntaje(
            solicitud, trabajador, cobertura, momento
        )
        resultados.append({
            "trabajador": trabajador,
            "puntuacion": puntuacion,
            "distancia_km": distancia_km,
            "motivos": motivos,
        })

    resultados.sort(key=lambda r: r["puntuacion"], reverse=True)
    mejores = resultados[:limite]

    if reemplazar:
        RecomendacionIA.objects.filter(solicitud=solicitud).delete()

    guardadas = []
    for posicion, resultado in enumerate(mejores, start=1):
        guardadas.append(
            RecomendacionIA.objects.create(
                solicitud=solicitud,
                trabajador=resultado["trabajador"],
                puntuacion=resultado["puntuacion"],
                posicion=posicion,
                distancia_km=resultado["distancia_km"],
                motivos=resultado["motivos"],
            )
        )
    return guardadas


def listar(solicitud):
    return (
        RecomendacionIA.objects.filter(solicitud=solicitud)
        .select_related("trabajador")
        .order_by("posicion", "-puntuacion")
    )


def analizar_y_recomendar(solicitud):
    """Clasifica la urgencia y genera el top 3. Se usa al crear una solicitud."""
    clasificador.analizar(solicitud)
    return recomendar(solicitud)


def puede_ver(solicitud, usuario):
    """El cliente dueño, el trabajador asignado y los administradores."""
    if usuario.rol == Rol.ADMINISTRADOR:
        return True
    return usuario.id in (solicitud.cliente_id, solicitud.trabajador_id)
