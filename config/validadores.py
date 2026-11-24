"""Validadores centrales de Cambell.

Aquí viven las reglas de negocio que comparten modelos, formularios y vistas.
La idea es sencilla: si un dato no cumple, se rechaza en el servidor con un
mensaje claro en español. Los atributos HTML y el JavaScript del navegador son
solo una ayuda para la persona; nunca son la única defensa.

Convenciones:
- ``limpiar_*`` devuelve el valor normalizado (recortado, en minúsculas, etc.).
- ``validar_*`` lanza ``ValidationError`` con un mensaje listo para mostrar.
- Los textos nunca se marcan como seguros: Django los escapa al renderizar.
"""
import math
import re
import unicodedata
from datetime import date
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.core.validators import EmailValidator
from django.utils import timezone

# ------------------------------------------------------------------ Límites
NOMBRE_MIN = 2
NOMBRE_MAX = 60
CORREO_MAX = 254
DIRECCION_MAX = 120
BARRIO_MAX = 100
BUSQUEDA_MAX = 100
TEXTO_MAX = 2000
DESCRIPCION_MINIMA = 40
COMENTARIO_MAX = 500
MOTIVO_MAX = 1000

# Topes de dinero. Se pueden ajustar en un solo lugar.
MONTO_MAX = Decimal("100000000.00")       # 100 millones de pesos
TARIFA_MAX = Decimal("10000000.00")       # 10 millones por hora
MONTO_MIN_SOLICITUD = Decimal("15000.00")

CALIFICACION_MIN = 1
CALIFICACION_MAX = 5

LATITUD_MIN, LATITUD_MAX = -90.0, 90.0
LONGITUD_MIN, LONGITUD_MAX = -180.0, 180.0

# ------------------------------------------------------------------ Documentos
class TipoDocumento:
    """Tipos de documento que el sistema sabe validar."""

    CC = "CC"
    CE = "CE"
    PA = "PA"

    OPCIONES = (
        (CC, "Cédula de ciudadanía"),
        (CE, "Cédula de extranjería"),
        (PA, "Pasaporte"),
    )
    VALORES = (CC, CE, PA)


# Pesos oficiales del dígito de verificación del NIT (DIAN).
_PESOS_NIT = (3, 7, 13, 17, 19, 23, 29, 37, 41)


# ------------------------------------------------------------------ Utilidades
def _texto(valor):
    """Convierte a texto sin romper con None."""
    return "" if valor is None else str(valor)


def _sin_control(texto, permitir_saltos=True):
    """Quita caracteres de control. Los saltos de línea solo se permiten si se piden."""
    permitidos = "\n\r\t" if permitir_saltos else ""
    return "".join(
        caracter
        for caracter in texto
        if caracter in permitidos or unicodedata.category(caracter) != "Cc"
    )


def limpiar_html(texto):
    """Rechaza cualquier etiqueta o resto de HTML.

    No se intenta adivinar qué etiqueta es "peligrosa": si el texto trae ``<``
    o ``>`` se rechaza completo. Así ``<script>alert(1)</script>`` nunca llega
    a guardarse ni a mostrarse, y tampoco quedan fragmentos a medio limpiar.
    """
    if "<" in texto or ">" in texto:
        raise ValidationError("El texto no puede contener etiquetas HTML.")
    return texto


def limpiar_texto(valor, maximo=TEXTO_MAX, permitir_saltos=True, minimo=0):
    """Recorta, quita HTML/controles y valida la longitud de un texto libre."""
    original = _texto(valor)
    permitidos = "\n\r\t" if permitir_saltos else ""
    if any(
        unicodedata.category(caracter) == "Cc" and caracter not in permitidos
        for caracter in original
    ):
        raise ValidationError("El texto contiene caracteres no permitidos.")
    texto = _sin_control(original, permitir_saltos=permitir_saltos)
    texto = limpiar_html(texto).strip()
    texto = re.sub(r"\n{3,}", "\n\n", texto)
    if len(texto) < minimo:
        raise ValidationError(
            f"El texto debe tener al menos {minimo} caracteres."
        )
    if len(texto) > maximo:
        raise ValidationError(
            f"El texto no puede superar los {maximo} caracteres."
        )
    return texto


