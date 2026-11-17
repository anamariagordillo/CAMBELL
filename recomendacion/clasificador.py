"""Clasificador de urgencia de una solicitud (scikit-learn).

El modelo aprende de las solicitudes que ya existen en la base de datos y, si
todavía hay pocos ejemplos, se completa con un corpus inicial escrito a mano.
Se guarda con `joblib` para no entrenar en cada petición.

Si el archivo del modelo no existe, `clasificar` usa reglas por palabras clave.
Así el proyecto funciona recién instalado, sin ejecutar ningún comando.
"""
import hashlib
import hmac
import logging
import re
from pathlib import Path

import joblib
from django.conf import settings

from solicitudes.models import MAX_DESCRIPCION, Urgencia

logger = logging.getLogger(__name__)

# Ejemplos mínimos para que el modelo tenga las tres clases desde el primer día.
CORPUS_INICIAL = [
    ("Se está inundando la cocina, hay una fuga de agua urgente", Urgencia.ALTA),
    ("Emergencia: no hay luz en toda la casa y hay olor a quemado", Urgencia.ALTA),
    ("Se quedaron encerrados, la llave se partió en la cerradura", Urgencia.ALTA),
    ("El aire acondicionado bota agua y huele a quemado, vengan ya", Urgencia.ALTA),
    ("Un corto circuito hace saltar los breakers, es peligroso", Urgencia.ALTA),
    ("La nevera dejó de enfriar y se está dañando la comida", Urgencia.ALTA),
    ("Necesito un plomero hoy mismo, hay agua por todas partes", Urgencia.ALTA),
    ("El vidrio de la ventana se rompió y queda abierto a la calle", Urgencia.ALTA),
    ("Hay una chispa en el tomacorriente y no puedo desconectarlo", Urgencia.ALTA),
    ("Se cayó el techo del baño y hay riesgo de que siga cayendo", Urgencia.ALTA),
    ("Quiero arreglar una gotera pequeña cuando puedan", Urgencia.BAJA),
    ("Necesito una cotización para cambiar el grifo del baño", Urgencia.BAJA),
    ("Es para la próxima semana, no hay afán", Urgencia.BAJA),
    ("Quiero pintar la sala y arreglar unos detalles, sin urgencia", Urgencia.BAJA),
    ("Me gustaría revisar el estado de la instalación eléctrica", Urgencia.BAJA),
    ("Puedo esperar unos días, es un mantenimiento preventivo", Urgencia.BAJA),
    ("Necesito presupuesto para cambiar unas bisagras", Urgencia.BAJA),
    ("Cuando tengan disponibilidad, quiero revisar una puerta que rechina", Urgencia.BAJA),
    ("Es un trabajo programado para el próximo mes", Urgencia.BAJA),
    ("Quiero comparar precios antes de decidir, no es urgente", Urgencia.BAJA),
    ("El lavaplatos no está drenando bien", Urgencia.MEDIA),
    ("Necesito arreglar una puerta que no cierra bien", Urgencia.MEDIA),
    ("Hay una fuga lenta debajo del lavaplatos", Urgencia.MEDIA),
    ("El ventilador del cuarto hace ruido y gira lento", Urgencia.MEDIA),
    ("Quiero cambiar el interruptor de la habitación", Urgencia.MEDIA),
    ("La ducha tiene poca presión desde ayer", Urgencia.MEDIA),
    ("Una de las ventanas no cierra del todo", Urgencia.MEDIA),
    ("El horno no calienta bien pero todavía funciona", Urgencia.MEDIA),
    ("Necesito revisar el aire acondicionado porque enfría poco", Urgencia.MEDIA),
    ("Hay una humedad en la pared del cuarto", Urgencia.MEDIA),
]

# Palabras que usa el respaldo cuando todavía no hay modelo entrenado.
PALABRAS_ALTA = (
    "urgente", "emergencia", "inund", "fuga", "peligro", "chispa", "corto circuito",
    "sin luz", "no funciona", "quemado", "roto", "se rompió", "hoy mismo", "ya",
)
PALABRAS_BAJA = (
    "cotización", "cotizacion", "presupuesto", "cuando puedan", "sin urgencia",
    "no hay afán", "no hay afan", "próxima semana", "proxima semana", "mantenimiento",
    "revisar", "puedo esperar", "programar", "próximo mes", "proximo mes",
)

_CACHE = {"ruta": None, "modelo": None}


def ruta_modelo():
    return Path(settings.RECOMENDACION_RUTA_MODELO)


def _ruta_firma(ruta):
    return ruta.with_name(ruta.name + ".sha256")


def _firmar(contenido):
    """Firma el archivo con una clave secreta para detectar manipulaciones.

    `joblib.load` usa pickle: si alguien puede reemplazar el archivo del modelo,
    podría ejecutar código. La firma HMAC impide cargar un archivo alterado.
    """
    clave = str(settings.CLAVE_CIFRADO).encode("utf-8")
    return hmac.new(clave, contenido, hashlib.sha256).hexdigest()


