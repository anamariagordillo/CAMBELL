"""Consulta de antecedentes de un trabajador (AntecedentesService.java).

La consulta es opcional: si `ANTECEDENTES_API_URL` está vacía no se llama a
ningún servicio externo y se registra que el resultado quedó pendiente para
revisión manual. Así el proyecto funciona sin contratar una API.

El resultado se guarda como JSON de texto en `Usuario.antecedentes`, junto con
la fecha de la consulta, que es lo que ya esperaba el modelo desde la Fase 1B.
"""
import json
import logging
import urllib.parse
import urllib.request

from django.conf import settings
from django.utils import timezone

from config.urls_externas import validar_url_externa

logger = logging.getLogger(__name__)

LARGO_MAXIMO = 2000  # límite del campo Usuario.antecedentes


def _detalle_consulta(trabajador):
    return {
        "documento": trabajador.numero_documento or "",
        "fecha": timezone.localtime().isoformat(),
    }


def consultar_api(numero_documento, nombre):
    """POST al servicio configurado. Devuelve el cuerpo de la respuesta."""
    url = (settings.ANTECEDENTES_API_URL or "").strip()
    if not url:
        raise RuntimeError("API de antecedentes no configurada")
    # Solo http/https: evita que una configuración errónea abra archivos locales.
    url = validar_url_externa(url, "la API de antecedentes")

    cuerpo = urllib.parse.urlencode({
        "documento": numero_documento or "",
        "nombres": nombre or "",
    }).encode("utf-8")
    peticion = urllib.request.Request(
        url,
        data=cuerpo,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    limite = max(1, int(settings.ANTECEDENTES_TIEMPO_LIMITE_MS) / 1000)
    # La URL ya se validó arriba: validar_url_externa solo acepta http/https.
    with urllib.request.urlopen(peticion, timeout=limite) as respuesta:  # nosec B310
        texto = respuesta.read().decode("utf-8", errors="replace").strip()

    if not texto:
        raise RuntimeError("Respuesta vacía de la API de antecedentes")
    return texto


def consultar_y_registrar(trabajador):
    """Consulta los antecedentes y los guarda en el trabajador.

    Nunca lanza una excepción: si la API falla, deja el resultado en PENDIENTE
    para que un administrador lo revise a mano.
    """
    detalle = _detalle_consulta(trabajador)
    if not (settings.ANTECEDENTES_API_URL or "").strip():
        # Sin API configurada no se intenta ninguna conexión externa.
        resultado = json.dumps(
            {"estado": "PENDIENTE", "detalle": "API no configurada", "apiRespuesta": detalle},
            ensure_ascii=False,
        )
        trabajador.antecedentes = resultado[:LARGO_MAXIMO]
        trabajador.fecha_consulta_antecedentes = timezone.now()
        trabajador.save(update_fields=["antecedentes", "fecha_consulta_antecedentes"])
        return resultado

    try:
        resultado = consultar_api(trabajador.numero_documento, trabajador.nombre)
    except Exception as error:  # incluye timeout, DNS, HTTP 4xx/5xx, etc.
        logger.warning("No se pudieron consultar los antecedentes: %s", error)
        resultado = json.dumps(
            {
                "estado": "PENDIENTE",
                "detalle": "API no disponible",
                "error": str(error)[:200],
                "apiRespuesta": detalle,
            },
            ensure_ascii=False,
        )

    trabajador.antecedentes = resultado[:LARGO_MAXIMO]
    trabajador.fecha_consulta_antecedentes = timezone.now()
    trabajador.save(update_fields=["antecedentes", "fecha_consulta_antecedentes"])
    return resultado