def validar_texto_libre(valor, maximo=TEXTO_MAX, minimo=0, permitir_saltos=True):
    """Valida un texto libre. Se usa como validador de modelos y formularios."""
    limpiar_texto(valor, maximo=maximo, minimo=minimo, permitir_saltos=permitir_saltos)


def validar_descripcion_solicitud(valor):
    """La descripción de una solicitud debe ser suficientemente clara."""
    limpiar_texto(valor, maximo=TEXTO_MAX, minimo=DESCRIPCION_MINIMA)


def validar_sin_control(valor, campo="El dato"):
    """Rechaza caracteres de control en un valor corto."""
    texto = _texto(valor)
    if any(unicodedata.category(c) == "Cc" for c in texto):
        raise ValidationError(f"{campo} contiene caracteres no permitidos.")


# ------------------------------------------------------------------ Nombres
_PATRON_NOMBRE = re.compile(r"^[^\W\d_]+(?:[ '\-][^\W\d_]+)*$", re.UNICODE)


def limpiar_nombre(valor):
    """Recorta, colapsa espacios y deja el nombre listo para guardar."""
    texto = re.sub(r"\s+", " ", _texto(valor)).strip()
    if len(texto) < NOMBRE_MIN or len(texto) > NOMBRE_MAX:
        raise ValidationError(
            f"El nombre debe tener entre {NOMBRE_MIN} y {NOMBRE_MAX} caracteres."
        )
    if not _PATRON_NOMBRE.match(texto):
        raise ValidationError(
            "El nombre solo puede contener letras, tildes, ñ, espacios, apóstrofo y guion."
        )
    return texto


def validar_nombre(valor):
    limpiar_nombre(valor)


# ------------------------------------------------------------------ Correo
_EMAIL_VALIDATOR = EmailValidator(
    message="Ingresa un correo válido, por ejemplo nombre@dominio.com."
)


def limpiar_correo(valor):
    """Correo en minúsculas, sin espacios y con máximo de 254 caracteres."""
    texto = _texto(valor).strip()
    if re.search(r"\s", texto):
        raise ValidationError("El correo no puede tener espacios.")
    texto = texto.lower()
    if len(texto) > CORREO_MAX:
        raise ValidationError(f"El correo no puede superar los {CORREO_MAX} caracteres.")
    _EMAIL_VALIDATOR(texto)
    return texto


def validar_correo(valor):
    limpiar_correo(valor)


# ------------------------------------------------------------------ Contraseña
def limpiar_password(valor):
    """Contraseña fuerte: 10-64, mayúscula, minúscula, número y símbolo.

    No se recorta nunca. Un espacio al inicio o al final se rechaza (no se
    elimina en silencio) para que la persona sepa exactamente qué guardó.
    """
    if not isinstance(valor, str):
        raise ValidationError("Ingresa una contraseña válida.")
    if valor != valor.strip():
        raise ValidationError("La contraseña no puede empezar ni terminar con espacios.")
    if len(valor) < 10:
        raise ValidationError("La contraseña debe tener al menos 10 caracteres.")
    if len(valor) > 64:
        raise ValidationError("La contraseña no puede superar los 64 caracteres.")
    if any(caracter.isspace() for caracter in valor):
        raise ValidationError("La contraseña no puede contener espacios.")
    if not re.search(r"[a-z]", valor):
        raise ValidationError("La contraseña debe incluir al menos una minúscula.")
    if not re.search(r"[A-Z]", valor):
        raise ValidationError("La contraseña debe incluir al menos una mayúscula.")
    if not re.search(r"[0-9]", valor):
        raise ValidationError("La contraseña debe incluir al menos un número.")
    if not re.search(r"[^A-Za-z0-9]", valor):
        raise ValidationError("La contraseña debe incluir al menos un símbolo.")

    # Reglas comunes de Django (contraseñas demasiado comunes, solo números, etc.).
    from django.contrib.auth.password_validation import validate_password

    try:
        validate_password(valor)
    except ValidationError as error:
        raise ValidationError(error.messages)
    return valor


def validar_password_fuerte(valor):
    limpiar_password(valor)