def _cargar_modelo(ruta):
    """Carga el modelo solo si su firma coincide; si no, devuelve None."""
    try:
        contenido = ruta.read_bytes()
        firma_guardada = _ruta_firma(ruta).read_text(encoding="utf-8").strip()
    except OSError:
        logger.warning("El modelo %s no tiene firma; no se carga por seguridad", ruta)
        return None

    if not hmac.compare_digest(firma_guardada, _firmar(contenido)):
        logger.warning("La firma del modelo %s no coincide; se ignora", ruta)
        return None

    import io

    return joblib.load(io.BytesIO(contenido))


# ------------------------------------------------------------------ Entrenamiento
def ejemplos_de_base_de_datos():
    """Solicitudes reales que ya tienen descripción y urgencia."""
    from solicitudes.models import Solicitud

    return list(
        Solicitud.objects.exclude(descripcion="")
        .exclude(urgencia="")
        .values_list("descripcion", "urgencia")
    )


def entrenar(usar_base_de_datos=True):
    """Entrena TF-IDF + regresión logística y guarda el modelo en disco.

    Devuelve un diccionario con las clases y el número de ejemplos usados.
    """
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import Pipeline

    textos = [texto for texto, _ in CORPUS_INICIAL]
    etiquetas = [urgencia for _, urgencia in CORPUS_INICIAL]

    ejemplos_bd = ejemplos_de_base_de_datos() if usar_base_de_datos else []
    textos += [texto for texto, _ in ejemplos_bd]
    etiquetas += [urgencia for _, urgencia in ejemplos_bd]

    modelo = Pipeline([
        # min_df=1 para que funcione incluso con el corpus pequeño.
        ("tfidf", TfidfVectorizer(lowercase=True, ngram_range=(1, 2), min_df=1)),
        ("clasificador", LogisticRegression(max_iter=1000, class_weight="balanced")),
    ])
    modelo.fit(textos, etiquetas)

    ruta = ruta_modelo()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "modelo": modelo,
            "clases": list(modelo.classes_),
            "ejemplos": len(textos),
            "ejemplos_bd": len(ejemplos_bd),
        },
        ruta,
    )
    # Se guarda la firma junto al modelo para poder verificar antes de cargarlo.
    _ruta_firma(ruta).write_text(_firmar(ruta.read_bytes()), encoding="utf-8")

    # Se invalida la copia en memoria para que la próxima clasificación lea el archivo nuevo.
    _CACHE["ruta"] = None
    _CACHE["modelo"] = None

    return {
        "ruta": str(ruta),
        "clases": list(modelo.classes_),
        "ejemplos": len(textos),
        "ejemplos_bd": len(ejemplos_bd),
    }


def _modelo_en_memoria():
    """Carga el modelo una sola vez por proceso (y lo recarga si cambia la ruta)."""
    ruta = ruta_modelo()
    if _CACHE["modelo"] is not None and _CACHE["ruta"] == str(ruta):
        return _CACHE["modelo"]

    if not ruta.exists():
        return None

    try:
        datos = _cargar_modelo(ruta)
        if datos is None:
            return None
        _CACHE["modelo"] = datos["modelo"]
        _CACHE["ruta"] = str(ruta)
        return _CACHE["modelo"]
    except (OSError, ValueError, KeyError):
        logger.warning("No se pudo cargar el clasificador de urgencia en %s", ruta)
        return None


# ------------------------------------------------------------------ Clasificación
def _clasificar_por_reglas(texto):
    """Respaldo sin modelo: palabras clave y, si no hay pistas, urgencia media."""
    texto = texto.lower()
    if any(palabra in texto for palabra in PALABRAS_ALTA):
        return Urgencia.ALTA, 60.0
    if any(palabra in texto for palabra in PALABRAS_BAJA):
        return Urgencia.BAJA, 60.0
    return Urgencia.MEDIA, 55.0


def clasificar(texto):
    """Devuelve (urgencia, confianza de 0 a 100)."""
    # Se recorta por si el texto llega sin pasar por el formulario: así una
    # descripción gigante no consume CPU ni memoria en el clasificador.
    texto = (texto or "").strip()[:MAX_DESCRIPCION]
    if not texto:
        return Urgencia.MEDIA, 0.0

    modelo = _modelo_en_memoria()
    if modelo is None:
        return _clasificar_por_reglas(texto)

    probabilidades = modelo.predict_proba([texto])[0]
    indice = max(range(len(probabilidades)), key=lambda i: probabilidades[i])
    return modelo.classes_[indice], round(float(probabilidades[indice]) * 100, 1)


def resumir(texto, categoria=None):
    """Resumen corto y legible de la descripción (sin servicios externos de IA)."""
    limpio = re.sub(r"\s+", " ", (texto or "")).strip()
    if len(limpio) > 160:
        corte = limpio[:160].rsplit(" ", 1)[0]
        limpio = f"{corte}…"
    if categoria:
        return f"{categoria}: {limpio}" if limpio else categoria
    return limpio


def analizar(solicitud, guardar=True):
    """Clasifica urgencia, calcula confianza y resumen, y los guarda en la solicitud."""
    urgencia, confianza = clasificar(solicitud.descripcion)
    solicitud.urgencia = urgencia
    solicitud.confianza_ia = confianza
    solicitud.resumen_ia = resumir(
        solicitud.descripcion, solicitud.get_categoria_display()
    )
    if guardar:
        solicitud.save(update_fields=["urgencia", "confianza_ia", "resumen_ia"])
    return solicitud