# ------------------------------------------------------------------ Documentos
def limpiar_documento(tipo, numero):
    """Valida el número según el tipo de documento seleccionado."""
    tipo = _texto(tipo).strip().upper()
    if tipo not in TipoDocumento.VALORES:
        raise ValidationError("Selecciona un tipo de documento válido.")

    numero = _texto(numero).strip().upper()
    if not numero:
        raise ValidationError("Ingresa el número de documento.")

    if tipo == TipoDocumento.CC:
        # Cédula colombiana: 6 a 10 dígitos y sin cero inicial.
        if not re.fullmatch(r"[1-9][0-9]{5,9}", numero):
            raise ValidationError(
                "La cédula debe tener entre 6 y 10 dígitos y no puede empezar por cero."
            )
    elif tipo == TipoDocumento.CE:
        if not re.fullmatch(r"[0-9]{6,10}", numero):
            raise ValidationError(
                "La cédula de extranjería debe tener entre 6 y 10 dígitos."
            )
    else:  # Pasaporte
        if not re.fullmatch(r"[A-Z0-9]{6,15}", numero):
            raise ValidationError(
                "El pasaporte debe tener entre 6 y 15 letras o números, sin espacios."
            )
    return numero


def validar_documento(tipo, numero):
    limpiar_documento(tipo, numero)


def validar_documento_generico(valor):
    """Validador de modelo: deja pasar CC/CE/PA y el formulario afina por tipo."""
    texto = _texto(valor).strip().upper()
    if not re.fullmatch(r"[A-Z0-9]{6,15}", texto):
        raise ValidationError(
            "El documento debe tener entre 6 y 15 letras o números, sin espacios."
        )


def digito_verificacion_nit(base):
    """Calcula el dígito de verificación del NIT con el algoritmo de la DIAN."""
    base = _texto(base)
    if not re.fullmatch(r"[0-9]{9}", base):
        raise ValidationError("El NIT debe tener 9 dígitos antes del dígito de verificación.")
    suma = sum(int(digito) * peso for digito, peso in zip(base, _PESOS_NIT))
    resto = suma % 11
    return resto if resto in (0, 1) else 11 - resto


def limpiar_nit(valor):
    """NIT completo: 9 dígitos + dígito de verificación (10 en total)."""
    texto = _texto(valor).strip()
    if not re.fullmatch(r"[0-9]{10}", texto):
        raise ValidationError(
            "El NIT debe tener 9 dígitos más el dígito de verificación (10 números en total)."
        )
    base, verificacion = texto[:9], int(texto[9])
    esperado = digito_verificacion_nit(base)
    if verificacion != esperado:
        raise ValidationError(
            f"El dígito de verificación del NIT no coincide (debería ser {esperado})."
        )
    return texto


def validar_nit(valor):
    limpiar_nit(valor)


# ------------------------------------------------------------------ Teléfonos
def limpiar_telefono(valor):
    """Celular de 10 dígitos que empieza por 3, o fijo de 7/10 dígitos."""
    texto = _texto(valor).strip()
    if not re.fullmatch(r"[0-9]+", texto):
        raise ValidationError("El teléfono solo puede contener números.")
    if len(texto) == 10 and texto.startswith("3"):
        return texto
    if len(texto) == 7:
        return texto
    if len(texto) == 10:
        return texto
    raise ValidationError(
        "El teléfono debe ser un celular de 10 dígitos que empiece por 3, "
        "o un fijo de 7 o 10 dígitos."
    )


def validar_telefono(valor):
    limpiar_telefono(valor)


# ------------------------------------------------------------------ Dirección
def limpiar_direccion(valor):
    """Dirección con letras, números, espacios y los símbolos # - . ,"""
    texto = re.sub(r"\s+", " ", _texto(valor)).strip()
    if not texto:
        raise ValidationError("Ingresa la dirección.")
    if len(texto) > DIRECCION_MAX:
        raise ValidationError(f"La dirección no puede superar los {DIRECCION_MAX} caracteres.")
    for caracter in texto:
        if caracter.isalnum() or caracter.isspace() or caracter in "#-.,":
            continue
        raise ValidationError(
            "La dirección solo puede tener letras, números, espacios y los símbolos # - . ,"
        )
    return texto


def validar_direccion(valor):
    limpiar_direccion(valor)


def limpiar_barrio(valor):
    """Barrio: texto corto con letras, números, espacios y # - . ,"""
    texto = re.sub(r"\s+", " ", _texto(valor)).strip()
    if len(texto) < 2 or len(texto) > BARRIO_MAX:
        raise ValidationError(f"El barrio debe tener entre 2 y {BARRIO_MAX} caracteres.")
    for caracter in texto:
        if caracter.isalnum() or caracter.isspace() or caracter in "#-.,":
            continue
        raise ValidationError(
            "El barrio solo puede tener letras, números, espacios y los símbolos # - . ,"
        )
    return texto


def validar_barrio(valor):
    limpiar_barrio(valor)


# ------------------------------------------------------------------ Dinero
def limpiar_monto(valor, minimo=None, maximo=MONTO_MAX, positivo=False):
    """Convierte a ``Decimal`` y exige dos decimales como máximo."""
    try:
        monto = Decimal(str(valor))
    except (InvalidOperation, TypeError, ValueError):
        raise ValidationError("Ingresa un monto válido.")
    if not monto.is_finite():
        raise ValidationError("Ingresa un monto válido.")
    if monto != monto.quantize(Decimal("0.01")):
        raise ValidationError("El monto solo puede tener dos decimales.")
    if positivo and monto <= 0:
        raise ValidationError("El monto debe ser mayor que cero.")
    if minimo is not None and monto < Decimal(str(minimo)):
        raise ValidationError(f"El monto mínimo es {Decimal(str(minimo))}.")
    if maximo is not None and monto > Decimal(str(maximo)):
        raise ValidationError(f"El monto no puede superar {Decimal(str(maximo))}.")
    return monto


def validar_monto(valor, minimo=None, maximo=MONTO_MAX, positivo=False):
    limpiar_monto(valor, minimo=minimo, maximo=maximo, positivo=positivo)


# ------------------------------------------------------------------ Fechas
def validar_rango_fechas(desde, hasta):
    """Si vienen las dos fechas, ``desde`` no puede ser posterior a ``hasta``."""
    if desde and hasta and desde > hasta:
        raise ValidationError("La fecha 'desde' no puede ser posterior a la fecha 'hasta'.")


def validar_vencimiento_tarjeta(mes, anio):
    """Mes 01-12 y vencimiento no pasado (la tarjeta sirve hasta fin de mes)."""
    try:
        mes = int(mes)
        anio = int(anio)
    except (TypeError, ValueError):
        raise ValidationError("Ingresa un vencimiento válido en formato MM/AA.")
    if not (1 <= mes <= 12):
        raise ValidationError("El mes de vencimiento debe estar entre 01 y 12.")
    if anio < 100:
        anio += 2000
    if not (2000 <= anio <= 2099):
        raise ValidationError("El año de vencimiento no es válido.")
    hoy = timezone.localdate()
    if (anio, mes) < (hoy.year, hoy.month):
        raise ValidationError("La tarjeta está vencida.")
    return mes, anio


# ------------------------------------------------------------------ Coordenadas
def validar_coordenadas(latitud, longitud):
    """Latitud entre -90 y 90; longitud entre -180 y 180. Rechaza NaN/Infinito."""
    try:
        lat = float(latitud)
        lon = float(longitud)
    except (TypeError, ValueError):
        raise ValidationError("La ubicación no es válida.")
    if not (math.isfinite(lat) and math.isfinite(lon)):
        raise ValidationError("La ubicación no es válida.")
    if not (LATITUD_MIN <= lat <= LATITUD_MAX):
        raise ValidationError("La latitud debe estar entre -90 y 90.")
    if not (LONGITUD_MIN <= lon <= LONGITUD_MAX):
        raise ValidationError("La longitud debe estar entre -180 y 180.")


# ------------------------------------------------------------------ Selecciones
def validar_opcion(valor, permitidos):
    """Comprueba que un valor pertenezca a la lista que define el servidor."""
    if valor not in permitidos:
        raise ValidationError("La opción seleccionada no es válida.")
    return valor


def limpiar_busqueda(valor, maximo=BUSQUEDA_MAX):
    """Texto de búsqueda corto, sin HTML ni controles."""
    return limpiar_texto(valor, maximo=maximo, permitir_saltos=False)


# ------------------------------------------------------------------ Tarjetas
def _solo_digitos(numero):
    return re.sub(r"\D", "", _texto(numero))


def luhn_valido(numero):
    """Algoritmo de Luhn. Devuelve True/False."""
    digitos = _solo_digitos(numero)
    if not digitos:
        return False
    suma = 0
    alternar = False
    for digito in reversed(digitos):
        valor = int(digito)
        if alternar:
            valor *= 2
            if valor > 9:
                valor -= 9
        suma += valor
        alternar = not alternar
    return suma % 10 == 0


def detectar_marca_tarjeta(numero):
    """Marca por BIN. Devuelve VISA, MASTERCARD, AMEX u OTRA."""
    digitos = _solo_digitos(numero)
    if digitos.startswith("4"):
        return "VISA"
    if re.match(r"^(5[1-5]|222[1-9]|22[3-9][0-9]|2[3-6][0-9]{2}|27[01][0-9]|2720)", digitos):
        return "MASTERCARD"
    if re.match(r"^3[47]", digitos):
        return "AMEX"
    return "OTRA"


def longitud_tarjeta(marca):
    """Longitud exacta o rango permitido según la marca."""
    if marca in ("VISA", "MASTERCARD"):
        return 16
    if marca == "AMEX":
        return 15
    return (13, 19)


def limpiar_tarjeta(numero):
    """Valida número, marca, longitud y Luhn. Devuelve datos seguros.

    El número completo se usa solo en memoria para validar; quien llama debe
    guardar únicamente la marca y los últimos cuatro dígitos.
    """
    texto = _texto(numero).strip()
    if not texto:
        raise ValidationError("Ingresa el número de la tarjeta.")
    if re.search(r"[^0-9\s-]", texto):
        raise ValidationError("El número de la tarjeta solo puede tener dígitos.")
    digitos = _solo_digitos(texto)
    marca = detectar_marca_tarjeta(digitos)
    esperado = longitud_tarjeta(marca)
    if isinstance(esperado, tuple):
        if not (esperado[0] <= len(digitos) <= esperado[1]):
            raise ValidationError(
                f"El número de la tarjeta debe tener entre {esperado[0]} y {esperado[1]} dígitos."
            )
    elif len(digitos) != esperado:
        raise ValidationError(f"El número de la tarjeta debe tener {esperado} dígitos.")
    if not luhn_valido(digitos):
        raise ValidationError("El número de la tarjeta no es válido.")
    return {"marca": marca, "numero": digitos, "ultimos4": digitos[-4:]}


def validar_tarjeta(numero):
    limpiar_tarjeta(numero)


def limpiar_cvv(cvv, marca):
    """CVV de 3 dígitos, o 4 si la marca es American Express."""
    texto = _texto(cvv).strip()
    if not re.fullmatch(r"[0-9]+", texto):
        raise ValidationError("El CVV solo puede contener números.")
    esperado = 4 if marca == "AMEX" else 3
    if len(texto) != esperado:
        raise ValidationError(f"El CVV debe tener {esperado} dígitos.")
    return texto


def validar_cvv(cvv, marca):
    limpiar_cvv(cvv, marca)


def limpiar_titular_tarjeta(valor):
    """Titular en mayúsculas, solo letras/tildes/ñ/espacios, máximo 26."""
    texto = re.sub(r"\s+", " ", _texto(valor)).strip().upper()
    if len(texto) < 2 or len(texto) > 26:
        raise ValidationError("El nombre del titular debe tener entre 2 y 26 caracteres.")
    if not re.fullmatch(r"[^\W\d_]+(?: [^\W\d_]+)*", texto, re.UNICODE):
        raise ValidationError(
            "El nombre del titular solo puede contener letras, tildes, ñ y espacios."
        )
    return texto


def validar_titular_tarjeta(valor):
    limpiar_titular_tarjeta(valor)
